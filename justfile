# LicenseInjector gate. Run from the repo root: `just check`.
#
# Nothing here reformats code, installs anything, or touches files outside target/.
# The parity tests run the binary only on scratch copies of tests/fixtures/input.

set shell := ["bash", "-euo", "pipefail", "-c"]

default: check

# The gate: formatting, lints (warnings are errors), and tests.
check: fmt clippy test

# Formatting drift fails the gate. Does not reformat (run `cargo fmt` yourself).
fmt:
    cargo fmt --check

# Every target, including tests, with warnings as errors.
clippy:
    cargo clippy --all-targets -- -D warnings

# Unit tests and the parity tests against the recorded Python output.
test:
    cargo test
