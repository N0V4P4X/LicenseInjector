//! `.gplv3_injector_config.json`: remembers the copyright holder between runs.
//!
//! Written next to the binary, as the Python writes it next to its script.
//! `LICENSE_INJECTOR_CONFIG_DIR` overrides the directory (used by the tests).
//! The file is read as a JSON object (key order kept), `holder` is set, and the
//! object is written as `json.dump(indent=2)` would write it, with non-ASCII
//! escaped as `\uXXXX` (Python's default `ensure_ascii`).

use std::env;
use std::fs;
use std::path::PathBuf;

use anyhow::Result;
use serde_json::{Map, Value};

const FILE_NAME: &str = ".gplv3_injector_config.json";

pub fn config_path() -> Result<PathBuf> {
    let dir = match env::var_os("LICENSE_INJECTOR_CONFIG_DIR") {
        Some(dir) => PathBuf::from(dir),
        None => env::current_exe()?
            .parent()
            .map_or_else(|| PathBuf::from("."), PathBuf::from),
    };
    Ok(dir.join(FILE_NAME))
}

/// The saved JSON object. A missing, unreadable, or non-object file gives an empty one.
pub fn load() -> Result<Map<String, Value>> {
    let path = config_path()?;
    let Ok(text) = fs::read_to_string(&path) else {
        return Ok(Map::new());
    };
    Ok(parse_object(&text))
}

fn parse_object(text: &str) -> Map<String, Value> {
    match serde_json::from_str::<Value>(text) {
        Ok(Value::Object(map)) => map,
        _ => Map::new(),
    }
}

pub fn saved_holder() -> Result<String> {
    Ok(load()?
        .get("holder")
        .and_then(Value::as_str)
        .unwrap_or_default()
        .to_owned())
}

/// Set `holder` in the saved object (keeping other keys in place) and write the file.
pub fn save_holder(holder: &str) -> Result<()> {
    let path = config_path()?;
    let text = merged_text(&fs::read_to_string(&path).unwrap_or_default(), holder)?;
    fs::write(&path, text).map_err(|e| anyhow::anyhow!("writing {}: {e}", path.display()))
}

/// The file text after setting `holder` in `existing` (which may be empty or invalid).
fn merged_text(existing: &str, holder: &str) -> Result<String> {
    let mut map = parse_object(existing);
    map.insert("holder".to_owned(), Value::String(holder.to_owned()));
    let pretty = serde_json::to_string_pretty(&map)?;
    Ok(escape_non_ascii(&pretty))
}

/// Escape every non-ASCII character (and DEL) as `\uXXXX`, using UTF-16 units for
/// astral characters. In serde_json's output non-ASCII only occurs inside strings,
/// so this changes nothing outside them.
fn escape_non_ascii(json: &str) -> String {
    let mut out = String::with_capacity(json.len());
    for c in json.chars() {
        if c.is_ascii() && c != '\u{7f}' {
            out.push(c);
        } else {
            let mut units = [0u16; 2];
            for unit in c.encode_utf16(&mut units) {
                out.push_str(&format!("\\u{unit:04x}"));
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn writes_python_layout() {
        assert_eq!(
            merged_text("", "Zoë \"Q\"").unwrap(),
            "{\n  \"holder\": \"Zo\\u00eb \\\"Q\\\"\"\n}"
        );
    }

    #[test]
    fn keeps_other_keys_in_their_order() {
        let existing = "{\"z\": \"1\", \"holder\": \"old\", \"a\": \"2\"}";
        assert_eq!(
            merged_text(existing, "New").unwrap(),
            "{\n  \"z\": \"1\",\n  \"holder\": \"New\",\n  \"a\": \"2\"\n}"
        );
    }

    #[test]
    fn astral_characters_use_surrogate_pairs() {
        assert_eq!(
            merged_text("", "\u{1d518}").unwrap(),
            "{\n  \"holder\": \"\\ud835\\udd18\"\n}"
        );
    }

    #[test]
    fn del_is_escaped() {
        assert_eq!(
            merged_text("", "\u{7f}").unwrap(),
            "{\n  \"holder\": \"\\u007f\"\n}"
        );
    }

    #[test]
    fn invalid_or_non_object_is_empty() {
        assert!(parse_object("not json").is_empty());
        assert!(parse_object("[1, 2]").is_empty());
        assert!(parse_object("{\"a\": \"b\"} trailing").is_empty());
        assert_eq!(
            merged_text("not json", "H").unwrap(),
            "{\n  \"holder\": \"H\"\n}"
        );
    }
}
