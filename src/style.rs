//! File-type registry, comment forms, and the header/notice transform.
//!
//! Port of the Python `add_gplv3_headers.py`. First runs on a fresh file produce
//! the same bytes as the Python (see tests/fixtures). One deliberate change: the
//! strip step removes the whole comment wrapper around a marker, so a second run
//! on block-comment and HTML files changes nothing (the Python leaves `/*` and
//! ` */` behind on each run). See README and the port report.

use crate::text::{first_line_end, py_splitlines};

pub const HDR_START: &str = "<<LICENSEINJECTOR:HEADER:START>>";
pub const HDR_END: &str = "<<LICENSEINJECTOR:HEADER:END>>";
pub const NTC_START: &str = "<<LICENSEINJECTOR:NOTICE:START>>";
pub const NTC_END: &str = "<<LICENSEINJECTOR:NOTICE:END>>";

const ALREADY_LICENSED: [&str; 2] = ["GNU General Public License", "SPDX-License-Identifier"];

const FULL_BOILERPLATE: &str = include_str!("templates/full_boilerplate.txt");
const NOTICE_PY: &str = include_str!("templates/notice_py.txt");
const NOTICE_JS: &str = include_str!("templates/notice_js.txt");
const NOTICE_SH: &str = include_str!("templates/notice_sh.txt");

/// How a file type's comments are written.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Comment {
    /// `# ...` per line.
    Hash,
    /// `/* ... */` block, lines prefixed with ` * `.
    Block,
    /// `<!-- ... -->` block, lines indented four spaces.
    Html,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum NoticeKind {
    Py,
    Js,
    Sh,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FileConfig {
    pub comment: Comment,
    /// Keep a leading `#!` line above the header.
    pub shebang: bool,
    /// Keep a leading `<!DOCTYPE>` line above the header.
    pub doctype: bool,
    /// Interactive notice template for CLI-capable types.
    pub notice: Option<NoticeKind>,
}

/// The file-type registry, keyed by lower-case extension with the dot.
pub fn file_config(ext: &str) -> Option<FileConfig> {
    use Comment::{Block, Hash, Html};
    let cfg = |comment, shebang, doctype, notice| FileConfig {
        comment,
        shebang,
        doctype,
        notice,
    };
    Some(match ext {
        ".html" => cfg(Html, false, true, None),
        ".css" => cfg(Block, false, false, None),
        ".js" | ".ts" | ".tsx" => cfg(Block, true, false, Some(NoticeKind::Js)),
        ".py" => cfg(Hash, true, false, Some(NoticeKind::Py)),
        ".sh" | ".bash" => cfg(Hash, true, false, Some(NoticeKind::Sh)),
        ".c" | ".cpp" | ".h" => cfg(Block, false, false, None),
        _ => return None,
    })
}

fn wrap_block(lines: &[&str], open: &str, prefix: &str, close: &str) -> String {
    let mut out = vec![open.to_owned()];
    out.extend(
        lines
            .iter()
            .map(|l| format!("{prefix}{l}").trim_end().to_owned()),
    );
    out.push(close.to_owned());
    out.join("\n") + "\n"
}

impl Comment {
    /// The commented form of `text`, ending in a newline (Python `make_*_comment`).
    fn wrap(self, text: &str) -> String {
        let lines = py_splitlines(text);
        match self {
            Comment::Hash => {
                let body: Vec<String> = lines
                    .iter()
                    .map(|l| format!("# {l}").trim_end().to_owned())
                    .collect();
                body.join("\n") + "\n"
            }
            Comment::Block => wrap_block(&lines, "/*", " * ", " */"),
            Comment::Html => wrap_block(&lines, "<!--", "    ", "-->"),
        }
    }

    /// A marker line in this comment style, without the trailing newline.
    fn marker(self, marker: &str) -> String {
        self.wrap(marker).trim_end_matches('\n').to_owned()
    }
}

/// Python `str.format` for the two placeholders, in one pass so that a holder
/// name containing "{year}" is inserted literally.
fn fill(template: &str, year: i64, holder: &str) -> String {
    let year = year.to_string();
    let mut out = String::with_capacity(template.len() + holder.len());
    let mut rest = template;
    while let Some(pos) = rest.find('{') {
        out.push_str(&rest[..pos]);
        let tail = &rest[pos..];
        if let Some(r) = tail.strip_prefix("{year}") {
            out.push_str(&year);
            rest = r;
        } else if let Some(r) = tail.strip_prefix("{holder}") {
            out.push_str(holder);
            rest = r;
        } else {
            out.push('{');
            rest = &tail[1..];
        }
    }
    out.push_str(rest);
    out
}

/// Settings for one run, shared by every file.
pub struct Options<'a> {
    pub year: i64,
    pub holder: &'a str,
    pub program: &'a str,
    pub spdx_mode: bool,
    pub add_interactive: bool,
}

pub fn build_header(cfg: FileConfig, year: i64, holder: &str, spdx_mode: bool) -> String {
    let text = if spdx_mode {
        format!("SPDX-License-Identifier: GPL-3.0-or-later\nCopyright (C) {year} {holder}")
    } else {
        fill(FULL_BOILERPLATE, year, holder)
    };
    cfg.comment.marker(HDR_START)
        + "\n"
        + &cfg.comment.wrap(&text)
        + &cfg.comment.marker(HDR_END)
        + "\n"
}

pub fn build_notice(cfg: FileConfig, program: &str, year: i64, holder: &str) -> Option<String> {
    let template = match cfg.notice? {
        NoticeKind::Py => NOTICE_PY,
        NoticeKind::Js => NOTICE_JS,
        NoticeKind::Sh => NOTICE_SH,
    };
    // Sequential replaces, as the Python does.
    let body = template
        .replace("{program}", program)
        .replace("{year}", &year.to_string())
        .replace("{holder}", holder);
    Some(cfg.comment.marker(NTC_START) + "\n" + &body + &cfg.comment.marker(NTC_END) + "\n")
}

pub fn has_license(content: &str) -> bool {
    content.contains(HDR_START) || ALREADY_LICENSED.iter().any(|m| content.contains(m))
}

/// Remove the first `start_block` through the end of the line holding `end_block`,
/// plus one blank line after it. Blocks are whole comment wrappers, so no
/// wrapper line is left behind.
fn strip_between(text: &str, start_block: &str, end_block: &str) -> String {
    let Some(si) = text.find(start_block) else {
        return text.to_owned();
    };
    let line_start = text[..si].rfind('\n').map_or(0, |i| i + 1);
    let Some(rel) = text[si..].find(end_block) else {
        return text.to_owned();
    };
    let ei = si + rel + end_block.len();
    let mut line_end = text[ei..].find('\n').map_or(text.len(), |i| ei + i + 1);
    if text[line_end..].starts_with('\n') {
        line_end += 1;
    }
    format!("{}{}", &text[..line_start], &text[line_end..])
}

fn strip_existing(content: &str, comment: Comment) -> String {
    let without_notice = strip_between(
        content,
        &comment.marker(NTC_START),
        &comment.marker(NTC_END),
    );
    strip_between(
        &without_notice,
        &comment.marker(HDR_START),
        &comment.marker(HDR_END),
    )
}

/// Produce the new file content, and whether an interactive notice was added.
pub fn transform(content: &str, cfg: FileConfig, opts: &Options) -> (String, bool) {
    let content = if has_license(content) {
        strip_existing(content, cfg.comment)
    } else {
        content.to_owned()
    };

    let first_end = first_line_end(&content);
    let first = &content[..first_end];
    let keep_first = (cfg.shebang && first.starts_with("#!"))
        || (cfg.doctype && first.trim().to_lowercase().starts_with("<!doctype"));
    let insert_at = if keep_first { first_end } else { 0 };

    let header = build_header(cfg, opts.year, opts.holder, opts.spdx_mode);
    let mut out = format!(
        "{}{}\n{}",
        &content[..insert_at],
        header,
        &content[insert_at..]
    );

    let mut notice_added = false;
    if opts.add_interactive
        && let Some(notice) = build_notice(cfg, opts.program, opts.year, opts.holder)
    {
        out = format!("{}\n{}", out.trim_end_matches('\n'), notice);
        notice_added = true;
    }
    (out, notice_added)
}

#[cfg(test)]
mod tests {
    use super::*;

    const OPTS: Options = Options {
        year: 2026,
        holder: "Test Holder",
        program: "Test Program",
        spdx_mode: true,
        add_interactive: true,
    };

    #[test]
    fn comment_forms_match_python() {
        assert_eq!(Comment::Hash.wrap("a\n\nb"), "# a\n#\n# b\n");
        assert_eq!(Comment::Block.wrap("a"), "/*\n * a\n */\n");
        assert_eq!(Comment::Html.wrap("a"), "<!--\n    a\n-->\n");
        assert_eq!(Comment::Block.marker("M"), "/*\n * M\n */");
        assert_eq!(Comment::Hash.marker("M"), "# M");
    }

    #[test]
    fn fill_substitutes_once() {
        assert_eq!(fill("{year} {holder}", 2026, "{year}"), "2026 {year}");
        assert_eq!(fill("a{b}c", 1, "h"), "a{b}c");
    }

    #[test]
    fn hash_header_is_after_shebang() {
        let cfg = file_config(".py").unwrap();
        let (out, notice) = transform("#!/usr/bin/env python3\nprint(1)\n", cfg, &OPTS);
        assert!(notice);
        assert!(out.starts_with(
            "#!/usr/bin/env python3\n# <<LICENSEINJECTOR:HEADER:START>>\n\
             # SPDX-License-Identifier: GPL-3.0-or-later\n# Copyright (C) 2026 Test Holder\n\
             # <<LICENSEINJECTOR:HEADER:END>>\n\nprint(1)\n# <<LICENSEINJECTOR:NOTICE:START>>\n"
        ));
    }

    #[test]
    fn second_run_changes_nothing_for_every_type() {
        for ext in [
            ".py", ".sh", ".bash", ".js", ".ts", ".tsx", ".css", ".c", ".cpp", ".h", ".html",
        ] {
            let cfg = file_config(ext).unwrap();
            let (first, _) = transform("body\n", cfg, &OPTS);
            let (second, _) = transform(&first, cfg, &OPTS);
            assert_eq!(first, second, "not idempotent for {ext}");
        }
    }

    #[test]
    fn full_mode_second_run_changes_nothing() {
        let full = Options {
            spdx_mode: false,
            ..OPTS
        };
        let cfg = file_config(".js").unwrap();
        let (first, _) = transform("#!/usr/bin/env node\nx();\n", cfg, &full);
        let (second, _) = transform(&first, cfg, &full);
        assert_eq!(first, second);
    }

    #[test]
    fn no_notice_for_types_without_cli_template() {
        let cfg = file_config(".css").unwrap();
        let (_, notice) = transform("a{}\n", cfg, &OPTS);
        assert!(!notice);
    }
}
