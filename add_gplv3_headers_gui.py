#!/usr/bin/env python3
# <<LICENSEINJECTOR:HEADER:START>>
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 N0V4-N3XU5
# <<LICENSEINJECTOR:HEADER:END>>

"""
GUI frontend for add_gplv3_headers.py
Place this file alongside add_gplv3_headers.py and run:
    python3 add_gplv3_headers_gui.py
"""

import os
import sys
import threading
import importlib.util
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox

# ── Load sibling backend ──────────────────────────────────────────────────────

def _load_backend():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "add_gplv3_headers.py")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Cannot find add_gplv3_headers.py at:\n{path}")
    spec = importlib.util.spec_from_file_location("_gplv3_backend", path)
    mod  = importlib.util.module_from_spec(spec)
    # Pretend we are NOT __main__ so argparse inside main() never fires
    mod.__name__ = "_gplv3_backend"
    spec.loader.exec_module(mod)
    for attr in ("inject", "collect_files", "has_license", "FILE_CONFIGS"):
        if not hasattr(mod, attr):
            raise AttributeError(
                f"add_gplv3_headers.py loaded OK but is missing '{attr}'. "
                f"Make sure it is the correct version."
            )
    return mod

# ── Status detection ──────────────────────────────────────────────────────────

def detect_status(filepath, backend):
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    except OSError:
        return "error", set()

    tags = set()
    if "LICENSEINJECTOR:HEADER" in content or "SPDX-License-Identifier" in content:
        tags.add("spdx")  # detected via marker; re-check below for full vs spdx
    if "GNU General Public License" in content:
        tags.add("full")
    # Distinguish SPDX from full within the marker block
    if "LICENSEINJECTOR:HEADER" in content:
        if "GNU General Public License" not in content:
            tags.discard("full")
        if "SPDX-License-Identifier" not in content:
            tags.discard("spdx")
        tags.add("spdx" if "SPDX-License-Identifier" in content else "full")
    if any(m in content for m in ("LICENSEINJECTOR:NOTICE", "gplv3_notice", "gplv3Notice",
                                   "gplv3_handle", "gplv3Handle")):
        tags.add("notice")
    if not tags:
        tags.add("none")

    for p in ("spdx", "full", "none"):
        if p in tags:
            return p, tags
    return "notice", tags

# ── Palette ───────────────────────────────────────────────────────────────────

PAL = dict(
    bg       = "#0d0f0d",
    panel    = "#121512",
    border   = "#1e2b1e",
    green    = "#39ff14",
    green_dk = "#1a7a06",
    green_lo = "#0e3d04",
    amber    = "#f5a623",
    red      = "#ff3a3a",
    text     = "#c8dcc8",
    text_dim = "#5a7a5a",
    mono     = "Courier",
)

STATUS_META = {
    "spdx":   dict(badge="SPDX", fg=PAL["green"],    desc="SPDX identifier present"),
    "full":   dict(badge="FULL", fg=PAL["amber"],    desc="Full boilerplate present"),
    "notice": dict(badge=" [n]", fg=PAL["green_dk"], desc="Interactive notice present"),
    "none":   dict(badge="NONE", fg=PAL["red"],      desc="No license header"),
    "error":  dict(badge=" ERR", fg=PAL["red"],      desc="Could not read file"),
}

EXT_COLORS = {
    ".py":   "#3b78ff", ".js":   "#f0db4f", ".ts":   "#3178c6",
    ".tsx":  "#61dafb", ".sh":   "#89e051", ".bash": "#89e051",
    ".html": "#e34c26", ".css":  "#563d7c", ".c":    "#888888",
    ".cpp":  "#f34b7d", ".h":    "#a97bff",
}

# ── App ───────────────────────────────────────────────────────────────────────

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("GPLv3 Header Injector")
        self.configure(bg=PAL["bg"])
        self.minsize(900, 640)
        self.geometry("1080x720")

        # Load backend after Tk root exists so any error can show a dialog
        try:
            self._backend = _load_backend()
        except Exception as exc:
            messagebox.showerror("Backend error", str(exc))
            self.destroy()
            return

        # All Tk vars explicitly parented to self
        self._scan_root   = tk.StringVar(self, value=os.getcwd())
        self._holder_var  = tk.StringVar(self)
        self._program_var = tk.StringVar(self)
        self._spdx_var    = tk.IntVar(self, value=1)
        self._inter_var   = tk.IntVar(self, value=1)
        self._dry_var     = tk.IntVar(self, value=0)
        self._filter_var  = tk.StringVar(self, value="all")

        # Pre-populate holder from saved config
        saved = self._backend.load_config()
        if saved.get("holder"):
            self._holder_var.set(saved["holder"])

        # Master list of row dicts: {path, ext, primary, tags, var}
        # vars live here permanently; widgets are recreated on render but
        # always re-bound to the same var objects.
        self._file_rows = []

        self._build_ui()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        hdr = tk.Frame(self, bg=PAL["bg"], pady=10)
        hdr.pack(fill="x", padx=20)
        tk.Label(hdr, text="// GPLv3", font=(PAL["mono"], 22, "bold"),
                 fg=PAL["green"], bg=PAL["bg"]).pack(side="left")
        tk.Label(hdr, text="header injector", font=(PAL["mono"], 14),
                 fg=PAL["text_dim"], bg=PAL["bg"]).pack(side="left", padx=(8,0), pady=(6,0))

        tk.Frame(self, bg=PAL["border"], height=1).pack(fill="x", padx=20)

        body = tk.Frame(self, bg=PAL["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=12)
        body.columnconfigure(0, weight=0, minsize=280)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        self._build_sidebar(body)
        self._build_file_panel(body)

        tk.Frame(self, bg=PAL["border"], height=1).pack(fill="x", padx=20)
        self._build_bottom_bar()

    def _build_sidebar(self, parent):
        side = tk.Frame(parent, bg=PAL["panel"], bd=0, padx=18, pady=18)
        side.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        def section(label):
            tk.Label(side, text=label, font=(PAL["mono"], 8),
                     fg=PAL["text_dim"], bg=PAL["panel"]).pack(anchor="w", pady=(14,2))
            tk.Frame(side, bg=PAL["border"], height=1).pack(fill="x", pady=(0,8))

        def entry(label, var):
            tk.Label(side, text=label, font=(PAL["mono"], 9),
                     fg=PAL["text"], bg=PAL["panel"]).pack(anchor="w")
            tk.Entry(side, textvariable=var, font=(PAL["mono"], 10),
                     bg=PAL["bg"], fg=PAL["green"], insertbackground=PAL["green"],
                     relief="flat", bd=4).pack(fill="x", pady=(2,8))

        # Target
        section("// TARGET")
        tk.Label(side, text="root directory", font=(PAL["mono"], 9),
                 fg=PAL["text"], bg=PAL["panel"]).pack(anchor="w")
        dir_row = tk.Frame(side, bg=PAL["panel"])
        dir_row.pack(fill="x", pady=(2,8))
        tk.Entry(dir_row, textvariable=self._scan_root, font=(PAL["mono"], 9),
                 bg=PAL["bg"], fg=PAL["green"], insertbackground=PAL["green"],
                 relief="flat", bd=4).pack(side="left", fill="x", expand=True)
        tk.Button(dir_row, text="…", font=(PAL["mono"], 10, "bold"),
                  bg=PAL["green_lo"], fg=PAL["green"], relief="flat", bd=0,
                  activebackground=PAL["green_dk"], activeforeground=PAL["bg"],
                  cursor="hand2", command=self._browse).pack(side="left", padx=(4,0))

        self._scan_btn = tk.Button(side, text="[ SCAN ]", font=(PAL["mono"], 10, "bold"),
                                   bg=PAL["green_lo"], fg=PAL["green"], relief="flat", bd=0,
                                   activebackground=PAL["green"], activeforeground=PAL["bg"],
                                   cursor="hand2", pady=6, command=self._scan)
        self._scan_btn.pack(fill="x", pady=(0,6))

        # Copyright
        section("// COPYRIGHT")
        entry("holder name", self._holder_var)
        entry("program / project", self._program_var)

        # Options — checkboxes with onvalue/offvalue to be bulletproof
        section("// OPTIONS")
        for label, var, desc in [
            ("SPDX mode",          self._spdx_var,  "identifier only"),
            ("interactive notice", self._inter_var, "show w / show c"),
            ("dry run",            self._dry_var,   "no writes"),
        ]:
            row = tk.Frame(side, bg=PAL["panel"])
            row.pack(fill="x", pady=2)
            tk.Checkbutton(row, text=label, variable=var,
                           onvalue=1, offvalue=0,
                           font=(PAL["mono"], 10), fg=PAL["text"], bg=PAL["panel"],
                           selectcolor=PAL["bg"], activebackground=PAL["panel"],
                           activeforeground=PAL["green"], relief="flat",
                           cursor="hand2").pack(side="left")
            tk.Label(row, text=desc, font=(PAL["mono"], 7),
                     fg=PAL["text_dim"], bg=PAL["panel"]).pack(side="left", padx=(4,0))

        # Legend
        section("// LEGEND")
        for key, meta in STATUS_META.items():
            row = tk.Frame(side, bg=PAL["panel"])
            row.pack(fill="x", pady=1)
            badge = meta["badge"]
            tk.Label(row, text=f"[{badge}]", font=(PAL["mono"], 9, "bold"),
                     fg=meta["fg"], bg=PAL["panel"], width=8, anchor="w").pack(side="left")
            tk.Label(row, text=meta["desc"], font=(PAL["mono"], 8),
                     fg=PAL["text_dim"], bg=PAL["panel"]).pack(side="left")

    def _build_file_panel(self, parent):
        right = tk.Frame(parent, bg=PAL["bg"])
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        # Toolbar
        toolbar = tk.Frame(right, bg=PAL["bg"])
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0,8))

        tk.Label(toolbar, text="filter:", font=(PAL["mono"], 9),
                 fg=PAL["text_dim"], bg=PAL["bg"]).pack(side="left")
        for val, lbl in [("all","all"),("none","unlicensed"),("spdx","spdx"),("full","full"),("notice","notice")]:
            tk.Radiobutton(toolbar, text=lbl, value=val, variable=self._filter_var,
                           font=(PAL["mono"], 9), fg=PAL["text"], bg=PAL["bg"],
                           selectcolor=PAL["bg"], activebackground=PAL["bg"],
                           activeforeground=PAL["green"], relief="flat",
                           cursor="hand2", command=self._render).pack(side="left", padx=(8,0))

        tk.Frame(toolbar, bg=PAL["bg"]).pack(side="left", expand=True)
        for lbl, fn in [("select all", self._select_all), ("select none", self._select_none)]:
            tk.Button(toolbar, text=lbl, font=(PAL["mono"], 8),
                      bg=PAL["green_lo"], fg=PAL["green"], relief="flat", bd=0,
                      activebackground=PAL["green_dk"], activeforeground=PAL["bg"],
                      cursor="hand2", padx=8, pady=2, command=fn).pack(side="left", padx=(4,0))

        # Scrollable list
        list_frame = tk.Frame(right, bg=PAL["border"], bd=1, relief="flat")
        list_frame.grid(row=1, column=0, sticky="nsew")
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        self._canvas = tk.Canvas(list_frame, bg=PAL["bg"], highlightthickness=0)
        self._canvas.grid(row=0, column=0, sticky="nsew")

        sb = tk.Scrollbar(list_frame, orient="vertical", command=self._canvas.yview,
                          bg=PAL["border"], troughcolor=PAL["bg"])
        sb.grid(row=0, column=1, sticky="ns")
        self._canvas.configure(yscrollcommand=sb.set)

        self._list_inner = tk.Frame(self._canvas, bg=PAL["bg"])
        self._list_win   = self._canvas.create_window((0,0), window=self._list_inner, anchor="nw")

        self._list_inner.bind("<Configure>",
            lambda e: self._canvas.configure(scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>",
            lambda e: self._canvas.itemconfig(self._list_win, width=e.width))

        # Bind scroll globally so any widget under the cursor forwards to the
        # canvas — without touching individual widget event chains (which was
        # swallowing Checkbutton clicks).
        self.bind_all("<MouseWheel>",
            lambda e: self._canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        self.bind_all("<Button-4>",
            lambda e: self._canvas.yview_scroll(-1, "units"))
        self.bind_all("<Button-5>",
            lambda e: self._canvas.yview_scroll(1, "units"))

        self._placeholder = tk.Label(self._list_inner,
            text="scan a directory to load files →",
            font=(PAL["mono"], 11), fg=PAL["text_dim"], bg=PAL["bg"])
        self._placeholder.pack(pady=60)

        # Stats bar
        self._stats_var = tk.StringVar(self, value="no files loaded")
        tk.Label(right, textvariable=self._stats_var, font=(PAL["mono"], 8),
                 fg=PAL["text_dim"], bg=PAL["bg"], anchor="w").grid(
                 row=2, column=0, sticky="ew", pady=(4,0))

    def _build_bottom_bar(self):
        bar = tk.Frame(self, bg=PAL["bg"], pady=10)
        bar.pack(fill="x", padx=20)

        self._status_var = tk.StringVar(self, value="ready.")
        tk.Label(bar, textvariable=self._status_var, font=(PAL["mono"], 9),
                 fg=PAL["text_dim"], bg=PAL["bg"]).pack(side="left")

        self._run_btn = tk.Button(bar, text="[ INJECT HEADERS ]",
                                  font=(PAL["mono"], 12, "bold"),
                                  bg=PAL["green_lo"], fg=PAL["green"], relief="flat", bd=0,
                                  activebackground=PAL["green"], activeforeground=PAL["bg"],
                                  cursor="hand2", padx=20, pady=8, command=self._run)
        self._run_btn.pack(side="right")

    # ── Scan ──────────────────────────────────────────────────────────────────

    def _browse(self):
        d = filedialog.askdirectory(initialdir=self._scan_root.get())
        if d:
            self._scan_root.set(d)

    def _scan(self):
        root = self._scan_root.get()
        if not os.path.isdir(root):
            messagebox.showerror("Invalid directory", f"Not a directory:\n{root}")
            return
        self._set_status("scanning…")
        self._scan_btn.config(state="disabled")

        def _work():
            raw = []
            for filepath, ext in self._backend.collect_files(root):
                primary, tags = detect_status(filepath, self._backend)
                raw.append(dict(path=filepath, ext=ext, primary=primary, tags=tags))
            self.after(0, lambda: self._on_scan_done(raw))

        threading.Thread(target=_work, daemon=True).start()

    def _on_scan_done(self, raw):
        # Build row dicts with fresh IntVars on the main thread
        self._file_rows = []
        for r in raw:
            var = tk.IntVar(self, value=(1 if r["primary"] == "none" else 0))
            self._file_rows.append({**r, "var": var})

        self._placeholder.pack_forget()
        self._render()
        self._update_stats()
        self._set_status(f"found {len(self._file_rows)} file(s).")
        self._scan_btn.config(state="normal")

    # ── Render ────────────────────────────────────────────────────────────────

    def _visible_rows(self):
        f = self._filter_var.get()
        if f == "all":
            return self._file_rows
        return [r for r in self._file_rows if f in r["tags"]]

    def _render(self):
        """Rebuild the file list widget tree from _file_rows."""
        for w in self._list_inner.winfo_children():
            w.destroy()

        rows = self._visible_rows()
        if not rows:
            tk.Label(self._list_inner, text="no matching files.",
                     font=(PAL["mono"], 11), fg=PAL["text_dim"], bg=PAL["bg"]).pack(pady=40)
            return

        for i, row in enumerate(rows):
            self._make_row(i, row)

    def _make_row(self, i, row):
        bg = PAL["bg"] if i % 2 == 0 else PAL["panel"]
        frame = tk.Frame(self._list_inner, bg=bg, pady=4, padx=8)
        frame.pack(fill="x")
        frame.columnconfigure(2, weight=1)

        # Checkbox — bound to the persistent var in the row dict
        tk.Checkbutton(frame, variable=row["var"], onvalue=1, offvalue=0,
                       bg=bg, selectcolor=PAL["bg"], activebackground=bg,
                       relief="flat", cursor="hand2",
                       command=self._update_stats).grid(row=0, column=0, padx=(0,6))

        # Extension badge
        ecol = EXT_COLORS.get(row["ext"], PAL["text_dim"])
        tk.Label(frame, text=row["ext"], font=(PAL["mono"], 8, "bold"),
                 fg=ecol, bg=bg, width=6, anchor="e").grid(row=0, column=1, padx=(0,10))

        # Path
        try:
            rel = os.path.relpath(row["path"], self._scan_root.get())
        except ValueError:
            rel = row["path"]
        dir_part, file_part = os.path.dirname(rel), os.path.basename(rel)

        path_frame = tk.Frame(frame, bg=bg)
        path_frame.grid(row=0, column=2, sticky="w")
        if dir_part:
            tk.Label(path_frame, text=dir_part + os.sep,
                     font=(PAL["mono"], 9), fg=PAL["text_dim"], bg=bg).pack(side="left")
        tk.Label(path_frame, text=file_part,
                 font=(PAL["mono"], 9, "bold"), fg=PAL["text"], bg=bg).pack(side="left")

        # Status badges
        badges = tk.Frame(frame, bg=bg)
        badges.grid(row=0, column=3, padx=(12,0))
        for tag in ("spdx", "full", "none"):
            if tag in row["tags"]:
                meta  = STATUS_META[tag]
                badge = meta["badge"]
                tk.Label(badges, text=f"[{badge}]",
                         font=(PAL["mono"], 8, "bold"),
                         fg=meta["fg"], bg=bg).pack(side="left", padx=2)
        if "notice" in row["tags"]:
            tk.Label(badges, text="[n]", font=(PAL["mono"], 8, "bold"),
                     fg=STATUS_META["notice"]["fg"], bg=bg).pack(side="left", padx=2)

    # ── Selection ─────────────────────────────────────────────────────────────

    def _select_all(self):
        for r in self._visible_rows():
            r["var"].set(True)
        self._update_stats()

    def _select_none(self):
        for r in self._visible_rows():
            r["var"].set(False)
        self._update_stats()

    # ── Stats ─────────────────────────────────────────────────────────────────

    def _update_stats(self):
        rows      = self._file_rows
        n_spdx    = sum(1 for r in rows if "spdx"   in r["tags"])
        n_full    = sum(1 for r in rows if "full"   in r["tags"])
        n_notice  = sum(1 for r in rows if "notice" in r["tags"])
        n_none    = sum(1 for r in rows if "none"   in r["tags"])
        n_sel     = sum(1 for r in rows if r["var"].get())
        self._stats_var.set(
            f"{len(rows)} files  |  spdx:{n_spdx}  full:{n_full}  "
            f"notice:{n_notice}  unlicensed:{n_none}  |  selected:{n_sel}"
        )

    # ── Run ───────────────────────────────────────────────────────────────────

    def _run(self):
        holder = self._holder_var.get().strip()
        if not holder:
            messagebox.showerror("Missing field", "Please enter a copyright holder name.")
            return
        selected = [r for r in self._file_rows if r["var"].get()]
        if not selected:
            messagebox.showwarning("Nothing selected", "No files are checked for processing.")
            return

        program   = self._program_var.get().strip() or holder
        spdx_mode = self._spdx_var.get()
        add_inter = self._inter_var.get()
        dry_run   = self._dry_var.get()
        year      = datetime.now().year
        root_dir  = self._scan_root.get()

        # Persist holder name for next session
        if not dry_run:
            self._backend.save_config({"holder": holder})

        self._run_btn.config(state="disabled")
        self._set_status("running…")

        def _work():
            # Check / fetch LICENSE.txt first
            lic_status, lic_msg = self._backend.ensure_license_file(root_dir, dry_run=dry_run)
            results = {}
            for row in selected:
                try:
                    status = self._backend.inject(
                        row["path"], row["ext"],
                        year=year, holder=holder, program=program,
                        spdx_mode=spdx_mode, add_interactive=add_inter,
                        dry_run=dry_run,
                    )
                except Exception as exc:
                    status = f"error: {exc}"
                results[row["path"]] = status
            self.after(0, lambda: self._on_run_done(results, lic_status, lic_msg))

        threading.Thread(target=_work, daemon=True).start()

    def _on_run_done(self, results, lic_status, lic_msg):
        modified = sum(1 for s in results.values() if s.startswith("modified"))
        errors   = sum(1 for s in results.values() if s.startswith("error"))

        dry_tag = " [DRY RUN]" if self._dry_var.get() else ""
        self._set_status(f"done{dry_tag} — {modified} modified, {errors} errors.")
        self._run_btn.config(state="normal")

        # Refresh tags on processed rows, then re-render in place
        for row in self._file_rows:
            if row["path"] in results and not results[row["path"]].startswith("error"):
                row["primary"], row["tags"] = detect_status(row["path"], self._backend)

        self._render()
        self._update_stats()

        # Report LICENSE.txt outcome
        if lic_status == "written":
            messagebox.showinfo("LICENSE.txt", lic_msg)
        elif lic_status == "failed":
            messagebox.showwarning("LICENSE.txt", lic_msg)
        # 'present' and 'would_write' are silent

        if errors:
            messagebox.showerror("Errors", "\n".join(
                f"{p}:\n  {s}" for p, s in results.items() if s.startswith("error")
            ))

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _set_status(self, msg):
        self._status_var.set(f"$ {msg}")


if __name__ == "__main__":
    App().mainloop()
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
