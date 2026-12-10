#!/usr/bin/env python3
"""Per Tika MIME: docling status counts. Usage: coverage.py <docling-run.csv> <hints.tsv> [top-n]"""
import collections
import csv
import sys

COLS = ["SUCCESS", "PARTIAL_SUCCESS", "FAILURE", "UNSUPPORTED", "EXCEPTION", "TIMEOUT", "OOM",
        "UNSPECIFIED_CRASH"]


def main():
    mime = {}
    with open(sys.argv[2], encoding="utf-8") as f:
        for line in f:
            rel, ct = line.rstrip("\n").split("\t", 1)
            mime[rel] = ct.split(";")[0]
    top = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    agg = collections.defaultdict(collections.Counter)
    with open(sys.argv[1], encoding="utf-8") as f:
        for r in csv.reader(f):
            agg[mime.get(r[0], "?")][r[1]] += 1
    hdr = ["ok", "part", "fail", "unsup", "exc", "tmo", "oom", "crash"]
    print(f"{'tika mime':56s} {'n':>5s} " + " ".join(f"{h:>5s}" for h in hdr))
    rows = sorted(agg.items(), key=lambda kv: -sum(kv[1].values()))
    for ct, c in rows[:top]:
        print(f"{ct[:56]:56s} {sum(c.values()):5d} " + " ".join(f"{c[k]:5d}" for k in COLS))
    rest = collections.Counter()
    for _, c in rows[top:]:
        rest.update(c)
    print(f"{'(other ' + str(len(rows) - top) + ' types)':56s} {sum(rest.values()):5d} "
          + " ".join(f"{rest[k]:5d}" for k in COLS))


if __name__ == "__main__":
    main()
