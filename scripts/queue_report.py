"""Summarize a local task trace without touching a device or recording payloads."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

FIELDS = "scenario,task,status,submit_us,start_us,end_us,consume_us".split(",")


def stats(values):
    """Nearest rank, integer microseconds. Empty samples have no percentiles."""
    if not values:
        return None
    ordered = sorted(values)
    n = len(ordered)
    return {"n": n, **{f"p{p}_us": ordered[(p * n - 1) // 100] for p in (50, 95, 99)}}


def summarize(stream):
    rows = csv.DictReader(stream, strict=True)
    if rows.fieldnames != FIELDS:
        raise ValueError("expected header: " + ",".join(FIELDS))
    counts = defaultdict(Counter)
    samples = defaultdict(lambda: defaultdict(list))
    seen = set()
    for row in rows:
        error = f"row {rows.line_num}: "
        if None in row or None in row.values():
            raise ValueError(error + "wrong column count")
        scene, task, state, *raw = (row[key].strip() for key in FIELDS)
        if not scene or not task or (scene, task) in seen:
            raise ValueError(error + "missing or duplicate identity")
        seen.add((scene, task))
        if state not in {"done", "stale", "cancelled", "error"}:
            raise ValueError(error + "unknown status")
        # Rows must provide a contiguous prefix of timestamps.
        values = [int(v) for v in raw if v.isascii() and v.isdecimal()]
        if (len(values) != sum(bool(v) for v in raw) or not all(raw[:len(values)])
                or values != sorted(values)):
            raise ValueError(error + "use nondecreasing integer timestamps without gaps")
        if state == "done" and len(values) != 4:
            raise ValueError(error + "done requires all four times")
        if state == "stale" and len(values) < 3:
            raise ValueError(error + "stale requires completed work")
        if not values:
            raise ValueError(error + "missing submit time")
        counts[scene][state] += 1
        if state == "done":
            submit, start, end, consume = values
            for key, value in (("queue", start-submit), ("execute", end-start),
                               ("delivery", consume-end), ("total", consume-submit)):
                samples[scene][key].append(value)
        elif len(values) >= 3:
            samples[scene]["unused_execution"].append(values[2]-values[1])
    if not counts:
        raise ValueError("no tasks")
    return {scene: {"counts": counter, **{
        key: stats(samples[scene][key])
        for key in ("queue", "execute", "delivery", "total", "unused_execution")
    }} for scene, counter in sorted(counts.items())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path)
    args = parser.parse_args()
    try:
        with args.csv_file.open(encoding="utf-8-sig", newline="") as stream:
            print(json.dumps(summarize(stream), indent=2, ensure_ascii=False))
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
