//! Parity with the Python oracle, plus idempotence.
//!
//! Each test copies `tests/fixtures/input` to a scratch directory, runs the
//! binary there, and compares the result with the recorded Python output in
//! `tests/fixtures/expected/<mode>` (byte for byte), or with
//! `tests/fixtures/dry-run/<mode>.stdout`. The year is pinned through
//! `LICENSE_INJECTOR_YEAR` and the config goes to a scratch directory.

use std::collections::BTreeMap;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};
use std::time::{SystemTime, UNIX_EPOCH};

const YEAR: &str = "2026";
const STDIN: &str = "Fixture Holder\nFixture Program\n.\n";

/// (mode name, flags). Each name is also the fixture directory.
const MODES: [(&str, &[&str]); 4] = [
    ("spdx-notice", &[]),
    ("full-notice", &["--full"]),
    ("spdx-no-notice", &["--no-interactive"]),
    ("full-no-notice", &["--full", "--no-interactive"]),
];

/// (fixture name, flags) for dry runs; stdout only.
const DRY_RUNS: [(&str, &[&str]); 4] = [
    ("dry-run-spdx-notice", &["--dry-run"]),
    ("dry-run-full-notice", &["--dry-run", "--full"]),
    ("dry-run-spdx-no-notice", &["--dry-run", "--no-interactive"]),
    (
        "dry-run-full-no-notice",
        &["--dry-run", "--full", "--no-interactive"],
    ),
];

fn fixtures() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures")
}

/// A scratch directory under the system temp dir, removed when dropped.
struct Scratch(PathBuf);

impl Scratch {
    fn new(tag: &str) -> Self {
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_or(0, |d| d.as_nanos());
        let dir = std::env::temp_dir().join(format!(
            "license-injector-{tag}-{}-{nanos}",
            std::process::id()
        ));
        fs::create_dir_all(&dir).expect("create scratch dir");
        Scratch(dir)
    }

    fn path(&self) -> &Path {
        &self.0
    }
}

impl Drop for Scratch {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn copy_tree(src: &Path, dst: &Path) {
    fs::create_dir_all(dst).expect("create dst");
    for entry in fs::read_dir(src).expect("read src") {
        let entry = entry.expect("entry");
        let to = dst.join(entry.file_name());
        if entry.file_type().expect("type").is_dir() {
            copy_tree(&entry.path(), &to);
        } else {
            fs::copy(entry.path(), to).expect("copy file");
        }
    }
}

/// Every regular file under `root`, keyed by its '/'-separated relative path.
fn snapshot(root: &Path) -> BTreeMap<String, Vec<u8>> {
    fn visit(base: &Path, dir: &Path, out: &mut BTreeMap<String, Vec<u8>>) {
        for entry in fs::read_dir(dir).expect("read dir") {
            let entry = entry.expect("entry");
            let path = entry.path();
            if entry.file_type().expect("type").is_dir() {
                visit(base, &path, out);
            } else {
                let rel = path.strip_prefix(base).expect("under base");
                let key = rel
                    .components()
                    .map(|c| c.as_os_str().to_string_lossy().into_owned())
                    .collect::<Vec<_>>()
                    .join("/");
                out.insert(key, fs::read(&path).expect("read file"));
            }
        }
    }
    let mut out = BTreeMap::new();
    visit(root, root, &mut out);
    out
}

fn run_tool(tree: &Path, config_dir: &Path, flags: &[&str], stdin: &str) -> Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_add-gplv3-headers"))
        .args(flags)
        .current_dir(tree)
        .env("LICENSE_INJECTOR_CONFIG_DIR", config_dir)
        .env("LICENSE_INJECTOR_YEAR", YEAR)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("spawn add-gplv3-headers");
    child
        .stdin
        .take()
        .expect("stdin")
        .write_all(stdin.as_bytes())
        .expect("write stdin");
    child.wait_with_output().expect("wait")
}

fn assert_same_tree(
    actual: &BTreeMap<String, Vec<u8>>,
    expected: &BTreeMap<String, Vec<u8>>,
    what: &str,
) {
    let actual_names: Vec<&String> = actual.keys().collect();
    let expected_names: Vec<&String> = expected.keys().collect();
    assert_eq!(actual_names, expected_names, "{what}: file sets differ");
    for (name, want) in expected {
        let got = &actual[name];
        assert!(
            got == want,
            "{what}: {name} differs from the Python oracle\n--- expected\n{}\n--- got\n{}",
            String::from_utf8_lossy(want),
            String::from_utf8_lossy(got)
        );
    }
}

#[test]
fn write_modes_match_python_oracle_byte_for_byte() {
    for (mode, flags) in MODES {
        let tree = Scratch::new(mode);
        let config = Scratch::new("config");
        copy_tree(&fixtures().join("input"), tree.path());
        let out = run_tool(tree.path(), config.path(), flags, STDIN);
        assert!(
            out.status.success(),
            "{mode}: exit {:?}\n{}",
            out.status,
            String::from_utf8_lossy(&out.stderr)
        );
        let expected = snapshot(&fixtures().join("expected").join(mode));
        assert_same_tree(&snapshot(tree.path()), &expected, mode);
    }
}

#[test]
fn second_run_changes_nothing() {
    for (mode, flags) in MODES {
        let tree = Scratch::new(mode);
        let config = Scratch::new("config");
        copy_tree(&fixtures().join("input"), tree.path());
        let first = run_tool(tree.path(), config.path(), flags, STDIN);
        assert!(first.status.success(), "{mode}: first run failed");
        let after_first = snapshot(tree.path());
        let second = run_tool(tree.path(), config.path(), flags, STDIN);
        assert!(second.status.success(), "{mode}: second run failed");
        assert_same_tree(
            &snapshot(tree.path()),
            &after_first,
            &format!("{mode} second run"),
        );
    }
}

#[test]
fn dry_run_writes_nothing_and_prints_python_stdout() {
    let input = snapshot(&fixtures().join("input"));
    for (name, flags) in DRY_RUNS {
        let tree = Scratch::new(name);
        let config = Scratch::new("config");
        copy_tree(&fixtures().join("input"), tree.path());
        let canonical = fs::canonicalize(tree.path()).expect("canonicalize");
        let out = run_tool(tree.path(), config.path(), flags, STDIN);
        assert!(out.status.success(), "{name}: exit {:?}", out.status);
        assert_same_tree(&snapshot(tree.path()), &input, &format!("{name} tree"));
        let stdout = String::from_utf8(out.stdout)
            .expect("utf-8 stdout")
            .replace(canonical.to_string_lossy().as_ref(), "<ROOT>");
        let want = fs::read_to_string(fixtures().join("dry-run").join(format!("{name}.stdout")))
            .expect("read dry-run fixture");
        assert_eq!(
            sorted_lines(&stdout),
            sorted_lines(&want),
            "{name}: stdout differs"
        );
    }
}

#[test]
fn dry_run_without_license_reports_fetch_and_fetches_nothing() {
    let tree = Scratch::new("dry-run-no-license");
    let config = Scratch::new("config");
    copy_tree(&fixtures().join("input"), tree.path());
    fs::remove_file(tree.path().join("LICENSE.txt")).expect("remove LICENSE.txt");
    let canonical = fs::canonicalize(tree.path()).expect("canonicalize");
    let out = run_tool(tree.path(), config.path(), &["--dry-run"], STDIN);
    assert!(out.status.success());
    assert!(
        !tree.path().join("LICENSE.txt").exists(),
        "dry run must not fetch"
    );
    let stdout = String::from_utf8(out.stdout)
        .expect("utf-8")
        .replace(canonical.to_string_lossy().as_ref(), "<ROOT>");
    let want =
        fs::read_to_string(fixtures().join("dry-run/dry-run-no-license.stdout")).expect("fixture");
    assert_eq!(sorted_lines(&stdout), sorted_lines(&want));
}

/// The Python lists files in filesystem order, which is not fixed, so compare the set of lines.
fn sorted_lines(text: &str) -> Vec<String> {
    let mut lines: Vec<String> = text.lines().map(str::to_owned).collect();
    lines.sort();
    lines
}
