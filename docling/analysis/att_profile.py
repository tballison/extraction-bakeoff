#!/usr/bin/env python3
"""Embedded content across the sample, all depths, by Tika resource type (untagged = ATTACHMENT),
overall and per container type. Usage: att_profile.py <tika-extracts> <file-list> [top-n]"""
import collections
import gzip
import json
import sys
from pathlib import Path

CATS = ["ATTACHMENT", "INLINE", "MACRO", "THUMBNAIL", "VERSION", "OTHER"]


def base(ct):
    return (ct or "?").split(";")[0].strip()


def cat(r):
    rt = r.get("tk:embedded-resource-type") or "ATTACHMENT"
    return rt if rt in CATS else "OTHER"


def main():
    root = Path(sys.argv[1])
    top = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    tot = {c: [0, 0, 0, 0] for c in CATS}  # containers having it, records, records w/ text, chars
    by = collections.defaultdict(lambda: {"files": 0, **{c: [0, 0, 0] for c in CATS}})  # containers, records, chars
    types = {c: collections.Counter() for c in CATS}
    for line in open(sys.argv[2], encoding="utf-8"):
        rel = line.rstrip("\n")
        try:
            with gzip.open(root / (rel + ".json.gz"), "rt", encoding="utf-8") as f:
                recs = json.load(f)
        except (FileNotFoundError, ValueError):
            continue
        b = by[base(recs[0].get("Content-Type"))]
        b["files"] += 1
        seen = set()
        for r in recs[1:]:
            c = cat(r)
            n = len(r.get("tk:content", "").strip())
            tot[c][1] += 1
            tot[c][2] += n > 0
            tot[c][3] += n
            b[c][1] += 1
            b[c][2] += n
            types[c][base(r.get("Content-Type"))] += 1
            seen.add(c)
        for c in seen:
            tot[c][0] += 1
            b[c][0] += 1
    print(f"{'category':12s} {'containers':>10s} {'records':>8s} {'w/text':>7s} {'M chars':>8s}  top types")
    for c in CATS:
        t = tot[c]
        print(f"{c:12s} {t[0]:10d} {t[1]:8d} {t[2]:7d} {t[3] / 1e6:8.1f}  {types[c].most_common(5)}")
    print(f"\ncontainer\tfiles\t" + "\t".join(f"{c}:files\t{c}:recs\t{c}:Mch" for c in CATS[:3]))
    rows = sorted(by.items(), key=lambda kv: -sum(kv[1][c][2] for c in CATS))[:top]
    for k, v in rows:
        print(f"{k}\t{v['files']}\t" + "\t".join(
            f"{v[c][0]}\t{v[c][1]}\t{v[c][2] / 1e6:.2f}" for c in CATS[:3]))


if __name__ == "__main__":
    main()
