//! Directory walk that mirrors `os.walk` (not following symlinked directories),
//! skips hidden directories, and keeps only registered extensions. Entries are
//! sorted by name within each directory; the Python order is filesystem order.

use std::fs;
use std::path::{Path, PathBuf};

use crate::style::file_config;

/// Files to process under `root`, each with its lower-case extension.
pub fn collect_files(root: &Path) -> Vec<(PathBuf, String)> {
    let mut out = Vec::new();
    walk(root, &mut out);
    out
}

fn walk(dir: &Path, out: &mut Vec<(PathBuf, String)>) {
    // os.walk ignores directories it cannot read.
    let Ok(read) = fs::read_dir(dir) else {
        return;
    };
    let mut entries: Vec<fs::DirEntry> = read.filter_map(Result::ok).collect();
    entries.sort_by_key(|e| e.file_name());

    let mut subdirs = Vec::new();
    for entry in entries {
        let name = entry.file_name().to_string_lossy().into_owned();
        let path = dir.join(&name);
        let is_symlink = entry.file_type().is_ok_and(|t| t.is_symlink());
        // Follows symlinks, like DirEntry::is_dir in os.walk.
        let is_dir = fs::metadata(&path).is_ok_and(|m| m.is_dir());
        if is_dir {
            if !name.starts_with('.') && !is_symlink {
                subdirs.push(path);
            }
        } else {
            let ext = extension(&name);
            if file_config(&ext).is_some() {
                out.push((path, ext));
            }
        }
    }
    for sub in subdirs {
        walk(&sub, out);
    }
}

/// `os.path.splitext(name)[1].lower()`: leading dots are not an extension.
fn extension(name: &str) -> String {
    let trimmed = name.trim_start_matches('.');
    match trimmed.rfind('.') {
        Some(i) => trimmed[i..].to_lowercase(),
        None => String::new(),
    }
}

#[cfg(test)]
mod tests {
    use super::extension;

    #[test]
    fn extension_matches_splitext() {
        assert_eq!(extension("a.py"), ".py");
        assert_eq!(extension("UPPER.PY"), ".py");
        assert_eq!(extension(".dotted.py"), ".py");
        assert_eq!(extension(".bashrc"), "");
        assert_eq!(extension("a.b.sh"), ".sh");
        assert_eq!(extension("noext"), "");
    }
}
