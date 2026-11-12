//! `LICENSE.txt` in the project root: keep it if present, otherwise fetch the
//! GPLv3 text from gnu.org.
//!
//! The Python fetches with urllib. This port shells out to `curl` because the
//! crate has no TLS dependency. That is the only deviation in this module.
//! `curl` rather than an HTTP crate: an HTTP crate would add a TLS stack for one download.

use std::fs;
use std::path::Path;
use std::process::Command;

use anyhow::{Context, Result, bail};

const GPLV3_URL: &str = "https://www.gnu.org/licenses/gpl-3.0.txt";
const LICENSE_FILENAME: &str = "LICENSE.txt";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Status {
    Present,
    Written,
    WouldWrite,
    Failed,
}

impl Status {
    pub fn tag(self) -> &'static str {
        match self {
            Status::Present => "[=]",
            Status::Written => "[+]",
            Status::WouldWrite => "[~]",
            Status::Failed => "[!]",
        }
    }
}

pub fn ensure_license_file(root: &Path, dry_run: bool) -> (Status, String) {
    let dest = root.join(LICENSE_FILENAME);
    if dest.exists() {
        return (
            Status::Present,
            format!("{LICENSE_FILENAME} already present."),
        );
    }
    if dry_run {
        return (
            Status::WouldWrite,
            format!("{LICENSE_FILENAME} not found — would fetch from {GPLV3_URL}."),
        );
    }
    match fetch_text().and_then(|text| fs::write(&dest, text).context("writing LICENSE.txt")) {
        Ok(()) => (
            Status::Written,
            format!("Fetched GPLv3 and wrote {LICENSE_FILENAME}."),
        ),
        Err(e) => (
            Status::Failed,
            format!("Could not fetch GPLv3 license text: {e:#}"),
        ),
    }
}

fn fetch_text() -> Result<String> {
    let out = Command::new("curl")
        .args([
            "--fail",
            "--silent",
            "--show-error",
            "--location",
            "--max-time",
            "10",
            GPLV3_URL,
        ])
        .output()
        .context("running curl")?;
    if !out.status.success() {
        bail!("curl exited with {}", out.status);
    }
    String::from_utf8(out.stdout).context("response is not valid UTF-8")
}
