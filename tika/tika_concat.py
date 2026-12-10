#!/usr/bin/env python3
"""Rewrite Tika RMETA extracts so each holds one record: the container's metadata with all
embedded content concatenated into tk:content (tika-eval's CONCATENATE_CONTENT_INTO_FIRST,
which 4.x Compare no longer exposes). The .run-info ledger is copied so -pa still works.
Macro/script records (MACRO) are left out of the text and counted in bakeoff:tika-excluded-count.
"""
import argparse
import gzip
import json
import multiprocessing as mp
import os
import shutil
from pathlib import Path

CONTENT = "tk:content"
RTYPE = "tk:embedded-resource-type"
EXCLUDE = {"MACRO"}


def convert(args):
    src, dst = args
    with gzip.open(src, "rt", encoding="utf-8") as f:
        mlist = json.load(f)
    if not mlist:
        return
    first = mlist[0]
    kept = [first] + [m for m in mlist[1:] if m.get(RTYPE) not in EXCLUDE]
    first[CONTENT] = "\n\n".join(c for m in kept if (c := m.get(CONTENT)))
    first["bakeoff:tika-embedded-count"] = str(len(mlist) - 1)
    first["bakeoff:tika-excluded-count"] = str(len(mlist) - len(kept))
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump([first], f, ensure_ascii=False)
    os.replace(tmp, dst)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input-root", required=True, help="Tika extracts (*.json.gz)")
    p.add_argument("--output-root", required=True)
    p.add_argument("--workers", type=int, default=os.cpu_count())
    args = p.parse_args()
    src_root, dst_root = Path(args.input_root), Path(args.output_root)

    run_info = src_root / ".run-info"
    if run_info.is_dir():
        shutil.copytree(run_info, dst_root / ".run-info", dirs_exist_ok=True)

    jobs = ((s, dst_root / s.relative_to(src_root))
            for s in src_root.rglob("*.json.gz") if ".run-info" not in s.parts)
    with mp.Pool(args.workers) as pool:
        for _ in pool.imap_unordered(convert, jobs, chunksize=64):
            pass


if __name__ == "__main__":
    main()
