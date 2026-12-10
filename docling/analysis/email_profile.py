#!/usr/bin/env python3
"""Email in the sample: top-level email containers (attachments, body vs attachment text, docling result)
and emails nested inside other files. Usage: email_profile.py <tika> <docling> <file-list>"""
import collections
import gzip
import json
import sys
from pathlib import Path

EMAIL = ("message/rfc822", "application/vnd.ms-outlook", "application/mbox", "application/vnd.ms-outlook-pst")


def base(ct):
    return (ct or "").split(";")[0].strip()


def load(p):
    try:
        with gzip.open(p, "rt", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return None


def main():
    t_root, d_root = Path(sys.argv[1]), Path(sys.argv[2])
    top = collections.defaultdict(lambda: collections.Counter())
    att_types = collections.Counter()
    nested = collections.Counter()
    examples = []
    for line in open(sys.argv[3], encoding="utf-8"):
        rel = line.rstrip("\n")
        recs = load(t_root / (rel + ".json.gz"))
        if not recs:
            continue
        ct = base(recs[0].get("Content-Type"))
        for r in recs[1:]:
            if base(r.get("Content-Type")) in EMAIL:
                nested[base(recs[0].get("Content-Type"))] += 1
        if ct not in EMAIL:
            continue
        c = top[ct]
        body = len(recs[0].get("tk:content", "").strip())
        att = [r for r in recs[1:] if r.get("tk:embedded-resource-type") != "INLINE"]
        att_text = sum(len(r.get("tk:content", "").strip()) for r in recs[1:])
        d = (load(d_root / (rel + ".json.gz")) or [{}])[0]
        dlen = len(d.get("tk:content", "").strip())
        c["n"] += 1
        c["with_att"] += bool(att)
        c["att_with_text"] += att_text > 0
        c["attachments"] += len(att)
        c["body_chars"] += body
        c["att_chars"] += att_text
        c["docling_chars"] += dlen
        c["docling_ok"] += d.get("docling:status") in ("SUCCESS", "PARTIAL_SUCCESS")
        for r in att:
            att_types[base(r.get("Content-Type"))] += 1
        if att_text > 0:
            examples.append((att_text, rel, ct, len(att), body, dlen,
                             sorted({base(r.get("Content-Type")) for r in att})[:4]))
    for ct, c in top.items():
        print(ct, dict(c))
    print("attachment types:", att_types.most_common(15))
    print("emails nested in other containers, by container type:", nested.most_common(10))
    for e in sorted(examples, reverse=True)[:12]:
        print(e)


if __name__ == "__main__":
    main()
