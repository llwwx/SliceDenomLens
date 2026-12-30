"""Reconcile micro, macro and weighted results against declared slice counts."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "SliceDenomLens"
TAGLINE = "Reconcile micro, macro and weighted results against declared slice counts."


def _membership(slices):
    """Distinguish sample identities from memberships without guessing correctness."""
    owners = {}
    for row in slices:
        ids = row.get("sample_ids")
        if (
            not isinstance(ids, list)
            or len(ids) != row["total"]
            or any(not isinstance(k, str) or not k.strip() for k in ids)
            or len(set(ids)) != len(ids)
        ):
            raise ValueError(f"{row['id']}: sample_ids must identify every member exactly once")
        for key in ids:
            owners.setdefault(key, []).append(row["id"])
    collisions = [
        {"sample": key, "slices": sorted(names)}
        for key, names in sorted(owners.items())
        if len(names) > 1
    ]
    return len(owners), collisions


def analyze(data, base_dir):
    rr = rows(data, "slices")
    expected = data["expected_slices"]
    decl = data.get("reported", {})
    tol = num(data.get("tolerance", 1e-6))
    if (
        not isinstance(expected, list)
        or any(not isinstance(k, str) for k in expected)
        or len(set(expected)) != len(expected)
        or not isinstance(decl, dict)
        or tol < 0
    ):
        raise ValueError("invalid contract")
    ids = set()
    correct = total = 0
    vals = []
    weights = []
    for r in rr:
        k = r["id"]
        n = integer(r["total"], 1, 10**12)
        v = integer(r["correct"], 0, n)
        w = num(r.get("weight", n))
        if not isinstance(k, str) or not k or k in ids or w <= 0:
            raise ValueError("invalid slice")
        ids.add(k)
        correct += v
        total += n
        vals.append(v / n)
        weights.append(w)
    if not vals:
        raise ValueError("need at least one slice")
    scale = max(weights)
    ws = [w / scale for w in weights]
    metrics = {
        "micro": correct / total,
        "macro": math.fsum(vals) / len(vals),
        "weighted": math.fsum(v * w for v, w in zip(vals, ws, strict=True)) / math.fsum(ws),
    }
    mismatches = []
    for k, v in decl.items():
        if k not in metrics:
            raise ValueError("unknown metric")
        p = num(v)
        if not 0 <= p <= 1:
            raise ValueError("accuracy must lie in [0,1]")
        if abs(metrics[k] - p) > tol:
            mismatches.append({"metric": k, "claimed": p, "computed": metrics[k]})
    missing = sorted(set(expected) - ids)
    extra = sorted(ids - set(expected))
    result = report(
        not mismatches and not missing and not extra,
        {"slices": len(rr), "samples": total, **metrics},
        {"missing": missing, "extra": extra, "mismatches": mismatches},
    )
    if any("sample_ids" in row for row in rr):
        unique, overlap = _membership(rr)
        result["summary"].update(unique_samples=unique, repeated_memberships=total - unique)
        result["details"]["overlap"] = overlap
        result["ok"] = result["ok"] and not overlap
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
