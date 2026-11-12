//! The current year, from the system clock with std only.
//!
//! The Python uses local time (`datetime.now().year`). std has no time-zone
//! support, so this uses UTC. The two differ only for the first hours of a new
//! year in zones behind UTC. `LICENSE_INJECTOR_YEAR` overrides it (used by the tests).

use std::time::{SystemTime, UNIX_EPOCH};

use anyhow::{Context, Result};

pub fn current_year() -> Result<i64> {
    if let Some(value) = std::env::var_os("LICENSE_INJECTOR_YEAR") {
        let text = value.to_string_lossy();
        return text
            .trim()
            .parse()
            .with_context(|| format!("LICENSE_INJECTOR_YEAR is not a year: {text}"));
    }
    let secs = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
    Ok(year_from_unix(i64::try_from(secs)?))
}

/// Civil year (UTC) of a Unix timestamp. Howard Hinnant's days-to-civil algorithm.
pub fn year_from_unix(secs: i64) -> i64 {
    let z = secs.div_euclid(86_400) + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z - era * 146_097;
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let month = if mp < 10 { mp + 3 } else { mp - 9 };
    let year = yoe + era * 400;
    if month <= 2 { year + 1 } else { year }
}

#[cfg(test)]
mod tests {
    use super::year_from_unix;

    #[test]
    fn civil_year_boundaries() {
        assert_eq!(year_from_unix(0), 1970);
        assert_eq!(year_from_unix(1_767_225_599), 2025);
        assert_eq!(year_from_unix(1_767_225_600), 2026);
        assert_eq!(year_from_unix(951_782_400), 2000); // 2000-02-29
        assert_eq!(year_from_unix(1_700_000_000), 2023);
    }
}
