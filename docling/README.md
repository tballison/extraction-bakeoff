# Tika vs docling (December 2026)

Retrieval-focused comparison: how much searchable text each tool recovers from 20,000 random files
(see Data below), scored with tika-eval Compare. Structure (reading order, tables,
headings) is not scored.

Results: [report.md](report.md).

## Data

The 20,000 files are listed in [`../data/sample20k.txt`](../data/sample20k.txt). The files themselves are a
zip (8 GB) on [Google Drive](https://drive.google.com/file/d/1CqTUtt8wNewUKFUMxyhjlff5Jmo4MuYD/view?usp=sharing), password `tika-bakeoff-2026`.

> [!WARNING]
> The corpus deliberately contains malformed and hostile files (decompression bombs, parser
> crashers), and some files may be real malware. Read [`../data/README.md`](../data/README.md) before
> downloading, and handle the files only in an isolated environment.

## Versions

- Tika: tika-app 4.3.0-SNAPSHOT (commit `6ef8f501b1`), config `../tika/tika-config.json`
  (default parsers plus PDF actions, OOXML deleted/moved-from text and macros; PDF inline images
  and incremental updates off), Tesseract 5.3.4.
- docling 2.153.0 with all docling-slim format extras, LibreOffice 24.2, Whisper + ffmpeg, CPU
  torch. Full environment: `pip-freeze.txt`.
- tika-eval-app 4.3.0-SNAPSHOT.

## Steps

```bash
export DOCS=/path/to/corpus TIKA_APP=/path/to/tika-app.jar EVAL_CP=/path/to/tika-eval-app.jar
# 1. Tika
../tika/run-tika.sh ../data/sample20k.txt out/tika
# 2. extension hints for docling: Tika's MIME for files with no extension
python ../tika/tika_mime_hints.py --tika-extracts out/tika --file-list ../data/sample20k.txt > hints.tsv
# 3. docling (supervised workers, 600 s timeout, 6 GB cap, crash ledger, Tika-format JSON)
./run-docling.sh ../data/sample20k.txt out/docling --mime-hints hints.tsv
# 4. Tika with embedded content (minus macros) folded into the container record
python ../tika/tika_concat.py --input-root out/tika --output-root out/tika-concat
# 5. Compare, then query the H2 databases with sql/*.sql
./compare.sh tika-vs-docling out/tika out/docling -n 8
./compare.sh tikaconcat-vs-docling out/tika-concat out/docling -n 8
```

`relabel_docling.py` fixes file-type labels in output from an older version of the wrapper;
the current wrapper writes them correctly.

`analysis/` holds the per-type coverage, embedded-content, email, timing and PDF-table scripts used
for the report; each documents its arguments in its docstring.

H2 databases are opened read-only, so the SQL uses CTEs rather than temp tables:

```bash
java -cp h2-*.jar org.h2.tools.Shell -url "jdbc:h2:$PWD/tika-vs-docling;IFEXISTS=TRUE;ACCESS_MODE_DATA=r" \
  -user "" -password "" -sql "$(cat sql/headline_uniq.sql)"
```
