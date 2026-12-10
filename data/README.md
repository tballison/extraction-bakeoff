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

The files are in a zip (8 GB) on [Google Drive](https://drive.google.com/file/d/1CqTUtt8wNewUKFUMxyhjlff5Jmo4MuYD/view?usp=sharing).
The password is `tika-bakeoff-2026`. It is there to keep crawlers, indexers and virus scanners out of
the archive, not to restrict access.

> [!WARNING]
> **This is a parser regression corpus. Treat it as hostile.**
>
> - It deliberately contains malformed, truncated and adversarial files: decompression bombs,
>   malformed archives, and files that hang or crash parsers.
> - Some bug-tracker attachments and web-crawl files may be real malware.
> - Extract and process it only in an isolated environment (a VM or container with no access to
>   anything you care about). Do not open the files in desktop applications.
> - Expect antivirus software to flag or quarantine files once the archive is extracted.

## Terms

The files belong to their original authors and are shared only for research and testing of text
extraction. Please do not redistribute the archive; point people to this page instead.
