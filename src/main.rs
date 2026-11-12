//! Inject GPLv3 license headers into source files.
//!
//! Rust port of `add_gplv3_headers.py` (the CLI). Run with `cargo run --release --`
//! or install with `cargo install --path .`. See README.md.

mod config;
mod date;
mod license_file;
mod style;
mod text;
mod walk;

use std::env;
use std::fs;
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

use anyhow::{Context, Result, bail};
use clap::Parser;

/// Inject GPLv3 license headers into source files.
#[derive(Parser, Debug)]
#[command(name = "add-gplv3-headers", about, long_about = None)]
struct Cli {
    /// Use full GPLv3 boilerplate instead of SPDX identifier (default: SPDX)
    #[arg(long)]
    full: bool,

    /// Skip injecting the 'show w'/'show c' notice into CLI-capable files
    #[arg(long)]
    no_interactive: bool,

    /// Preview what would change without writing any files
    #[arg(long)]
    dry_run: bool,
}

fn main() -> ExitCode {
    match run() {
        Ok(code) => code,
        Err(e) => {
            eprintln!("Error: {e:#}");
            ExitCode::FAILURE
        }
    }
}

fn run() -> Result<ExitCode> {
    let cli = Cli::parse();
    let spdx_mode = !cli.full;
    let add_interactive = !cli.no_interactive;
    let dry_run = cli.dry_run;

    println!("=== GPLv3 Header Injector ===");
    if dry_run {
        println!("  [DRY RUN — no files will be written]\n");
    }
    println!(
        "  Header mode        : {}",
        if spdx_mode {
            "SPDX identifier"
        } else {
            "full boilerplate"
        }
    );
    println!(
        "  Interactive notice : {}\n",
        if add_interactive {
            "yes (show w / show c)"
        } else {
            "no"
        }
    );

    let saved_holder = config::saved_holder()?;
    let holder_prompt = if saved_holder.is_empty() {
        "Copyright holder name  : ".to_owned()
    } else {
        format!("Copyright holder name [{saved_holder}] : ")
    };
    let holder = or_default(prompt(&holder_prompt)?, &saved_holder);
    if holder.is_empty() {
        println!("Error: copyright holder name cannot be empty.");
        return Ok(ExitCode::FAILURE);
    }
    let program = or_default(prompt("Program / project name : ")?, &holder);
    let root_dir = or_default(prompt("Project root directory [.] : ")?, ".");

    if !Path::new(&root_dir).is_dir() {
        println!("Error: '{root_dir}' is not a valid directory.");
        return Ok(ExitCode::FAILURE);
    }

    config::save_holder(&holder)?;

    let year = date::current_year()?;
    println!("\nScanning '{}'...\n", abspath(&root_dir)?);

    let (lic_status, lic_msg) = license_file::ensure_license_file(Path::new(&root_dir), dry_run);
    println!("  {} {}\n", lic_status.tag(), lic_msg);

    let opts = style::Options {
        year,
        holder: &holder,
        program: &program,
        spdx_mode,
        add_interactive,
    };
    let mut modified = 0usize;
    let mut with_notice = 0usize;
    for (path, ext) in walk::collect_files(Path::new(&root_dir)) {
        let cfg = style::file_config(&ext).context("walk yields only registered types")?;
        let bytes = fs::read(&path).with_context(|| format!("reading {}", path.display()))?;
        let text = text::universal_newlines(&String::from_utf8_lossy(&bytes));
        let (new_content, notice_added) = style::transform(&text, cfg, &opts);
        if !dry_run {
            fs::write(&path, new_content).with_context(|| format!("writing {}", path.display()))?;
        }
        if notice_added {
            with_notice += 1;
            println!("  [+][n] {}", path.display());
        } else {
            modified += 1;
            println!("  [+]   {}", path.display());
        }
    }

    let total = modified + with_notice;
    println!("\nDone — {total} file(s) updated ({with_notice} with interactive notice).");
    if dry_run {
        println!("  [DRY RUN — no files were written]");
    }
    Ok(ExitCode::SUCCESS)
}

/// One line from stdin after the prompt, stripped. End of input is an error, as
/// Python's `input()` raising EOFError.
fn prompt(text: &str) -> Result<String> {
    print!("{text}");
    io::stdout().flush()?;
    let mut line = String::new();
    if io::stdin().read_line(&mut line)? == 0 {
        bail!("end of input while reading a prompt");
    }
    Ok(line.trim().to_owned())
}

/// Python's `input().strip() or default`.
fn or_default(input: String, default: &str) -> String {
    if input.is_empty() {
        default.to_owned()
    } else {
        input
    }
}

/// `os.path.abspath`: join with the working directory and normalise.
fn abspath(root: &str) -> Result<String> {
    let joined = if Path::new(root).is_absolute() {
        PathBuf::from(root)
    } else {
        env::current_dir()?.join(root)
    };
    Ok(normpath(&joined.to_string_lossy()))
}

/// `posixpath.normpath` for the cases the CLI produces.
fn normpath(path: &str) -> String {
    let absolute = path.starts_with('/');
    let mut parts: Vec<&str> = Vec::new();
    for part in path.split('/') {
        match part {
            "" | "." => {}
            ".." => {
                if parts.last().is_some_and(|last| *last != "..") {
                    parts.pop();
                } else if !absolute {
                    parts.push("..");
                }
            }
            other => parts.push(other),
        }
    }
    let body = parts.join("/");
    if absolute {
        format!("/{body}")
    } else if body.is_empty() {
        ".".to_owned()
    } else {
        body
    }
}

#[cfg(test)]
mod tests {
    use super::normpath;

    #[test]
    fn normpath_matches_posixpath() {
        assert_eq!(normpath("/a/b/../c/./d/"), "/a/c/d");
        assert_eq!(normpath("/.."), "/");
        assert_eq!(normpath("a/../.."), "..");
        assert_eq!(normpath("./x"), "x");
        assert_eq!(normpath(""), ".");
    }
}
