#!/usr/bin/env python3
"""Summarize comparable warm incremental GitHub Pages deployment samples."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def _timestamp(value: dict) -> str:
    raw = value.get("created_at")
    return raw if isinstance(raw, str) else ""


def is_comparable_warm_sample(value: dict, renderer_version: str) -> bool:
    elapsed = value.get("runner_to_live_seconds")
    return (
        value.get("status") == "success"
        and value.get("deployment_verified") is True
        and value.get("cache_hit") is True
        and value.get("build_mode") == "incremental"
        and isinstance(value.get("changed_path_count"), int)
        and not isinstance(value.get("changed_path_count"), bool)
        and value["changed_path_count"] > 0
        and value.get("renderer_version") == renderer_version
        and isinstance(elapsed, (int, float))
        and not isinstance(elapsed, bool)
        and math.isfinite(elapsed)
        and elapsed > 0
    )


def summarize(
    values: list[dict],
    renderer_version: str,
    minimum_samples: int = 20,
    objective_seconds: float = 60.0,
) -> dict:
    samples = sorted(
        (
            value for value in values
            if isinstance(value, dict) and is_comparable_warm_sample(value, renderer_version)
        ),
        key=_timestamp,
    )[-minimum_samples:]
    elapsed = sorted(float(value["runner_to_live_seconds"]) for value in samples)
    count = len(elapsed)
    if count < minimum_samples:
        return {
            "status": "pending",
            "renderer_version": renderer_version,
            "sample_count": count,
            "required_samples": minimum_samples,
            "p95_runner_to_live_seconds": None,
            "objective_seconds": objective_seconds,
            "objective_met": None,
            "method": "nearest-rank",
        }
    p95_index = max(0, math.ceil(0.95 * count) - 1)
    p95 = round(elapsed[p95_index], 3)
    return {
        "status": "measured",
        "renderer_version": renderer_version,
        "sample_count": count,
        "required_samples": minimum_samples,
        "p95_runner_to_live_seconds": p95,
        "objective_seconds": objective_seconds,
        "objective_met": p95 <= objective_seconds,
        "method": "nearest-rank",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--metrics-dir", required=True, type=Path)
    parser.add_argument("--renderer-version", required=True)
    parser.add_argument("--minimum-samples", type=int, default=20)
    parser.add_argument("--objective-seconds", type=float, default=60.0)
    args = parser.parse_args()
    values = []
    for path in sorted(args.metrics_dir.glob("*.json")):
        try:
            values.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    result = summarize(values, args.renderer_version, args.minimum_samples, args.objective_seconds)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
