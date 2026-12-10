#!/usr/bin/env python3
"""Rewrite docling extracts' Content-Type. The wrapper wrote FormatToMimeType[fmt][0], which mislabels
(pptx -> presentationml.template, all audio -> audio/x-wav). New label: Tika's MIME when docling's
format accepts it, else the format's first MIME (keeps real misdetections visible). Adds docling:format.
Usage: relabel_docling.py <docling-extracts> <out> <hints.tsv>"""
import gzip
import json
import os
import shutil
import sys
from pathlib import Path

from docling.datamodel.base_models import FormatToMimeType


def main():
    src, dst, hints = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    tika = {}
    with open(hints, encoding="utf-8") as f:
        for line in f:
            rel, ct = line.rstrip("\n").split("\t", 1)
            tika[rel] = ct.split(";")[0].strip().lower()
    by_first = {}
    for fmt, mimes in FormatToMimeType.items():
        by_first.setdefault(mimes[0], []).append(fmt)  # application/xml is shared by the XML_* formats
    shutil.copytree(src / ".run-info", dst / ".run-info", dirs_exist_ok=True)
    changed = kept = 0
    for p in src.rglob("*.json.gz"):
        rel_gz = p.relative_to(src)
        if rel_gz.parts[0] == ".run-info":
            continue
        with gzip.open(p, "rt", encoding="utf-8") as f:
            recs = json.load(f)
        md = recs[0]
        ct = md.get("Content-Type")
        fmts = by_first.get(ct, [])
        if fmts:
            md["docling:format"] = ",".join(x.name for x in fmts)
            accepted = {m.lower() for x in fmts for m in FormatToMimeType[x]}
            t = tika.get(str(rel_gz)[: -len(".json.gz")])
            if t and t in accepted and t != ct:
                md["Content-Type"] = t
                changed += 1
            else:
                kept += 1
        out = dst / rel_gz
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(out.name + ".tmp")
        tmp.write_bytes(gzip.compress(json.dumps(recs, ensure_ascii=False).encode("utf-8")))
        os.replace(tmp, out)
    print(f"relabeled {changed}, kept {kept}")


if __name__ == "__main__":
    main()
