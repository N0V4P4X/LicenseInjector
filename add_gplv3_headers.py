#!/usr/bin/env python3
# <<LICENSEINJECTOR:HEADER:START>>
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 N0V4-N3XU5
# <<LICENSEINJECTOR:HEADER:END>>

"""
Add GPLv3 license headers to source files.

Supports two modes:
  --spdx   Insert a single SPDX-License-Identifier line (default)
  --full   Insert the full GPLv3 boilerplate comment block

For CLI-capable file types (Python, JS/TS, Shell), an interactive startup
notice with 'show w' and 'show c' commands is also injected unless
--no-interactive is passed.

Usage:
    python3 add_gplv3_headers.py [--full] [--no-interactive] [--dry-run]
"""

import os
import sys
import argparse
from datetime import datetime

# ── License text ──────────────────────────────────────────────────────────────

FULL_BOILERPLATE = """\
Copyright (C) {year} {holder}

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.\
"""

# ── Interactive notice blocks (per language) ──────────────────────────────────
#
# Injected at the END of CLI-capable files so they don't interfere with
# imports/exports at the top. Placeholders: {program}, {year}, {holder}.
#
# Each block defines:
#   gplv3_notice()  — prints the short startup notice (call at program start)
#   gplv3_handle()  — returns truthy when it consumed a 'show w'/'show c' cmd

INTERACTIVE_NOTICE = {

"py": '''\

# ── GPLv3 interactive notice ──────────────────────────────────────────────────

_GPLv3_WARRANTY = (
    "THERE IS NO WARRANTY FOR THE PROGRAM, TO THE EXTENT PERMITTED BY\\n"
    "APPLICABLE LAW. EXCEPT WHEN OTHERWISE STATED IN WRITING THE COPYRIGHT\\n"
    'HOLDERS AND/OR OTHER PARTIES PROVIDE THE PROGRAM \\"AS IS\\" WITHOUT\\n'
    "WARRANTY OF ANY KIND, EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT\\n"
    "LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A\\n"
    "PARTICULAR PURPOSE. THE ENTIRE RISK AS TO THE QUALITY AND PERFORMANCE\\n"
    "OF THE PROGRAM IS WITH YOU.  (GPL-3.0-or-later §15)"
)

_GPLv3_CONDITIONS = (
    "You may convey verbatim copies of the Program's source code as you\\n"
    "receive it, in any medium, provided that you conspicuously and\\n"
    "appropriately publish on each copy an appropriate copyright notice and\\n"
    "disclaimer of warranty. (See GPL-3.0 §4-6 for full conditions.)\\n"
    "Full license: <https://www.gnu.org/licenses/gpl-3.0.html>"
)


def gplv3_notice():
    """Print the short GPLv3 startup notice. Call this at program startup."""
    print("{program}  Copyright (C) {year}  {holder}")
    print("This program comes with ABSOLUTELY NO WARRANTY; for details type 'show w'.")
    print("This is free software, and you are welcome to redistribute it")
    print("under certain conditions; type 'show c' for details.")


def gplv3_handle(cmd: str) -> bool:
    """
    Check whether *cmd* is a GPLv3 license command and handle it.
    Returns True if the command was consumed (caller should skip normal processing).
    """
    c = cmd.strip().lower()
    if c == "show w":
        print(_GPLv3_WARRANTY)
        return True
    if c == "show c":
        print(_GPLv3_CONDITIONS)
        return True
    return False

# ─────────────────────────────────────────────────────────────────────────────
''',

"js": '''\

// ── GPLv3 interactive notice ─────────────────────────────────────────────────

const _GPLv3_WARRANTY =
  "THERE IS NO WARRANTY FOR THE PROGRAM, TO THE EXTENT PERMITTED BY\\n" +
  "APPLICABLE LAW. EXCEPT WHEN OTHERWISE STATED IN WRITING THE COPYRIGHT\\n" +
  'HOLDERS AND/OR OTHER PARTIES PROVIDE THE PROGRAM "AS IS" WITHOUT\\n' +
  "WARRANTY OF ANY KIND, EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT\\n" +
  "LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A\\n" +
  "PARTICULAR PURPOSE. THE ENTIRE RISK AS TO THE QUALITY AND PERFORMANCE\\n" +
  "OF THE PROGRAM IS WITH YOU.  (GPL-3.0-or-later §15)";

const _GPLv3_CONDITIONS =
  "You may convey verbatim copies of the Program's source code as you\\n" +
  "receive it, in any medium, provided that you conspicuously and\\n" +
  "appropriately publish on each copy an appropriate copyright notice and\\n" +
  "disclaimer of warranty. (See GPL-3.0 §4-6 for full conditions.)\\n" +
  "Full license: <https://www.gnu.org/licenses/gpl-3.0.html>";

/**
 * Print the short GPLv3 startup notice. Call this at program startup.
 */
function gplv3Notice() {
  console.log("{program}  Copyright (C) {year}  {holder}");
  console.log("This program comes with ABSOLUTELY NO WARRANTY; for details type 'show w'.");
  console.log("This is free software, and you are welcome to redistribute it");
  console.log("under certain conditions; type 'show c' for details.");
}

/**
 * Check whether `cmd` is a GPLv3 license command and handle it.
 * Returns true if the command was consumed.
 * @param {string} cmd
 * @returns {boolean}
 */
function gplv3Handle(cmd) {
  switch (cmd.trim().toLowerCase()) {
    case "show w": console.log(_GPLv3_WARRANTY);    return true;
    case "show c": console.log(_GPLv3_CONDITIONS);  return true;
    default:       return false;
  }
}

// ─────────────────────────────────────────────────────────────────────────────
''',

"sh": '''\

# ── GPLv3 interactive notice ──────────────────────────────────────────────────

gplv3_notice() {
    echo "{program}  Copyright (C) {year}  {holder}"
    echo "This program comes with ABSOLUTELY NO WARRANTY; for details type 'show w'."
    echo "This is free software, and you are welcome to redistribute it"
    echo "under certain conditions; type 'show c' for details."
}

# Returns 0 (true) if the argument was a license command, 1 otherwise.
# Usage:  gplv3_handle "$user_input" || normal_processing "$user_input"
gplv3_handle() {
    case "${1}" in
        [Ss][Hh][Oo][Ww]" "[Ww])
            cat <<'EOF'
THERE IS NO WARRANTY FOR THE PROGRAM, TO THE EXTENT PERMITTED BY
APPLICABLE LAW. EXCEPT WHEN OTHERWISE STATED IN WRITING THE COPYRIGHT
HOLDERS AND/OR OTHER PARTIES PROVIDE THE PROGRAM "AS IS" WITHOUT
WARRANTY OF ANY KIND, EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A
PARTICULAR PURPOSE. THE ENTIRE RISK AS TO THE QUALITY AND PERFORMANCE
OF THE PROGRAM IS WITH YOU.  (GPL-3.0-or-later §15)
EOF
            return 0 ;;
        [Ss][Hh][Oo][Ww]" "[Cc])
            cat <<'EOF'
You may convey verbatim copies of the Program's source code as you
receive it, in any medium, provided that you conspicuously and
appropriately publish on each copy an appropriate copyright notice and
disclaimer of warranty. (See GPL-3.0 §4-6 for full conditions.)
Full license: <https://www.gnu.org/licenses/gpl-3.0.html>
EOF
            return 0 ;;
        *)
            return 1 ;;
    esac
}

# ─────────────────────────────────────────────────────────────────────────────
''',

}  # end INTERACTIVE_NOTICE

# ── Comment-style helpers ─────────────────────────────────────────────────────

def _wrap_block(text, open_, line_prefix, close_):
    lines = [open_]
    for line in text.splitlines():
        lines.append((line_prefix + line).rstrip())
    lines.append(close_)
    return "\n".join(lines) + "\n"

def make_hash_comment(text):
    return "\n".join(("# " + l).rstrip() for l in text.splitlines()) + "\n"

def make_block_comment(text):
    return _wrap_block(text, "/*", " * ", " */")

def make_html_comment(text):
    return _wrap_block(text, "<!--", "    ", "-->")

# ── File type registry ────────────────────────────────────────────────────────
#
#   comment_fn   callable(text) -> commented string
#   shebang      bool  — keep a leading #! on line 0
#   doctype      bool  — keep a leading <!DOCTYPE ...> on line 0
#   cli_notice   key into INTERACTIVE_NOTICE, or None

FILE_CONFIGS = {
    # Web
    ".html": dict(comment_fn=make_html_comment,  shebang=False, doctype=True,  cli_notice=None),
    ".css":  dict(comment_fn=make_block_comment,  shebang=False, doctype=False, cli_notice=None),
    # JavaScript / TypeScript
    ".js":   dict(comment_fn=make_block_comment,  shebang=True,  doctype=False, cli_notice="js"),
    ".ts":   dict(comment_fn=make_block_comment,  shebang=True,  doctype=False, cli_notice="js"),
    ".tsx":  dict(comment_fn=make_block_comment,  shebang=True,  doctype=False, cli_notice="js"),
    # Python
    ".py":   dict(comment_fn=make_hash_comment,   shebang=True,  doctype=False, cli_notice="py"),
    # Shell
    ".sh":   dict(comment_fn=make_hash_comment,   shebang=True,  doctype=False, cli_notice="sh"),
    ".bash": dict(comment_fn=make_hash_comment,   shebang=True,  doctype=False, cli_notice="sh"),
    # C / C++
    ".c":    dict(comment_fn=make_block_comment,  shebang=False, doctype=False, cli_notice=None),
    ".cpp":  dict(comment_fn=make_block_comment,  shebang=False, doctype=False, cli_notice=None),
    ".h":    dict(comment_fn=make_block_comment,  shebang=False, doctype=False, cli_notice=None),
}

ALREADY_LICENSED = [
    "GNU General Public License",
    "SPDX-License-Identifier",
]

# Unique delimiters wrapped around everything we inject.
# These strings are chosen to be distinctive enough to never appear
# organically in source — strip_existing keys off them exactly.
def _marker_comment(marker, comment_fn):
    """Wrap a marker string in the appropriate comment style."""
    return comment_fn(marker).rstrip("\n")

# ── Header / notice builders ──────────────────────────────────────────────────

def build_header(ext, *, year, holder, spdx_mode):
    cfg = FILE_CONFIGS[ext]
    if spdx_mode:
        text = f"SPDX-License-Identifier: GPL-3.0-or-later\nCopyright (C) {year} {holder}"
    else:
        text = FULL_BOILERPLATE.format(year=year, holder=holder)
    fn = cfg["comment_fn"]
    return (
        _marker_comment(_HDR_START, fn) + "\n" +
        fn(text) +
        _marker_comment(_HDR_END, fn) + "\n"
    )


def build_notice(ext, *, program, year, holder):
    key = FILE_CONFIGS[ext]["cli_notice"]
    if key is None:
        return None
    fn = FILE_CONFIGS[ext]["comment_fn"]
    tmpl = INTERACTIVE_NOTICE[key]
    body = (tmpl
            .replace("{program}", program)
            .replace("{year}",    str(year))
            .replace("{holder}",  holder))
    return (
        _marker_comment(_NTC_START, fn) + "\n" +
        body +
        _marker_comment(_NTC_END, fn) + "\n"
    )


def has_license(content):
    return _HDR_START in content or any(m in content for m in ALREADY_LICENSED)


# ── Strip existing header / notice ────────────────────────────────────────────

def _strip_between(text, start_marker, end_marker):
    """
    Remove the first occurrence of everything from a line containing
    *start_marker* through the line containing *end_marker*, inclusive,
    plus one optional blank line after the end marker.
    Returns the modified string, or the original if markers aren't found.
    """
    si = text.find(start_marker)
    if si == -1:
        return text
    # Walk back to start of that line
    line_start = text.rfind("\n", 0, si)
    line_start = 0 if line_start == -1 else line_start + 1

    ei = text.find(end_marker, si)
    if ei == -1:
        return text
    # Walk forward to end of that line
    line_end = text.find("\n", ei)
    line_end = len(text) if line_end == -1 else line_end + 1

    # Eat one optional blank line after the block
    if line_end < len(text) and text[line_end:line_end+1] == "\n":
        line_end += 1

    return text[:line_start] + text[line_end:]


def strip_existing(content, ext, **_kwargs):
    """Remove any previously injected header and/or notice, identified by
    their unique sentinel markers."""
    result = _strip_between(content, _NTC_START, _NTC_END)
    result = _strip_between(result,  _HDR_START, _HDR_END)
    return result


# ── Injection ─────────────────────────────────────────────────────────────────

def inject(filepath, ext, *, year, holder, program, spdx_mode, add_interactive, dry_run):
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    # Strip any previously injected header/notice before re-injecting.
    # This makes inject idempotent and allows updating existing headers.
    if has_license(content):
        content = strip_existing(content, ext)

    lines = content.splitlines(keepends=True)
    cfg   = FILE_CONFIGS[ext]
    insert_at = 0

    if cfg["shebang"] and lines and lines[0].startswith("#!"):
        insert_at = 1
    if cfg["doctype"] and lines and lines[0].strip().lower().startswith("<!doctype"):
        insert_at = 1

    header = build_header(ext, year=year, holder=holder, spdx_mode=spdx_mode)
    new_lines = lines[:insert_at] + [header + "\n"] + lines[insert_at:]
    new_content = "".join(new_lines)

    notice_added = False
    if add_interactive:
        notice = build_notice(ext, program=program, year=year, holder=holder)
        if notice:
            new_content = new_content.rstrip("\n") + "\n" + notice
            notice_added = True

    if not dry_run:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(new_content)

    return "modified+notice" if notice_added else "modified"

# ── Directory walk ────────────────────────────────────────────────────────────

def collect_files(root_dir):
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for filename in filenames:
            ext = os.path.splitext(filename)[1].lower()
            if ext in FILE_CONFIGS:
                yield os.path.join(dirpath, filename), ext

# ── Config persistence ────────────────────────────────────────────────────────

_HERE        = os.path.dirname(os.path.abspath(__file__))
_CONFIG_PATH = os.path.join(_HERE, ".gplv3_injector_config.json")

def load_config():
    """Return saved config dict, or {} if none exists yet."""
    try:
        import json
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return {}

def save_config(data: dict):
    """Persist *data* to the config file (merges with any existing keys)."""
    import json
    existing = load_config()
    existing.update(data)
    with open(_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2)

# ── LICENSE.txt management ────────────────────────────────────────────────────

_GPLv3_URL  = "https://www.gnu.org/licenses/gpl-3.0.txt"
_LICENSE_FILENAME = "LICENSE.txt"

def ensure_license_file(project_root: str, dry_run: bool = False) -> tuple:
    """
    Check for LICENSE.txt in *project_root* and create it if absent.
    Returns (status, message) where status is 'present', 'written', or 'failed'.
    In dry_run mode reports what would happen without writing.
    """
    dest = os.path.join(project_root, _LICENSE_FILENAME)
    if os.path.exists(dest):
        return "present", f"{_LICENSE_FILENAME} already present."
    if dry_run:
        return "would_write", f"{_LICENSE_FILENAME} not found — would fetch from {_GPLv3_URL}."
    try:
        import urllib.request
        with urllib.request.urlopen(_GPLv3_URL, timeout=10) as resp:
            text = resp.read().decode("utf-8")
        with open(dest, "w", encoding="utf-8") as f:
            f.write(text)
        return "written", f"Fetched GPLv3 and wrote {_LICENSE_FILENAME}."
    except Exception as exc:
        return "failed", f"Could not fetch GPLv3 license text: {exc}"

# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Inject GPLv3 license headers into source files.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Use full GPLv3 boilerplate instead of SPDX identifier (default: SPDX)",
    )
    parser.add_argument(
        "--no-interactive",
        action="store_true",
        help="Skip injecting the 'show w'/'show c' notice into CLI-capable files",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would change without writing any files",
    )
    args = parser.parse_args()

    spdx_mode       = not args.full
    add_interactive = not args.no_interactive
    dry_run         = args.dry_run

    print("=== GPLv3 Header Injector ===")
    if dry_run:
        print("  [DRY RUN — no files will be written]\n")
    print(f"  Header mode        : {'SPDX identifier' if spdx_mode else 'full boilerplate'}")
    print(f"  Interactive notice : {'yes (show w / show c)' if add_interactive else 'no'}\n")

    cfg = load_config()

    saved_holder = cfg.get("holder", "")
    holder_prompt = f"Copyright holder name [{saved_holder}] : " if saved_holder else "Copyright holder name  : "
    holder = input(holder_prompt).strip() or saved_holder
    if not holder:
        print("Error: copyright holder name cannot be empty.")
        sys.exit(1)

    program  = input("Program / project name : ").strip() or holder
    root_dir = input("Project root directory [.] : ").strip() or "."

    if not os.path.isdir(root_dir):
        print(f"Error: '{root_dir}' is not a valid directory.")
        sys.exit(1)

    save_config({"holder": holder})

    year = datetime.now().year
    print(f"\nScanning '{os.path.abspath(root_dir)}'...\n")

    lic_status, lic_msg = ensure_license_file(root_dir, dry_run=dry_run)
    tag = {"present": "[=]", "written": "[+]", "would_write": "[~]", "failed": "[!]"}[lic_status]
    print(f"  {tag} {lic_msg}\n")

    counts = {"modified": 0, "modified+notice": 0}
    TAGS   = {"modified": "[+]  ", "modified+notice": "[+][n]"}

    for filepath, ext in collect_files(root_dir):
        status = inject(
            filepath, ext,
            year=year, holder=holder, program=program,
            spdx_mode=spdx_mode, add_interactive=add_interactive,
            dry_run=dry_run,
        )
        counts[status] += 1
        print(f"  {TAGS[status]} {filepath}")

    total = counts["modified"] + counts["modified+notice"]
    print(
        f"\nDone — {total} file(s) updated "
        f"({counts['modified+notice']} with interactive notice)."
    )
    if dry_run:
        print("  [DRY RUN — no files were written]")


if __name__ == "__main__":
    main()
# <<LICENSEINJECTOR:NOTICE:START>>

# ── GPLv3 interactive notice ──────────────────────────────────────────────────

_GPLv3_WARRANTY = (
    "THERE IS NO WARRANTY FOR THE PROGRAM, TO THE EXTENT PERMITTED BY\n"
    "APPLICABLE LAW. EXCEPT WHEN OTHERWISE STATED IN WRITING THE COPYRIGHT\n"
    'HOLDERS AND/OR OTHER PARTIES PROVIDE THE PROGRAM \"AS IS\" WITHOUT\n'
    "WARRANTY OF ANY KIND, EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT\n"
    "LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A\n"
    "PARTICULAR PURPOSE. THE ENTIRE RISK AS TO THE QUALITY AND PERFORMANCE\n"
    "OF THE PROGRAM IS WITH YOU.  (GPL-3.0-or-later §15)"
)

_GPLv3_CONDITIONS = (
    "You may convey verbatim copies of the Program's source code as you\n"
    "receive it, in any medium, provided that you conspicuously and\n"
    "appropriately publish on each copy an appropriate copyright notice and\n"
    "disclaimer of warranty. (See GPL-3.0 §4-6 for full conditions.)\n"
    "Full license: <https://www.gnu.org/licenses/gpl-3.0.html>"
)


def gplv3_notice():
    """Print the short GPLv3 startup notice. Call this at program startup."""
    print("LicenseInjector  Copyright (C) 2026  N0V4-N3XU5")
    print("This program comes with ABSOLUTELY NO WARRANTY; for details type 'show w'.")
    print("This is free software, and you are welcome to redistribute it")
    print("under certain conditions; type 'show c' for details.")


def gplv3_handle(cmd: str) -> bool:
    """
    Check whether *cmd* is a GPLv3 license command and handle it.
    Returns True if the command was consumed (caller should skip normal processing).
    """
    c = cmd.strip().lower()
    if c == "show w":
        print(_GPLv3_WARRANTY)
        return True
    if c == "show c":
        print(_GPLv3_CONDITIONS)
        return True
    return False

# ─────────────────────────────────────────────────────────────────────────────
# <<LICENSEINJECTOR:NOTICE:END>>
