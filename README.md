# LicenseInjector


> **2026-11-12:** the command-line tool is now Rust (`src/`, `cargo run --release --`), checked
> byte for byte against the Python on the fixtures in `tests/`. The Python files stay only for
> the Tk GUI, and **both are broken as committed**: `add_gplv3_headers.py` uses `_HDR_START`,
> `_HDR_END`, `_NTC_START`, `_NTC_END` without defining them, so any run stops at the first file.
> Whether the GUI is ported (on `iced`) or dropped is Nova's call.

A command-line tool and GUI for injecting, updating, and managing GNU GPLv3
license headers across a source tree. Handles multiple languages, respects
shebangs and doctypes, and generates interactive `show w` / `show c` startup
notices for CLI programs.

---

## Features

- **SPDX or full boilerplate** — inject a compact `SPDX-License-Identifier`
  line or the complete GPLv3 copyright block, switchable per run
- **Update in place** — re-running on already-licensed files strips the old
  header and notice and rewrites them cleanly; no duplicates
- **Interactive notice** — CLI-capable files (Python, JS/TS, Shell) get
  `gplv3_notice()` and `gplv3_handle()` stubs for `show w` / `show c` as
  recommended by the GPLv3 preamble
- **LICENSE.txt auto-fetch** — checks the project root for `LICENSE.txt` and
  fetches the canonical plain-text GPLv3 from `gnu.org` if it's missing
- **Persistent config** — remembers the copyright holder's name between
  sessions in a local `.gplv3_injector_config.json`
- **Dry-run mode** — preview every change without writing a single byte
- **GUI frontend** — Tkinter-based interface with per-file status badges,
  filter bar, select-all/none, and live stats

---

## Supported File Types

| Extension(s)       | Comment style | Interactive notice |
|--------------------|---------------|--------------------|
| `.py`              | `#`           | ✅ Python           |
| `.js` `.ts` `.tsx` | `/* */`       | ✅ JavaScript       |
| `.sh` `.bash`      | `#`           | ✅ Shell            |
| `.html`            | `<!-- -->`    | —                  |
| `.css`             | `/* */`       | —                  |
| `.c` `.cpp` `.h`   | `/* */`       | —                  |

---

## Installation

No package installation required. Just clone or download the two files and
keep them in the same directory:

```
LicenseInjector/
├── add_gplv3_headers.py      # backend + CLI
└── add_gplv3_headers_gui.py  # optional GUI frontend
```

**Requirements:** Python 3.10+ (uses `match`/`case`). Tkinter is needed only
for the GUI — it ships with most Python distributions but may need a separate
install on some Linux setups:

```bash
# Debian / Ubuntu
sudo apt install python3-tk
```

---

## Usage

### Command line

```bash
cargo run --release -- [--full] [--no-interactive] [--dry-run]
# or install once, then run `add-gplv3-headers` directly:
cargo install --path .
```

The CLI is the Rust binary `add-gplv3-headers`. The GUI still loads the Python
module `add_gplv3_headers.py`, so keep that file alongside it.

| Flag               | Effect                                                       |
|--------------------|--------------------------------------------------------------|
| *(default)*        | SPDX identifier header, interactive notice enabled           |
| `--full`           | Full GPLv3 boilerplate instead of SPDX line                  |
| `--no-interactive` | Skip `show w` / `show c` notice in CLI files                 |
| `--dry-run`        | Preview changes; write nothing                               |

You'll be prompted for:
- **Copyright holder name** — remembered for next time
- **Program / project name** — used in the interactive notice
- **Project root directory** — defaults to `.`

The tool then scans recursively, skipping hidden directories, and reports each
file with a status tag:

```
[+]   src/main.py
[+][n] src/cli.sh        ← notice injected
[=]   LICENSE.txt already present.
```

### GUI

```bash
python3 add_gplv3_headers_gui.py
```

1. Pick a project root with the `…` browser or type it directly, then click
   **[ SCAN ]**
2. Each file appears with coloured extension badge and status badges:
   - `[SPDX]` — SPDX identifier present
   - `[FULL]` — full boilerplate present
   - `[NONE]` — no license header
   - `[n]` — interactive notice injected
3. Check the files you want to process (unlicensed files are pre-checked),
   fill in the copyright fields, configure options, and click
   **[ INJECT HEADERS ]**

Badges refresh automatically after injection so you can see the before/after
without re-scanning.

---

## How it works

### Header injection

After preserving any shebang (`#!/...`) or `<!DOCTYPE>` on the first line,
the tool inserts a comment block immediately below. SPDX mode produces:

```python
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Your Name
```

Full mode produces the complete "This program is free software..." paragraph.

### Header stripping (for updates)

On files that already have a header, the tool locates and removes:
- The contiguous comment block after the shebang/doctype that contains a
  license marker
- The interactive notice block at the end of the file (identified by the
  `GPLv3 interactive notice` sentinel line)

It then re-injects fresh content, making reruns fully idempotent.

### Interactive notice

For CLI file types, two functions are appended at the end of the file:

- **`gplv3_notice()`** — call at program startup to print the short notice
- **`gplv3_handle(cmd)`** — returns truthy and prints the relevant text when
  `cmd` is `"show w"` or `"show c"`; drop it into your input loop

---

## Configuration

`.gplv3_injector_config.json` is written next to the binary (or the script, for
the GUI) and stores the last-used copyright holder name. You can edit it directly:

```json
{
  "holder": "Your Name or Organisation"
}
```

---

## Roadmap

### Additional licenses
- [ ] MIT
- [ ] Apache 2.0
- [ ] LGPL v2.1 / v3
- [ ] Mozilla Public License 2.0
- [ ] AGPL v3
- [ ] BSD 2-clause / 3-clause
- [ ] Creative Commons (CC0, CC-BY, CC-BY-SA) for non-code assets
- [ ] EUPL (European Union Public Licence)
- [ ] License selection prompt / flag (`--license mit`, `--license apache2`)

### Additional file types
- [ ] Rust (`.rs`) — `//` line comments
- [ ] Go (`.go`) — `//` line comments
- [ ] Java (`.java`) — `/* */` block
- [ ] Kotlin (`.kt`) — `/* */` block
- [ ] Swift (`.swift`) — `//` line comments
- [ ] Ruby (`.rb`) — `#` line comments
- [ ] PHP (`.php`) — `/* */` block
- [ ] Lua (`.lua`) — `--` line comments
- [ ] Makefile / `CMakeLists.txt` — `#` line comments
- [ ] YAML / TOML — `#` line comments
- [ ] SQL (`.sql`) — `--` line comments
- [ ] Assembly (`.asm`, `.s`) — `;` line comments

### Features
- [ ] Per-project config (`.licenseinjector.json` in project root) to pin
      license, holder, and file-type inclusions/exclusions
- [ ] `.gitignore`-aware scanning (skip ignored paths)
- [ ] Git pre-commit hook installer
- [ ] CI/CD mode — non-zero exit if any files are unlicensed
- [ ] SPDX SBOM export
- [ ] Batch rename: update year in existing copyright lines without
      changing the rest of the header
- [ ] VS Code / Neovim plugin wrappers

---

## License

LicenseInjector is itself released under the GNU General Public License v3.0
or later. See [LICENSE.txt](LICENSE.txt) for the full text.
