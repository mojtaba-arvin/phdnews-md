#!/usr/bin/env python3
"""Measure warm single-record incremental preview rendering on the canonical dataset."""
from __future__ import annotations

import hashlib
import json
import math
import statistics
import tempfile
import time
from pathlib import Path

try:
    from scripts import phdnews_content, phdnews_preview as preview
except ModuleNotFoundError:
    import phdnews_content
    import phdnews_preview as preview


def main():
    runs = 20
    records, errors = phdnews_content.load_dataset()
    if errors:
        raise SystemExit("canonical dataset cannot be benchmarked: " + "; ".join(errors[:10]))
    candidates = [
        (identity, entry)
        for identity, entry in sorted(records.items())
        if entry[0].get("type") == "article"
    ]
    if not candidates:
        raise SystemExit("no article record is available for the incremental benchmark")
    identity, entry = next(
        ((key, value) for key, value in candidates if value[0].get("author_ids") or value[0].get("tag_ids") or value[0].get("category_ids")),
        candidates[0],
    )
    relative_path = entry[1].relative_to(preview.ROOT).as_posix()
    schema = json.loads((preview.ROOT / "schemas/phdnews/block-v1.schema.json").read_text(encoding="utf-8"))
    durations = []
    rendered_counts = []
    reused_counts = []
    with tempfile.TemporaryDirectory(prefix="mdp-incremental-benchmark-") as directory:
        out = Path(directory) / "preview"
        baseline_sha = hashlib.sha1(b"mdp-benchmark-baseline").hexdigest()
        baseline_started = time.perf_counter()
        baseline_records, baseline_errors = phdnews_content.load_dataset()
        if baseline_errors:
            raise SystemExit("canonical dataset cannot be benchmarked: " + "; ".join(baseline_errors[:10]))
        baseline = preview.build_site(
            baseline_records, preview.ROOT, out, baseline_sha, schema,
            preview.validate_loaded_records(baseline_records), changed_paths=None,
        )
        baseline_seconds = round(time.perf_counter() - baseline_started, 4)

        for index in range(1, runs + 1):
            started = time.perf_counter()
            updated, errors = phdnews_content.load_dataset()
            if errors:
                raise SystemExit("canonical dataset cannot be benchmarked: " + "; ".join(errors[:10]))
            record, path, body = updated[identity]
            record["title"] = f"MDP incremental benchmark {index} ({identity})"
            updated[identity] = (record, path, body)
            validation = preview.validate_loaded_records(updated)
            source_sha = hashlib.sha1(f"mdp-benchmark-{index}".encode("utf-8")).hexdigest()
            result = preview.build_site(
                updated, preview.ROOT, out, source_sha, schema, validation,
                changed_paths=[relative_path],
            )
            elapsed = round(time.perf_counter() - started, 4)
            if result["build_mode"] != "incremental" or not result["cache_hit"]:
                raise SystemExit(f"run {index} did not use a valid incremental cache: {result}")
            if result["pages_rendered"] >= result["rendered_html_count"]:
                raise SystemExit(f"run {index} rendered the full site instead of a dependency subset")
            durations.append(elapsed)
            rendered_counts.append(result["pages_rendered"])
            reused_counts.append(result["pages_reused"])

    ordered = sorted(durations)
    p95 = ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]
    report = {
        "runs": runs,
        "record_id": identity,
        "changed_path": relative_path,
        "baseline_full_seconds": baseline_seconds,
        "warm_incremental_p50_seconds": round(statistics.median(durations), 4),
        "warm_incremental_p95_seconds": p95,
        "warm_incremental_max_seconds": max(durations),
        "pages_rendered_median": statistics.median(rendered_counts),
        "pages_reused_median": statistics.median(reused_counts),
        "html_page_count": baseline["rendered_html_count"],
        "acceptance_p95_seconds": 10,
    }
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    if p95 > 10:
        raise SystemExit(f"warm incremental p95 {p95}s exceeds 10s acceptance")


if __name__ == "__main__":
    main()
