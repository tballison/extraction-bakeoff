#!/usr/bin/env python3
"""Profile Tika embedded records: by container type and by embedded type, count/with-text/chars.
Usage: emb_profile.py <tika-extracts> <file-list>"""
import collections
import gzip
import json
import sys
from pathlib import Path


def base(ct):
    return (ct or "?").split(";")[0]


def main():
    root = Path(sys.argv[1])
    by_cont = collections.defaultdict(lambda: [0, 0, 0, 0, 0])  # containers, w/ emb, w/ emb text, emb chars, cont chars
    by_emb = collections.defaultdict(lambda: [0, 0, 0])  # n, with text, chars
    for line in open(sys.argv[2], encoding="utf-8"):
        rel = line.rstrip("\n")
        try:
            with gzip.open(root / (rel + ".json.gz"), "rt", encoding="utf-8") as f:
                recs = json.load(f)
        except (FileNotFoundError, ValueError):
            continue
        c = by_cont[base(recs[0].get("Content-Type"))]
        c[0] += 1
        c[4] += len(recs[0].get("tk:content", "").strip())
        emb_chars = 0
        for r in recs[1:]:
            t = len(r.get("tk:content", "").strip())
            e = by_emb[base(r.get("Content-Type"))]
            e[0] += 1
            e[1] += t > 0
            e[2] += t
            emb_chars += t
        c[1] += len(recs) > 1
        c[2] += emb_chars > 0
        c[3] += emb_chars
    print(f"{'container':52s} {'n':>5s} {'w/emb':>6s} {'w/text':>6s} {'emb Mch':>8s} {'cont Mch':>8s}")
    for k, v in sorted(by_cont.items(), key=lambda kv: -kv[1][3])[:15]:
        print(f"{k[:52]:52s} {v[0]:5d} {v[1]:6d} {v[2]:6d} {v[3] / 1e6:8.2f} {v[4] / 1e6:8.2f}")
    t = [sum(v[i] for v in by_cont.values()) for i in range(5)]
    print(f"{'TOTAL':52s} {t[0]:5d} {t[1]:6d} {t[2]:6d} {t[3] / 1e6:8.2f} {t[4] / 1e6:8.2f}")
    print(f"\n{'embedded type':52s} {'n':>7s} {'w/text':>6s} {'Mch':>8s}")
    for k, v in sorted(by_emb.items(), key=lambda kv: -kv[1][0])[:15]:
        print(f"{k[:52]:52s} {v[0]:7d} {v[1]:6d} {v[2] / 1e6:8.2f}")


if __name__ == "__main__":
    main()
