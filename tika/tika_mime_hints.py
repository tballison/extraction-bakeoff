#!/usr/bin/env python3
"""Write rel<TAB>Content-Type for files in a list, read from the container record of Tika's
extracts; feeds docling_extract.py --mime-hints. Files with no Tika extract are skipped."""
import argparse
import gzip
import json
import sys
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tika-extracts", required=True)
    p.add_argument("--file-list", required=True)
    args = p.parse_args()
    root = Path(args.tika_extracts)
    with open(args.file_list, encoding="utf-8") as f:
        for line in f:
            rel = line.rstrip("\n")
            try:
                with gzip.open(root / (rel + ".json.gz"), "rt", encoding="utf-8") as g:
                    ct = json.load(g)[0].get("Content-Type")
            except (FileNotFoundError, ValueError, IndexError):
                continue
            if ct:
                sys.stdout.write(f"{rel}\t{ct}\n")


if __name__ == "__main__":
    main()
