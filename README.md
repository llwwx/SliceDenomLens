# SliceDenomLens

**Reconcile micro, macro and weighted results against declared slice counts.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

An overall score can hide omitted evaluation slices or accidentally average denominators twice. Recompute three metrics from explicit per-slice successes and totals and compare reported values.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
slicedenomlens examples/clean.json
slicedenomlens examples/flagged.json --json
```

Or run without installing: `python slicedenomlens.py examples/clean.json`.

## Input contract

slices: unique id, integer correct, total>0. expected_slices: all intended IDs. reported: optional micro, macro, weighted accuracy using [0,1]. tolerance default 1e-6. weighted uses explicit positive weights. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from slicedenomlens import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
slices: 2
samples: 12
micro: 0.8333333333333334
macro: 0.7
weighted: 0.8333333333333334
exit: 0
```
### Flagged fixture

```text
slices: 2
samples: 12
micro: 0.8333333333333334
macro: 0.7
weighted: 0.8333333333333334
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Slices must be disjoint for micro accuracy to represent pooled samples. A supplied weighting policy is not automatically fair.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
