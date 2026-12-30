**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/SliceDenomLens/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="SliceDenomLens · Four memberships. Three samples." width="100%">

**Audit slice metrics against their denominators and identify shared sample IDs before treating a micro average as a unique-sample score.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

The day and rain slices each contain two observations. They share sample `b`, so four memberships represent three distinct samples. A reported micro score of 0.75 matches the counts but still needs review.

From the checkout with Python 3.11 or later

```bash
python slicedenomlens.py examples/overlap.json --json
```

[Input](examples/overlap.json) → [Full report](examples/overlap.report.json) · `REVIEW` · exit `1`.

<img src="assets/concept.svg" alt="The day and rain slices both include b. The micro score is 0.75 over four memberships, even though only three sample IDs appear." width="100%">

> Report what the denominator counts. A score over distinct IDs requires per-sample outcomes or an explicit overlap policy.

<details>
<summary>Inspect the JSON example</summary>

Reported `summary`

```json
{
  "slices": 2,
  "samples": 4,
  "micro": 0.75,
  "macro": 0.75,
  "weighted": 0.75,
  "unique_samples": 3,
  "repeated_memberships": 1
}
```

</details>

## How to audit the denominator

Provide `sample_ids` on every slice to audit disjointness. Each array must have exactly `total` unique, nonblank strings. IDs are compared literally. If one slice supplies IDs, every slice must supply them. Within-slice duplicates invalidate input. Cross-slice overlaps trigger review and appear in `details.overlap` with the affected slice names.

`samples` counts memberships. `repeated_memberships` equals that count minus `unique_samples`. The three averages still describe the original rows. Counts alone cannot determine whether the repeated sample was correct, so no deduplicated score is inferred. Omit IDs everywhere for a count-only check.

## Why SliceDenomLens?

- A macro score is labeled micro.
- A slice disappears.
- Sample counts overwhelm a small group.

## How it works

An overall score can hide omitted evaluation slices or accidentally average denominators twice. Recompute three metrics from explicit per-slice successes and totals and compare reported values.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python slicedenomlens.py examples/clean.json
python -m pip install .
slicedenomlens examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
slicedenomlens examples/flagged.json
```

<img src="assets/demo.svg" alt="SliceDenomLens terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from slicedenomlens import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["reported"]["micro"] = 0.7
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "slices": 2,
  "samples": 12,
  "micro": 0.8333333333333334,
  "macro": 0.7,
  "weighted": 0.8333333333333334
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
slicedenomlens examples/clean.json --json > report.json
```

## Input and output

slices: unique id, integer correct, total>0. expected_slices: all intended IDs. reported: optional micro, macro, weighted accuracy using [0,1]. tolerance default 1e-6. Optional `weight` values must be positive. Each omitted weight defaults to the corresponding slice total.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `expected_slices` | array (2) | array (3) |
| `slices` | array (2) | array (2) |
| `reported` | object (2) | object (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `slices` | `2` | `2` |
| `samples` | `12` | `12` |
| `micro` | `0.8333333333333334` | `0.8333333333333334` |
| `macro` | `0.7` | `0.7` |
| `weighted` | `0.8333333333333334` | `0.8333333333333334` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
slicedenomlens [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Slices must be disjoint for micro accuracy to represent pooled samples. A supplied weighting policy is not automatically fair.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
