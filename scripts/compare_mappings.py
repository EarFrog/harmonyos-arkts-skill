#!/usr/bin/env python3
"""Compare .so and .hap Pss from two local exports of the same format."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

MAP = re.compile(
    r"^([0-9a-fA-F]+)-([0-9a-fA-F]+)\s+[r-][w-][x-][ps-]\s+"
    r"[0-9a-fA-F]+\s+[0-9a-fA-F]+:[0-9a-fA-F]+\s+\d+(?:\s+(.*))?$"
)
METRIC = re.compile(r"^[A-Za-z][A-Za-z0-9_]*:")
PSS = re.compile(r"^Pss:\s+(\d+)\s+kB$")
IMAGE = re.compile(r"\.(so(?:\.\d+)*|hap)(?: \(deleted\))?$")
TABLE = "Size Rss Pss Clean Dirty Clean Dirty Swap SwapPss Counts Category Name".split()


def read_pss(path):
    """Sum per mapping, preserving full paths rather than merging basenames."""
    totals = Counter()
    mode = None
    current = None
    previous_end = 0
    with path.open(encoding="utf-8-sig") as stream:
        for line_no, raw in enumerate(stream, 1):
            line = raw.strip()
            if not line:
                continue
            if line.split() == TABLE:
                if mode:
                    raise ValueError(f"{path}:{line_no}: multiple exports")
                mode = "hidumper"
                continue
            if mode == "hidumper":
                fields = line.split(None, 11)
                if len(fields) < 11 or not all(v.isdecimal() for v in fields[:10]):
                    raise ValueError(f"{path}:{line_no}: unexpected hidumper row")
                size, rss, pss = map(int, fields[:3])
                if not pss <= rss <= size:
                    raise ValueError(f"{path}:{line_no}: inconsistent Size, Rss or Pss")
                if fields[10] in (".so", ".hap"):
                    if len(fields) != 12:
                        raise ValueError(f"{path}:{line_no}: missing mapping name")
                    totals[fields[11]] += pss
                continue
            header = MAP.match(line)
            if header:
                if current is not None:
                    raise ValueError(f"{path}:{line_no}: previous mapping lacks Pss")
                start, end = int(header[1], 16), int(header[2], 16)
                if not previous_end <= start < end:
                    raise ValueError(f"{path}:{line_no}: overlapping, reversed or unsorted mapping")
                previous_end = end
                mode, current = "smaps", header[3] or ""
            elif line.startswith("Pss:"):
                pss = PSS.match(line)
                if current is None or not pss:
                    raise ValueError(f"{path}:{line_no}: invalid or duplicate Pss")
                if IMAGE.search(current):
                    totals[current] += int(pss[1])
                current = None
            elif mode != "smaps" or not METRIC.match(line):
                raise ValueError(f"{path}:{line_no}: unrecognized format")
    if current is not None or not totals:
        raise ValueError(f"{path}: incomplete export or no .so/.hap records")
    return mode, totals


def compare(before, after):
    source, a = read_pss(before)
    other, b = read_pss(after)
    if source != other:
        raise ValueError("use two exports of the same format")
    rows = []
    for name in sorted(a.keys() | b.keys(), key=lambda k: (a[k] - b[k], k)):
        rows.append(dict(path=name, before_kib=a.get(name), after_kib=b.get(name),
                         delta_kib=b[name] - a[name]))
    return dict(source=source, mapped_images_delta_kib=sum(b.values()) - sum(a.values()), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.baseline, args.candidate), indent=2, ensure_ascii=False))
    except (OSError, ValueError) as error:
        parser.error(str(error))
