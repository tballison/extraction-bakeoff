#!/usr/bin/env python3
"""Per-MIME (Tika-detected) time: docling wall/cpu vs Tika parse time.
Usage: time_by_mime.py <docling-extracts> <tika-extracts> [top-n]"""
import collections
import csv
import gzip
import json
import sys
from pathlib import Path


def load(p):
    try:
        with gzip.open(p, "rt", encoding="utf-8") as f:
            return json.load(f)[0]
    except FileNotFoundError:
        return None


def main():
    d, t = Path(sys.argv[1]), Path(sys.argv[2])
    top = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    agg = collections.defaultdict(lambda: [0, 0, 0, 0])  # n, docling wall ms, docling cpu ms, tika ms
    with open(d / ".run-info" / "docling-run.csv", encoding="utf-8") as f:
        for rel, _status, ms, *_ in csv.reader(f):
            tm = load(t / (rel + ".json.gz"))
            if tm is None:
                continue
            ct = (tm.get("Content-Type") or "?").split(";")[0]
            dm = load(d / (rel + ".json.gz")) or {}
            a = agg[ct]
            a[0] += 1
            a[1] += int(ms)
            a[2] += int(dm.get("docling:cpu-millis", 0))
            a[3] += int(tm.get("tk:parse-time-millis", 0))
    tot = sum(a[1] for a in agg.values()) or 1
    print(f"{'mime':58s} {'n':>4s} {'docl wall s':>11s} {'%':>5s} {'docl cpu s':>10s} {'tika s':>7s}")
    for ct, a in sorted(agg.items(), key=lambda kv: -kv[1][1])[:top]:
        print(f"{ct[:58]:58s} {a[0]:4d} {a[1] / 1000:11.0f} {100 * a[1] / tot:5.1f} "
              f"{a[2] / 1000:10.0f} {a[3] / 1000:7.0f}")
    n = sum(a[0] for a in agg.values())
    print(f"{'TOTAL':58s} {n:4d} {tot / 1000:11.0f} {100.0:5.1f} "
          f"{sum(a[2] for a in agg.values()) / 1000:10.0f} {sum(a[3] for a in agg.values()) / 1000:7.0f}")


if __name__ == "__main__":
    main()
