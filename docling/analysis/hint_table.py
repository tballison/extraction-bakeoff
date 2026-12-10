#!/usr/bin/env python3
"""Per Tika MIME: docling status without vs with extension hint.
Usage: hint_table.py <nohint-run.csv> <hint-run.csv> <hints.tsv>"""
import collections
import csv
import sys

OK = {"SUCCESS", "PARTIAL_SUCCESS"}


def statuses(p):
    with open(p, encoding="utf-8") as f:
        return {r[0]: r[1] for r in csv.reader(f)}


def main():
    a, b = statuses(sys.argv[1]), statuses(sys.argv[2])
    mime = {}
    with open(sys.argv[3], encoding="utf-8") as f:
        for line in f:
            rel, ct = line.rstrip("\n").split("\t", 1)
            mime[rel] = ct.split(";")[0]
    agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0])  # n, ok-nohint, ok-hint, fixed, broke
    for rel, sb in b.items():
        sa = a.get(rel)
        if sa is None:
            continue
        r = agg[mime.get(rel, "?")]
        oa, ob = sa in OK, sb in OK
        r[0] += 1
        r[1] += oa
        r[2] += ob
        r[3] += ob and not oa
        r[4] += oa and not ob
    print(f"{'tika mime':62s} {'n':>4s} {'ok-no':>5s} {'ok-hint':>7s} {'fixed':>5s} {'broke':>5s}")
    for ct, r in sorted(agg.items(), key=lambda kv: -kv[1][0]):
        print(f"{ct[:62]:62s} {r[0]:4d} {r[1]:5d} {r[2]:7d} {r[3]:5d} {r[4]:5d}")
    t = [sum(r[i] for r in agg.values()) for i in range(5)]
    print(f"{'TOTAL':62s} {t[0]:4d} {t[1]:5d} {t[2]:7d} {t[3]:5d} {t[4]:5d}")


if __name__ == "__main__":
    main()
