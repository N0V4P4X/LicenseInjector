//! Text helpers that reproduce Python's string behaviour where the output depends on it.

/// Characters that Python's `str.splitlines` treats as line boundaries.
fn is_line_sep(c: char) -> bool {
    matches!(
        c,
        '\n' | '\r'
            | '\x0b'
            | '\x0c'
            | '\x1c'
            | '\x1d'
            | '\x1e'
            | '\u{85}'
            | '\u{2028}'
            | '\u{2029}'
    )
}

/// Python `str.splitlines()` without keepends.
pub fn py_splitlines(s: &str) -> Vec<&str> {
    let mut lines = Vec::new();
    let mut start = 0;
    let mut chars = s.char_indices().peekable();
    while let Some((i, c)) = chars.next() {
        if is_line_sep(c) {
            lines.push(&s[start..i]);
            let mut end = i + c.len_utf8();
            if c == '\r'
                && let Some(&(j, '\n')) = chars.peek()
            {
                chars.next();
                end = j + 1;
            }
            start = end;
        }
    }
    if start < s.len() {
        lines.push(&s[start..]);
    }
    lines
}

/// Byte index just past the first line (keepends), as Python's `splitlines(keepends=True)[0]`.
/// Returns the length of the whole string when there is no line boundary.
pub fn first_line_end(s: &str) -> usize {
    let mut chars = s.char_indices().peekable();
    while let Some((i, c)) = chars.next() {
        if is_line_sep(c) {
            let mut end = i + c.len_utf8();
            if c == '\r'
                && let Some(&(j, '\n')) = chars.peek()
            {
                end = j + 1;
            }
            return end;
        }
    }
    s.len()
}

/// What Python's text-mode `open(..., "r")` does on read: `\r\n` and lone `\r` become `\n`.
pub fn universal_newlines(s: &str) -> String {
    s.replace("\r\n", "\n").replace('\r', "\n")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn splitlines_matches_python() {
        assert_eq!(py_splitlines("a\nb\r\nc\rd"), ["a", "b", "c", "d"]);
        assert_eq!(py_splitlines("a\n"), ["a"]);
        assert_eq!(py_splitlines("a\n\nb"), ["a", "", "b"]);
        assert_eq!(py_splitlines(""), Vec::<&str>::new());
        assert_eq!(py_splitlines("x\u{2028}y\x0cz"), ["x", "y", "z"]);
    }

    #[test]
    fn first_line_end_keeps_terminator() {
        assert_eq!(first_line_end("#!/bin/sh\nx"), 10);
        assert_eq!(first_line_end("#!/bin/sh\r\nx"), 11);
        assert_eq!(first_line_end("no newline"), 10);
        assert_eq!(first_line_end(""), 0);
    }

    #[test]
    fn universal_newlines_converts_crlf_and_cr() {
        assert_eq!(universal_newlines("a\r\nb\rc\n"), "a\nb\nc\n");
        assert_eq!(universal_newlines("a\r\r\nb"), "a\n\nb");
    }
}
