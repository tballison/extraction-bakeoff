#!/usr/bin/env python3
"""Rank PDFs where docling found tables and Tika's markdown has none, with similar text volume.
Usage: pdf_showcase.py <tika-extracts> <docling-extracts> <hints.tsv> [n]"""
import gzip
import json
import re
import sys
from pathlib import Path

ROW = re.compile(r"^\|.*\|\s*$", re.M)


def load(p):
    try:
        with gzip.open(p, "rt", encoding="utf-8") as f:
            return json.load(f)[0]
    except (FileNotFoundError, ValueError):
        return None


def main():
    t_root, d_root = Path(sys.argv[1]), Path(sys.argv[2])
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 25
    rows = []
    for line in open(sys.argv[3], encoding="utf-8"):
        rel, ct = line.rstrip("\n").split("\t", 1)
        if not ct.startswith("application/pdf"):
            continue
        d = load(d_root / (rel + ".json.gz"))
        if not d or d.get("docling:status") != "SUCCESS":
            continue
        tables = int(d.get("docling:tables", 0) or 0)
        pages = int(d.get("xmpTPg:NPages", 0) or 0)
        if tables < 2 or not 1 <= pages <= 12:
            continue
        t = load(t_root / (rel + ".json.gz"))
        if not t:
            continue
        tc, dc = t.get("tk:content", ""), d.get("tk:content", "")
        if not tc.strip():
            continue
        ratio = len(dc) / max(1, len(tc))
        t_rows, d_rows = len(ROW.findall(tc)), len(ROW.findall(dc))
        if t_rows == 0 and 0.7 <= ratio <= 1.5 and d_rows >= 10:
            rows.append((d_rows / pages, rel, pages, tables, d_rows, len(tc), len(dc)))
    rows.sort(reverse=True)
    print("rows/page  pages tables d_rows tika_chars docl_chars  file")
    for r in rows[:n]:
        print(f"{r[0]:8.1f} {r[2]:6d} {r[3]:6d} {r[4]:6d} {r[5]:10d} {r[6]:10d}  {r[1]}")
    print(f"candidates: {len(rows)}")


if __name__ == "__main__":
    main()
