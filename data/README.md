# Data

`sample20k.txt` lists the 20,000 files used in the docling bakeoff, one path per line, relative to
the corpus root. They are the first 20,000 lines of a seeded random draw from the 1.2M-file Apache
Tika regression corpus:

| Source | Files | Content |
| --- | --- | --- |
| `commoncrawl3/`, `commoncrawl3_refetched/`, `cc-main-2021-31-pdf-untruncated/`, `cc_large/` | 10,709 | Common Crawl files, many under hash names with no extension |
| `govdocs1/` | 5,046 | US government documents (Digital Corpora govdocs1) |
| `bug_trackers/` | 4,244 | Attachments from public bug trackers |
| `dangerous-paths/` | 1 | A PDF from a parser test suite |

## Download

The files are in five zips (8 GB in all) attached to the [`data-v1` release](https://github.com/tballison/extraction-bakeoff/releases/tag/data-v1).
Each zip unzips on its own into the same directory tree, so you can download only the parts you
need; `PART-N.txt` inside each zip lists its files, and `FILES.txt` lists all 20,000.

The password is `tika-bakeoff-2026`. It is there to keep crawlers, indexers and virus scanners out of
the archive, not to restrict access.

```bash
for i in 1 2 3 4 5; do unzip -P tika-bakeoff-2026 -o tika-bakeoff-2026-part$i.zip -d corpus; done
```

> [!NOTE]
> This is a parser regression corpus, so it includes malformed and unusual files, some collected
> because they crashed or hung parsers. Files come from the open web and bug trackers and have not
> been vetted; antivirus software may flag some of them. A VM or container is a sensible place to
> work with them.

## Terms

The files belong to their original authors and are shared only for research and testing of text
extraction. Please do not redistribute the archive; point people to this page instead.
