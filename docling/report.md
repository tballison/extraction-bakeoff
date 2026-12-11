# Tika vs Docling: text extraction for retrieval

December 2026

*Runs, scripts and report drafted with Claude (Anthropic's Claude Opus 5.5, in Claude Code); study design, configuration choices and review by [@tballison](https://github.com/tballison). Corrections and questions welcome: please [open an issue](https://github.com/tballison/extraction-bakeoff/issues).*

## TL;DR

Tika and Docling are built for different jobs, and each shows its strengths here. Tika is built for breadth: it detects well over a thousand file types and extracts text from hundreds of them, including what is inside attachments and archives. Docling is built for fidelity on PDFs: its Heron layout model and TableFormer table-structure model recover a PDF's reading order, headings and tables. It also transcribes audio and video through its integration of OpenAI's open-source Whisper speech-recognition model. 

On a random 20,000-file sample of the Tika regression corpus, scored only on searchable text, Tika recovers more text from more file types at lower cost. Docling's structural output, which this comparison does not score, is where it does its distinctive work.

**To be clear about the framing**: this is Tika's corpus, scored with Tika's evaluation tool, for Tika's use case of bulk text extraction for search. Docling is designed for a different job, faithful conversion of documents and especially PDFs, and much of what it does well is invisible to this measure. This is not a critique of Docling; the aim is to learn where each tool fits and what each project can borrow from the other.

- **More text from Tika.** Docling extracts 13% fewer distinct dictionary words from the main file than Tika (4.62M vs 5.30M). Per file, Tika has more on 2,587 files and Docling on 535; 12,423 are within 10%.
- **File-type detection is a weak spot for Docling, especially without file extensions.** Docling picks its parser mostly from the extension. It recognizes PDF, docx, doc and HTML from their contents, but xlsx, plain text, email and audio/video files fail without the right extension: on 521 extension-less pilot files, Docling read 326 as they were and 382 once they were named correctly. It also misdetects some files outright, reading 26 kmz files and 44 zips as docx and mbox as CSV. Half this sample (10,310 files, mostly web-crawl files stored under hash names) has no extension. To give Docling the benefit of the doubt, we added the extension matching Tika's detected type to 7,849 of those files before passing them to Docling, as if they had been correctly named. The rest are types Docling has no format for.
- **The gap holds without that help.** On the 9,680 files that kept their original names, Docling ran with no input from Tika and still extracts 10% fewer distinct words.
- **Coverage.** Docling produced text for 14,359 of 20,000 files. It refused 5,018 (gzip, generic XML, RSS/Atom, PostScript and others) and crashed on 121 (74 timeouts, 47 out-of-memory), almost all PDFs. Tika crashed on none.
- **Attachments and embedded files.** Tika's text from attachments and archive members is 4.9× its main-file text, 96% of it from gzip, xz and zip archives. Within documents, embedded objects add 285% to PowerPoint text. Docling reads zip members but no other archives or attachments, and has no mailbox (mbox, PST) support (see Attachments and embedded files).
- **Docling wins** on audio and video (Whisper transcription; Tika returns metadata only) and on about 60 damaged or unusual ods, epub, doc, xls and ppt files where Tika throws an exception (see Follow-on work for Tika).
- **Gaps in Docling:** non-UTF-8 plain text (95–98% of the text lost) and every ppsx/docm/dotx/ott file.
- **Cost.** On 300 random files with one thread per worker on both sides, Docling used 19× Tika's total CPU (6,371 vs 327 CPU-seconds, no GPU). The ratio depends heavily on the PDF mix; across the full 20k the best estimate is about 13× (see Cost).

**The two tools complement each other.** Tika's breadth, type detection and embedded-file handling cover where Docling stops; Docling's Heron and TableFormer models give PDFs structure Tika does not. The simplest way to combine them is a Tika parser that hands PDFs to Docling: Tika keeps detection, attachments and archives, and every PDF it finds, including one attached to an email or inside a zip, gets Docling's layout and tables. A deeper option is to integrate Heron and TableFormer directly into Tika's PDF handling. For PDFs, a prototype would show whether the structural gain justifies the extra CPU, and on which documents to run it.

Docling's newest models are another candidate. [Granite Docling V2](https://huggingface.co/ibm-granite/granite-docling-v2-2b) ([technical report](https://arxiv.org/abs/2611.37727), submitted 27 Nov 2026) comes in 500M and 2B sizes under Apache 2.0. Each is a vision-language model that converts a page image directly into DocLang structured markup, which converts losslessly into a DoclingDocument. It is an end-to-end alternative to the Heron + TableFormer pipeline and was not part of this bakeoff.

## Scope and method

The question is retrieval: how much of a file's searchable text each tool recovers. Both tools were scored with tika-eval Compare (4.3.0-SNAPSHOT). Docling's output was wrapped in Tika's JSON extract format so tika-eval reads both sides the same way.

- **Not measured:** structure. tika-eval ignores reading order, table layout and heading hierarchy, which is where Docling invests most. Structural examples are hand-picked instead (see Where each tool wins).
- **Main metric:** unique common tokens per file, i.e. distinct dictionary words in the extracted text, summed over files. Each distinct word is counted once per file because Docling's markdown repeats a merged table cell's text in every cell it spans, which inflates raw token counts (see Caveats). Raw counts appear only where noted.
- **Tie:** two files are tied when their counts differ by at most 10 tokens or 10%.
- **Two comparisons:** (1) main file only, Tika's container record against Docling's single record; (2) Tika's container plus everything it extracted from embedded files, concatenated into one record, against the same Docling output.
- **Markdown on both sides:** Tika's markdown handler and Docling's `export_to_markdown`.

## Setup

Both tools ran with default settings wherever possible on the same machine: 16 cores, 62 GB RAM, no GPU, everything under `nice`.

|  | Tika | Docling |
| --- | --- | --- |
| Version | 4.3.0-SNAPSHOT (tika-app batch) | 2.153.0 (docling-core 2.108.0, torch 2.15.0 CPU) |
| Configuration | Default parsers and detectors, plus PDF actions, OOXML deleted and moved-from text, and Office macros on; PDF inline images and incremental updates off; markdown handler; MD5 digests; crash ledger | Default `DocumentConverter`; markdown with `compact_tables=True` (non-default, see Caveats) |
| Optional dependencies | Tesseract 5.3.4 for OCR | All docling-slim format extras (office, OpenDocument, iWork, email, web, LaTeX, XML, audio); LibreOffice 24.2 for doc/rtf/xls/ppt; Whisper with ffmpeg; OCR resolved to RapidOCR |
| Parallelism | 8 forked workers, 4 GB heap each | 4 workers × 4 threads |
| Limits | Tika pipes defaults | 600 s timeout, 6 GB memory cap per worker |
| Wall time for 20k files | 1.6 h | 19.6 h |

- **Sample:** 20,000 files, the first 20k lines of a seeded random draw from the 1.2M-file regression list: commoncrawl3 9,715, govdocs1 5,046, bug_trackers 4,244, commoncrawl3_refetched 584, cc-main PDFs 400, other 11. The plan was 100k files; Docling's throughput set the size, to fit about a day of compute.
- **Crashes:** Docling runs in supervised worker processes. A timeout, a memory-cap kill or a dead worker leaves no extract, only a ledger row, exactly as Tika's batch does. tika-eval therefore classifies crashes the same way on both sides.
- **Archives:** Docling's `convert()` rejects multi-document sources. The wrapper falls back to `convert_all()` and concatenates the members.
- **File extensions:** 10,310 files are stored without an extension (hash names from web crawls). For 7,849 of them, Docling received the file under a name with the extension that matches Tika's detected type; the rest got no hint. See File-type detection.

## Coverage and failures

Docling returned text for 72% of files (14,359 of 20,000). Tika returned an extract for all 20,000 and crashed on none.

| Docling status | Files | Meaning |
| --- | --- | --- |
| SUCCESS | 13,877 | Converted |
| UNSUPPORTED | 5,018 | Format refused |
| FAILURE | 490 | Format recognized, conversion failed |
| PARTIAL_SUCCESS | 482 | Converted with errors (mostly zip, epub, video) |
| TIMEOUT | 74 | Killed after 600 s (69 PDFs) |
| OOM | 47 | Killed at the 6 GB cap (31 PDFs, 9 xls) |
| EXCEPTION | 12 | Python exception |

- **PDF reliability:** 100 of 3,133 PDFs (3.2%) timed out or hit the memory cap in Docling. In pre-run tests, a decompression-bomb PDF peaked near 6 GB and returned no text, and `time-me-out.pdf` never finished.
- **What Docling refuses:** octet-stream 795, gzip 449, generic XML 353 (its XML backends cover only JATS, USPTO and XBRL), zlib 286, PostScript 245, RDF/RSS/Atom/KML about 700, AppleDouble 173, bzip2 108.
- **Common failures:** epub 42 of 147, pptx 22 of 146, zip 49 of 398, odt 15 of 437, and every ppsx (python-pptx refuses the slideshow content type).
- **Excluded from scoring:** tika-eval skipped 10 Tika extracts over its 100M-character extract limit (1 for Docling). Those files drop out of the token comparison.

## Extracted text, main file only

"Main file only" means the text each tool returns for the file itself, without text from its attachments, archive members or embedded objects: Tika's container record against Docling's single record. One exception: for zip files, Docling puts the members' text in that record, while Tika keeps it in separate records. Embedded content is compared in Attachments and embedded files.

**What Docling was given.** This is the main run, in which Docling saw every file it could read under a usable name. 9,680 files kept their original extension. For 7,849 files stored without one, we added the extension of Tika's detected type. The other 2,461 extension-less files are types Docling has no format for, and went in as they were.

**Without the added extensions, Docling does noticeably worse.** We did not rerun all 20,000 files without them, but a 521-file pilot of extension-less files ran both ways: Docling read 382 files with the extension and 326 without. xlsx (17 of 17 vs 0), plain text (13 of 13 vs 1) and mp4/webm (14 of 14 vs 0) fail outright without an extension; PDF, docx, doc and HTML are unaffected. A Docling-only deployment on hash-named files would see the lower numbers. See File-type detection.

Docling recovers 13% fewer distinct words than Tika from the main file: 4.62M vs 5.30M unique common tokens over 19,990 scored files (tika-eval skipped 10 over its size limit). Per file, Tika has more on 2,587 and Docling on 535; 12,423 are tied and 4,445 are empty on both sides. Files Docling refused or crashed on count as zero for Docling.

| Tika-detected type | Files | Tika (K unique tokens) | Docling (K) | Empty on both | Tie | Tika more | Docling more |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PDF | 3,133 | 1,610 | 1,383 | 26 | 2,614 | 353 | 140 |
| doc | 2,635 | 1,301 | 1,282 | 23 | 2,503 | 102 | 7 |
| xls | 1,348 | 269 | 250 | 26 | 1,196 | 98 | 28 |
| docx | 1,299 | 473 | 454 | 30 | 1,216 | 52 | 1 |
| ppt | 959 | 307 | 267 | 11 | 752 | 192 | 4 |
| html | 631 | 169 | 157 | 11 | 468 | 131 | 21 |
| text/plain | 511 | 93 | 70 | 51 | 395 | 60 | 5 |
| xhtml | 460 | 118 | 108 | 2 | 335 | 113 | 10 |
| odt | 437 | 92 | 82 | 59 | 357 | 19 | 2 |
| xlsx | 434 | 92 | 79 | 15 | 367 | 46 | 6 |
| zip | 397 | 2 | 55 | 67 | 185 | 14 | 131 |
| rtf | 396 | 168 | 141 | 6 | 313 | 74 | 3 |
| generic XML | 356 | 28 | 0 | 150 | 60 | 146 | 0 |
| ods | 229 | 16 | 19 | 18 | 179 | 6 | 26 |
| RSS, RDF, Atom | 557 | 97 | 0 | 54 | 170 | 333 | 0 |
| epub | 147 | 186 | 150 | 10 | 92 | 36 | 9 |
| images | 744 | 4.8 | 4.2 | 475 | 223 | 28 | 18 |
| audio and video | 643 | 1.1 | 6.9 | 422 | 110 | 16 | 95 |
| archives other than zip | 1,044 | 0.6 | 0 | 809 | 222 | 13 | 0 |
| unknown (octet-stream) | 809 | 0 | 0 | 809 | 0 | 0 | 0 |
| everything else | 2,821 | 270 | 111 | 1,371 | 666 | 755 | 29 |
| **Total** | **19,990** | **5,298** | **4,619** | **4,445** | **12,423** | **2,587** | **535** |

- **Office and PDF:** mostly ties. Where the two differ, Tika usually has more; ppt is the starkest (192 vs 4).
- **PDF:** the 100 Docling timeouts and memory kills count as losses and account for 207K of the 227K-token gap. On the 3,033 PDFs Docling completed, the totals are 1,403K vs 1,383K (−1.4%).
- **zip:** Docling's win is an artifact of the record layout. Docling puts zip members into the main record; Tika puts them in separate embedded records, so they appear only in the embedded comparison.
- **Feeds and XML:** Tika-only, because Docling refuses these types.
- **Audio and video:** Docling's Whisper transcripts against Tika's metadata.
- **Archives other than zip:** near zero on both sides here; Tika's text for these is in embedded records (see Attachments and embedded files), and Docling refuses them.
- **Everything else:** 2,821 files of many smaller types. Tika's lead comes mostly from formats Docling has no backend for or refuses, such as mobi, ppsx, Hangul (hwp), Access, WordPerfect, flat ODT, KML and diffs. Email (eml) and CSV are even; pptx favors Tika (33K vs 22K).
- **Original names only:** the 9,680 files that kept their original extension ran through Docling with no input from Tika at all: Tika 2.61M vs Docling 2.35M (−10%), Tika more on 976 files, Docling on 189. The gap is not an artifact of the added extensions.

## Attachments and embedded files

Tika extracts 4.9× as much text from embedded files as from the main files: 4,807M characters vs 974M. 5,880 of the 20,000 files contain embedded files, and 4,049 of those yield embedded text. Docling reads zip members into its main record but opens no other archive or attachment, so for most of this content it is Tika or nothing.

Tika tags each embedded file with a resource type. The table counts embedded files at every depth; untagged files count as attachments.

| Category | What it holds | Files containing it | Embedded files | With text | Text (M chars) |
| --- | --- | --- | --- | --- | --- |
| Attachment (incl. untagged) | Archive members, email attachments, embedded documents and OLE objects | 4,018 | 49,000 | 27,466 | 4,796.0 |
| Inline | Images and objects placed in a document's body | 1,084 | 6,420 | 3,018 | 6.6 |
| Macro | VBA macros and PDF JavaScript | 222 | 2,232 | 2,227 | 3.6 |
| Thumbnail | Preview images | 2,028 | 2,083 | 790 | 0.2 |
| Other | One multipart/related part | 1 | 1 | 1 | 0.4 |

Macros are counted here but left out of the concatenated comparison below: they are code, not document text. PDF inline images and earlier saved versions of PDFs (incremental updates) were not extracted (see Setup).

| Container type | Files | Embedded text (M chars) | Main-file text (M chars) | Docling |
| --- | --- | --- | --- | --- |
| gzip | 449 | 2,977 | 0.01 | Refused |
| xz | 88 | 921 | 0.00 | Refused |
| zip | 398 | 781 | 0.26 | Members parsed, partly |
| rar | 87 | 27 | 0.03 | Refused |
| ppt | 959 | 25 | 8.8 | No embedded objects |
| tar | 13 | 23 | 0.01 | Refused |
| kmz | 31 | 14 | 0.00 | Misdetected as docx |
| mbox | 50 | 3.2 | 0.00 | Refused 41, misread 9 |

- **Archives dominate:** 96% of the embedded text comes from gzip, xz and zip, mostly logs attached to bug-tracker issues.
- **Office documents:** embedded OLE objects and images add 285% to ppt text. 1,010 of 2,635 doc files have embedded files, but they add only 1.2M characters. 129 xls files carry 657 VBA modules (1.5M characters).
- **PDFs:** 38 PDFs carry attached files (0.65M characters, under 1% of PDF text), and 14 carry JavaScript.
- **Token comparison understates it.** With all non-macro embedded text concatenated into the main record, Tika leads 5.75M vs 4.62M unique tokens (+24%), with Tika more on 3,873 files and Docling on 389. tika-eval caps each record at 10M characters and 200k tokens, and distinct-word counts saturate within a document, so the character volumes above are the better measure.

### Email

In this sample, single emails rarely carry attachments; the large email gap is mailbox files, which Docling has no format for.

| Type | Files | With attachments | Tika body (K chars) | Tika attachments (K chars) | Docling read | Docling (K chars) |
| --- | --- | --- | --- | --- | --- | --- |
| eml (message/rfc822) | 80 | 9 | 3,377 | 539 | 80 | 4,700 |
| msg (Outlook) | 3 | 1 | 4 | 3 | 3 | 4 |
| mbox | 50 | 50 (511 messages) | 0 | 3,161 | 9 | 345 |
| pst (Outlook archive) | 1 | 1 (365 mail items) | 10 | 7 | 0 | 0 |

- **Single emails (eml, msg):** Docling read all 83. Only 10 have attachments (46 in all), nearly all images and CSS from HTML mail; there is one PDF attachment in the whole sample. Docling's text is larger than Tika's body text (4.70M vs 3.38M characters); the reason has not been checked.
- **Mailboxes:** Tika splits each mbox into its messages (511) and extracts every one. Docling refused 41 of the 50 and read the other 9 as CSV (7) or plain text (2), recovering 0.34M of Tika's 3.16M characters. Docling does not support PST; Tika extracts its 365 mail items.
- **Emails inside other files:** 20 more emails sit inside gzip and zip archives. Tika reaches them; Docling does not open gzip.
- **Scope:** these emails are mostly web-crawl and bug-tracker files, not a mail archive. A corporate mail corpus, where PDF and Office attachments are common, would make attachment parsing matter far more than it does here.

## File-type detection

Docling picks a backend mostly from the file extension. PDFs work without one, but xlsx, plain text, email and media files mostly fail. Measured on 521 extension-less pilot files, each run once with no extension and once named with the extension of Tika's detected type:

| Tika-detected type | Files | OK, no extension | OK, with extension |
| --- | --- | --- | --- |
| PDF | 98 | 97 | 97 |
| docx | 68 | 67 | 67 |
| doc | 57 | 56 | 57 |
| html | 19 | 18 | 19 |
| xlsx | 17 | 0 | 17 |
| xls | 13 | 9 | 13 |
| text/plain | 13 | 1 | 13 |
| xhtml | 10 | 10 | 10 |
| mp4 + webm | 14 | 0 | 14 |
| ppsx | 4 | 0 | 0 |
| All 521 | 521 | 326 | 382 |

- **No extension needed:** PDF, docx, doc, xhtml, html, pptx, odt, images, wav and mp3.
- **Extension required:** xlsx, txt, mp4, webm, mov, m4v, xlsm, eml, vtt; most xls.
- **No help either way:** RSS/Atom/RDF/KML, generic XML, gzip, rar, xz, hwp, svg, BibTeX, ppsx. Docling has no backend for these, and ppsx fails even when correctly named.
- **False success without an extension:** one RTF "succeeded" by emitting its raw RTF markup (1.05M characters) as text. The no-extension column therefore slightly overstates Docling.
- **In the main run:** files with no extension were given one derived from Tika's detection, which stands in for a user whose files are correctly named. This flatters Docling a little, since real file names are sometimes wrong. A Docling-only deployment on hash-named blobs would see the failures in the no-extension column.

## Cost

Measured the same way on both sides, Docling used 19× Tika's CPU on a random 300-file subset. The 20k-file run used two different per-file measures and gives 16×; corrected for that, the full-sample ratio is about 13×. On the same machine the full run took 19.6 h for Docling and 1.6 h for Tika.

**Matched CPU run (300 random files from the 20k).** Each tool ran with 4 workers of one thread each (`OMP_THREAD_LIMIT=1` for Tesseract; Docling 1 thread per worker), one tool after the other on an otherwise idle machine. CPU is the total user plus system time of each run's whole process tree: JVMs, Tesseract, LibreOffice, and model loading.

|  | Tika | Docling | Ratio |
| --- | --- | --- | --- |
| Total CPU, whole run (s) | 327 | 6,371 | 19× |
| Sum of per-file times (s) | 255 (parse clock time) | 6,330 (CPU) | 25× |
| Same, 56 PDFs only (s) | 83 | 5,381 | 65× |
| Wall time (s) | 95 | 1,435 | 15× |
| Docling status |  | 221 OK, 5 partial, 67 unsupported, 7 failed |  |

- **Calibration against the 20k run:** on these same 300 files, the 20k run's measures gave 25× (Docling 10,690 CPU-s at 4 threads vs Tika 427 s parse time), against 19× when matched. Applying that 0.78 correction to the 20k figure of 16× gives about 13×.
- **Why this subset runs higher than the 20k average:** its PDFs are cheap for Tika (1.5 s each vs 8.6 s on average across the 20k), whose PDF time is dominated by a tail of OCR-heavy files. 300 files is too few to sample that tail well.
- **Docling threading:** with 4 threads per file, Docling spent 69% more CPU on the same files than with 1 thread (10,690 vs 6,330 s), in exchange for lower latency.

Per type in the matched run, Docling ranges from slightly cheaper than Tika (ppt) to about 65× more expensive (PDF). PDFs are 85% of Docling's time.

| Type | Files | Tika (s/file, parse clock) | Docling (CPU s/file) | Docling ÷ Tika |
| --- | --- | --- | --- | --- |
| PDF | 56 | 1.5 | 96 | 65× |
| xls | 23 | 0.22 | 5.8 | 27× |
| png + jpeg | 9 | 0.31 | 5.4 | 17× |
| epub | 4 | 0.5 | 5.8 | 11× |
| doc | 35 | 1.1 | 5.3 | 4.7× |
| docx | 19 | 0.6 | 1.5 | 2.3× |
| ppt | 9 | 4.3 | 3.9 | 0.9× |
| mp3 | 3 | ~0 (metadata only) | 124 (Whisper) | n/a |
| All | 300 | 0.85 | 21 | 25× |

- **doc and xls** include LibreOffice converting the file before Docling parses it.
- **The one-thread limit was not fully held.** Whisper used about 11 cores per worker (371 CPU-s in 32 s wall), and Docling's PDF pipeline about 1.25 (5,381 CPU-s in 4,316 s wall). Pinning each worker to one core would cut the mp3 figure sharply, but would not change the PDF picture or the overall 19×.

**20k-file run (different measures on each side)**

| Type | Files | Docling CPU (s) | Tika parse (s) | Ratio |
| --- | --- | --- | --- | --- |
| PDF | 3,133 | 599,125 | 26,807 | 22× |
| doc | 2,635 | 17,820 | 1,796 | 9.9× |
| zip | 398 | 16,567 | 705 | 23× |
| mp3 | 115 | 6,652 | 11 | Whisper vs metadata |
| ppt | 959 | 5,216 | 7,376 | 0.71× |
| xls | 1,348 | 5,039 | 321 | 16× |
| All | 20,000 | 680,005 | 42,223 | 16× |

- **PDF dominates:** 79% of Docling's wall time. Docling runs layout and table-structure models on every page, on CPU here; a GPU would change this ratio. Tika's PDF time includes Tesseract OCR.
- **Units differ:** Docling's figure is process CPU time including LibreOffice child processes; Tika's is per-file clock time, not CPU time. Tesseract runs as a separate process and may use several threads, so Tika's CPU use can be above or below that clock time. The 20k table above is therefore indicative only; use the matched run for speed claims.

## Where each tool wins

Each tool has clear wins. Tika's come from breadth: charsets, rare formats, embedded files. Docling's come from transcription, from some files Tika can't open, and from structure.

**Docling**

- **Audio and video:** Whisper transcription. mp3 goes from 2K tokens of Tika metadata to 13.6K tokens of transcript. English speech transcribes cleanly; an Italian clip was mostly garbled.
- **Files Tika fails to parse:** about 60 files (26 ods, 15 epub, 6 doc, 6 xls, 3 ppt) where Tika threw an exception and Docling produced text, e.g. `govdocs1/116/116338.doc` (0 vs 14,329 tokens) and `bug_trackers/LIBRE_OFFICE/58331-70624/LIBRE_OFFICE-70100-0.xls` (0 vs 25,043). Most are damaged files that LibreOffice tolerates or formats Apache POI doesn't support; a few are Tika bugs (see Follow-on work for Tika).
- **ods:** more distinct words on 26 files vs 6.
- **Tables:** Docling emits markdown tables where Tika emits paragraphs. This applies to RTF (Tika's RTF markdown has no tables) and to old Excel files. The sample has 31 Excel 4 worksheets, all from govdocs1; Docling converts them through LibreOffice into tables with the cells' displayed values. Tika's OldExcelParser emits one cell per paragraph with raw numbers: "1.738433E7" for 17384330, "0.0" for a cell displayed as "--". Three Excel 3 files named .unk were refused by Docling. For example, an RTF SEC Form 4 (`commoncrawl3/OE/OEJCBTUDNBCPSQIN4L72BETT5C7YUUHP`) is real tables in Docling and flat paragraphs in Tika.

**PDFs where Tika got almost nothing.** 23 PDFs have at least 200 characters from Docling and less than a tenth of that from Tika. All are scans, and each comes down to one of three OCR gaps in Tika:

- **Thin text layer (14):** each page carries a small real text layer (a scanner stamp, a running header, a clipping-service banner) of 14–188 characters. That is above the 10-character threshold of Tika's default OCR rule, so Tika never OCRs the scanned page. Docling OCRs the picture regions on every page.

    The clearest cases sit just over the threshold. The only text layer on each page is a stamp, and forcing OCR on the rendered page (Tesseract, English) recovers the scan:

    | File | Text layer on each page | Chars/page | Tika chars | Docling chars |
    | --- | --- | --- | --- | --- |
    | `commoncrawl3/DG/DGMJ6KE45HBHQJRTCCHDXRY6IDL2UBTG` | "Scanned with CamScanner" | 23 | 55 | 1,066 |
    | `commoncrawl3/C2/C2L2UFBGZFIBT56LCUSXXJQ23ARHGZE2` | "Scanned with CamScanner" (Hindi scan; garbled on both sides without a Hindi OCR model) | 23 | 104 | 1,800 |
    | `commoncrawl3/SU/SUSOLGOYXHTQCBNAIRH3QPPTDMTDCNIP` | "PRESSESPIEGEL" on page 2 | 14 | 189 | 2,629 |
    | `commoncrawl3_refetched/EQ/EQJXIHJAV47KNSH622VJKL5PPCZSAFMY` | "2 / 5 Phoca PDF" page footer | 15 | 594 | 11,937 |
    | `commoncrawl3_refetched/6R/6RCDF4O5C3CV3K4M2SJT6FR6LCX4KFHZ` | press-clipping header ("Data, Pagina, Foglio" and a date) on 26 of 27 pages | 28–35 | 4,017 | 72,579 |

    "Scanned with CamScanner" alone is enough to switch off OCR for every page a phone scanning app stamps.
- **JPEG 2000 scans (6):** the page images are JPEG 2000. Tika cannot ship the JPEG 2000 decoder for license reasons (LEGAL-195) and this run did not add it, so PDFBox renders blank pages and Tesseract reads nothing. Tika still counts the pages as OCR'd and records no warning. Rendered with pdfium, Tesseract reads all six.
- **Page too large to render (3):** at 300 dpi the page exceeds Tika's 100M-pixel rendering limit, so Tika skips OCR for that page instead of rendering at a lower resolution.

| File | Tika chars | Docling chars | Cause | Docling text |
| --- | --- | --- | --- | --- |
| `commoncrawl3_refetched/6R/6RCDF4O5C3CV3K4M2SJT6FR6LCX4KFHZ` | 4,017 | 72,579 | Thin text layer (27-page press review, ~33 chars/page) | Good |
| `commoncrawl3_refetched/EQ/EQJXIHJAV47KNSH622VJKL5PPCZSAFMY` | 594 | 11,937 | Thin text layer (15–27 chars/page) | Good |
| `commoncrawl3/J7/J7BFR6BWPLHJV77O3XXAKC4FOOBPZ2SX` | 158 | 7,249 | Thin text layer (45 chars/page) | Good |
| `govdocs1/472/472329.pdf` | 434 | 5,028 | Thin text layer (court-filing header, 75 chars/page) | Good |
| `commoncrawl3/UT/UTSXICFMGTSG7AMODOWXDEPMAT7L3MTA` | 262 | 4,666 | Thin text layer (79 chars/page) | Good |
| `commoncrawl3/DW/DWN7GREPHSXIY3KIIJVTSC2NYRM55CUV` | 143 | 3,891 | Thin text layer (68 chars/page) | Garbled (Hebrew newspaper) |
| `govdocs1/733/733189.pdf` | 254 | 3,152 | Thin text layer (print-job header, 115 chars/page) | Good |
| `commoncrawl3/SU/SUSOLGOYXHTQCBNAIRH3QPPTDMTDCNIP` | 189 | 2,629 | Thin text layer (14–106 chars/page) | Good |
| `commoncrawl3/7V/7VFSOQGEZFPEISWDWYTUYJE53T22TIXH` | 196 | 2,588 | Thin text layer (188 chars/page) | Good |
| `commoncrawl3/C2/C2L2UFBGZFIBT56LCUSXXJQ23ARHGZE2` | 104 | 1,800 | Thin text layer ("Scanned with CamScanner", 23 chars/page) | Garbled |
| `commoncrawl3/V7/V7VPUIZEXWXAM2PFJYUNGM3VOYTZOHAU` | 94 | 1,675 | Thin text layer (42 chars/page) | Good |
| `commoncrawl3/DG/DGMJ6KE45HBHQJRTCCHDXRY6IDL2UBTG` | 55 | 1,066 | Thin text layer ("Scanned with CamScanner", 23 chars/page) | Good |
| `commoncrawl3/UL/UL4OLV4QLAB2KWD7LCSSCXG6DADHPW66` | 58 | 1,008 | Thin text layer (49 chars/page) | Good |
| `commoncrawl3/JS/JSZOIGJJGQ3GGAW2JXSXVLVBO6NPVDCA` | 49 | 704 | Thin text layer (49 chars/page) | Good |
| `bug_trackers/REDHAT/1549087-1554506/REDHAT-1553235-0.pdf` | 0 | 27,779 | JPEG 2000 (48 pages) | Good |
| `cc-main-2021-31-pdf-untruncated/0079/0079951.pdf` | 17 | 9,938 | JPEG 2000 | Good |
| `bug_trackers/pdf.js/pdf.js-10719-0.pdf` | 0 | 7,446 | JPEG 2000 | Good |
| `commoncrawl3/XA/XAAQJ3SFQC7SVE2OLXTLZBQPA7HW3LUX` | 32 | 1,749 | JPEG 2000 | Partly garbled |
| `commoncrawl3/5U/5UIK6IGROPX4ZJRT7KHG2IDKO4JU627W` | 0 | 507 | JPEG 2000 | Garbled |
| `commoncrawl3/YS/YS5OYTBRMEXRG4GEYOF36Y6SJ7IWWNH5` | 14 | 233 | JPEG 2000 | Garbled |
| `commoncrawl3_refetched/CT/CTYJT5U3RPCF46HA675A3AX7ASTPEVHM` | 0 | 3,023 | Page too large (150M pixels) | Good |
| `commoncrawl3_refetched/ES/ESK7XF52ERNFEROJLFB2GCJVEOTMTPKT` | 0 | 1,893 | Page too large (151M pixels) | Good |
| `bug_trackers/MOZILLA/716687-822422/MOZILLA-724022-0.pdf` | 0 | 1,564 | Page too large (113M pixels) | Garbled |

The JPEG 2000 gap is wider than this table: 47 of the 3,133 PDFs contain JPEG 2000 images, but most also have a real text layer, so only these six lose most of their text.

**Tika**

- **Non-UTF-8 plain text:** Docling assumes UTF-8 and loses most of the text. IBM850 −95% tokens, windows-1250 −98%, Shift-JIS (windows-31j) dice 0, windows-1251 dice 0.21.
- **Formats Docling recognizes but cannot open:** ppsx 45 of 45, ott 11, dotx 10, docm 6, all with no text.
- **Misdetection:** Docling sniffs kmz files (26) and some zips (44) as docx and fails them; it reads mbox as CSV.
- **Formats Docling doesn't support:** RSS, Atom, RDF, KML, generic XML, PostScript, archives other than zip, Access, mobi.
- **Attachments: see Attachments and embedded files**.
- **Robustness:** no timeouts or memory kills, against 121 in Docling.

**Structure: where Docling shines**

Docling's table model turns a dense printed table into clean rows and columns that a person, a spreadsheet or a RAG chunker can use directly. A Federal Register CFR checklist (`govdocs1/783/783567.pdf`, April 2008, 3 pages) shows it well.

Tika's text runs several table rows together in one paragraph:

```
5 Parts:  1–699 ........ (869–064–00005–0) ...... 63.00 Jan. 1, 2008  700–1199 ...... (869–064–00006–8) ...... 53.00 Jan. 1, 2008  *1200–End ...... (869–064–00007–6) ...... 64.00 Jan. 1, 2008
```

Docling recovers the table, with its header row and one row per entry:

```
| Title            | Stock Number               | Price | Revision Date |
| 5 Parts:         |                            |       |               |
| 1-699 ........   | (869-064-00005-0) ......   | 63.00 | Jan. 1, 2008  |
| 700-1199 ......  | (869-064-00006-8) ......   | 53.00 | Jan. 1, 2008  |
| *1200-End .....  | (869-064-00007-6) ......   | 64.00 | Jan. 1, 2008  |
```

Docling also marks "CFR CHECKLIST" as a heading and drops the running page header, so each chunk starts with content rather than page furniture. It is not a one-off: 281 short PDFs in the sample have Docling tables where Tika's output has none, with about the same amount of text on both sides.

## Caveats

Each of these moves the numbers and should travel with them. The first one decides the xls and rtf results.

- **Merged-cell repetition:** Docling's markdown repeats a merged cell's text in every cell it spans. The SEC Form 4 RTF above is 10K characters in Tika and 382K in Docling (dice 0.95). Raw token counts would make Docling the winner on xls (547 vs 98 files) and rtf (120 vs 20). Counting distinct words reverses both (98 vs 28, 74 vs 3).
- **compact_tables:** Docling's default markdown pads table cells with spaces. That tripled one xls (2.92M characters vs 0.93M compact) and risked tika-eval's 10M-character cap, so Docling ran with `compact_tables=True`. The text content is identical.
- **Common tokens are dictionary words:** numbers and codes don't count on either side, so numeric spreadsheets score low for both tools.
- **Placeholder tokens:** both markdowns contain image placeholders (Tika: "embedded", "image", "png"; Docling: "image"), a small amount of noise.
- **Extensions from Tika:** see File-type detection; this flatters Docling slightly.
- **Docling limits:** a longer timeout or a larger memory cap would recover some of the 100 failed PDFs, at higher cost.
- **OCR engines differ:** Tesseract for Tika, RapidOCR for Docling (its automatic choice with no other engine installed). On images the two agree only partly (dice 0.39–0.53) at similar volume. By default Tika OCRs a PDF page only when its text layer is nearly empty (under 10 characters) or garbled (over 10 glyphs with no Unicode mapping); Docling also OCRs picture regions on pages that have text. Docling therefore does more OCR work on mixed pages, and sometimes recovers text from figures that Tika misses.
- **Tika configuration:** the first Tika run picked up tika-app batch mode's built-in forensics settings, which also extract PDF inline images and earlier saved versions of each PDF. Those settings repeated PDF text in the saved-version records and made Tika 1.5–1.9× slower, mostly by running OCR on PDF inline images. Every number here comes from a rerun with the configuration in Setup.
- **File-type labels:** Docling reports formats, not MIME types. The labels in the tika-eval reports come from the wrapper: Tika's type when Docling's format accepts it, otherwise the format's own type.

## Follow-on work for Tika

This bakeoff points to concrete work on the Tika side: two capabilities to borrow from Docling, a handful of parser bugs, and some format gaps.

**Borrow from Docling**

- **Wrap Docling for PDFs (simplest):** a Tika parser that shells out to the `docling` command line for each PDF, as Tika's external parsers do, and maps Docling's markdown back into Tika's XHTML. Tika keeps doing what it is good at, detection, recursion into attachments and archives, and every other format, while each PDF it reaches gets Docling's reading order, headings and tables: the PDF attached to an email, the PDF inside a zip, the PDF embedded in a Word file. The costs come with it: Docling used 22–65× Tika's CPU on PDFs in this bakeoff, and timed out or ran out of memory on 3.2% of them, so the wrapper should fall back to Tika's own PDF parser on failure or timeout, and could be limited to the PDFs that need it (short documents, or pages with tables). Each call also pays Docling's startup and model loading; if that dominates, a long-running Docling process would avoid it.
- **PDF structure, integrated:** integrate Docling's Heron layout and TableFormer table-structure models, for example as an optional PDF parser or post-processor. A prototype would show whether the structural gain justifies the extra CPU, and on which documents to run it.
- **Audio and video transcription:** Tika returns only metadata for audio and video, where Docling transcribes them through its Whisper integration. A transcription parser on the `tika-vlm` pattern (an OpenAI-compatible `/v1/audio/transcriptions` endpoint serving Whisper or a similar model), reusing `FfmpegSegmenter`, would close the gap. Tika's full Docker image already ships ffmpeg.

**Parser bugs found in this sample.** In each case Docling produced text and Tika threw an exception.

| Issue | Files | Likely fix |
| --- | --- | --- |
| ods: an empty `styles.xml` aborts the whole parse, though `content.xml` is fine | 19 | Treat an unreadable `styles.xml` as non-fatal |
| EPUB: malformed XHTML (unquoted attributes, undeclared `&nbsp;`, unbound prefixes) fails the strict XML parser | 9 | Fall back to the HTML parser |
| EPUB: obfuscated fonts, routine in commercial EPUBs, raise `EncryptedDocumentException` | 6 | Refuse only encrypted content documents, not obfuscated fonts |
| ods: JDK 25's `jdk.xml.maxGeneralEntitySizeLimit` (100,000) stops parsing on very long attribute values; Tika keeps the text up to that point | 5 | Set the limit in Tika's own XML parser configuration |
| OCR: Tesseract can't read a slightly malformed GIF that Docling OCRs (the accompanying "read_params_file: Can't open -c" messages come from an argument-order bug fixed in TIKA-5065 after this build) | 1 | Re-encode images Tesseract rejects to PNG and retry |

**PDF OCR gaps.** These explain the 23 scanned PDFs where Tika got almost nothing (see Where each tool wins).

- **OCR picture regions on pages that have a text layer.** Tika's default rule OCRs a page only when it has under 10 characters, so a scanned page with a stamp or header is never OCR'd (14 files). Docling OCRs bitmap regions over a size threshold. Tika could do the same, or trigger OCR when images cover most of the page.
- **Render oversized pages at a lower resolution** instead of skipping OCR when a page exceeds the 100M-pixel limit at 300 dpi (3 files).
- **Warn when an image cannot be decoded.** Without the JPEG 2000 decoder, Tika renders blank pages, reports them as OCR'd and records no warning (6 files). Users can add `jai-imageio-jpeg2000` to the classpath themselves; the documentation should say so.

**Format gaps.** 15 doc, xls and ppt files fail in Apache POI but open in LibreOffice: Word 2 and MS Write files, PowerPoint 95, raw Excel (BIFF) streams with no OLE2 wrapper, and truncated or slightly corrupt files.

**Markdown output.** There are no tables for Excel 2–5 (OldExcelParser) or RTF, and OldExcelParser emits raw numbers rather than cell display values.

**Tooling.** tika-eval 4.x Compare lost 3.x's `-alterExtract` (it is fixed to as-is), which forced the concatenation preprocessing used here.

## Reproduction

The 20,000 files are a random sample of the Apache Tika regression corpus (web crawls, govdocs1, bug-tracker attachments). The file list, the scripts and the Tika configuration are in the [extraction-bakeoff](https://github.com/tballison/extraction-bakeoff) repository. The files themselves are five zips on the repository's [`data-v1` release](https://github.com/tballison/extraction-bakeoff/releases/tag/data-v1) (8 GB in all, password `tika-bakeoff-2026`). As a parser regression corpus, it includes malformed files and unvetted files from the web and bug trackers; see the [data README](https://github.com/tballison/extraction-bakeoff/tree/main/data). The files belong to their original authors and are shared for research and testing only; please do not redistribute them. The method can be rerun on any file collection with the steps below.

1. Run Tika batch (tika-app 4.3.0-SNAPSHOT) with the parser configuration in Setup, the markdown handler, and Tesseract on the PATH.
2. From Tika's extracts, build extension hints (relative path and detected MIME type) for files that have no extension.
3. Run Docling 2.153.0 through the wrapper with those hints. The wrapper supervises worker processes, enforces a 600 s timeout and a 6 GB memory cap, records crashes in a ledger, and writes Tika-format JSON.
4. For the embedded comparison, concatenate each Tika extract's embedded content into its container record.
5. Run tika-eval Compare twice: Tika against Docling, and concatenated Tika against Docling.
6. Sum unique common tokens per container from the Compare databases, by Tika-detected type.

The repository has the Docling wrapper, the run scripts, the Tika concatenation and hint builders, the SQL and the analysis scripts, with pinned package versions.
