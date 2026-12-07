# asof-leak-check

Catch look-ahead leakage: feature values your backtest used before the data was published.

[![Checks](https://github.com/bde-labs/asof-leak-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/asof-leak-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

This offline data hygiene tool flags feature values used before publication and related data problems. It provides no trading signal, performance claim, or investment advice. Samples are synthetic only. A clean result does not prove a backtest is free of leakage.

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.9+, zero dependencies):

```sh
# Run without installing
uvx --from git+https://github.com/bde-labs/asof-leak-check asof-leak-check VINTAGES.csv FEATURES.csv

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/asof-leak-check
asof-leak-check VINTAGES.csv FEATURES.csv

# Or clone the repository and run the module on the bundled synthetic samples
git clone https://github.com/bde-labs/asof-leak-check.git && cd asof-leak-check
python3 -B -m asof_leak_check samples/lookahead/vintages.csv samples/lookahead/features.csv
bash check
```

Output of `python3 -B -m asof_leak_check samples/lookahead/vintages.csv samples/lookahead/features.csv` (exit code 1):

```text
samples/lookahead/features.csv:1: ambiguous-period: matching value appears in multiple periods; specify period_end
samples/lookahead/features.csv:2: lookahead: value first available at 2026-08-05T20:00:00Z, after decision_time
findings: 2 (3 vintage rows, 2 feature rows)
```

## Usage

From this project directory, run:

```sh
python3 -B -m asof_leak_check samples/clean/vintages.csv samples/clean/features.csv
```

A date-only availability (for example SEC `filed`) needs an end-of-day rule chosen by the user and converted to a full timestamp first. A date-only `period_end` means 00:00:00 UTC of that day. Whether a same-instant match is leakage depends on the pipeline; use `--allow-same-instant` to allow it.

Feature CSV files may add `period_end` as the fifth column. Supply it to identify the observation used. Legacy four-column files are accepted, but the check reports `ambiguous-period` when the same entity, field and value occur in multiple periods. Such a row cannot be safely matched without its period.

Exit codes: 0 means no findings, 1 means findings, and 2 means an input or command error.

## Contributing

Bug reports and rule ideas are welcome in [issues](https://github.com/bde-labs/asof-leak-check/issues). Questions and usage notes go in [discussions](https://github.com/bde-labs/asof-leak-check/discussions). Run `bash check` before you open a pull request; it runs the unit tests and the bundled samples.
