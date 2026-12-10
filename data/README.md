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

The files are in a password-protected zip (8 GB) on
[Google Drive](https://drive.google.com/file/d/1CqTUtt8wNewUKFUMxyhjlff5Jmo4MuYD/view?usp=sharing);
[open an issue](https://github.com/tballison/extraction-bakeoff/issues) for the password. The corpus
deliberately contains malformed and hostile files (decompression bombs, parser crashers), and some
bug-tracker attachments may be malicious. Handle it only in an isolated environment.
