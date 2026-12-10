# extraction-bakeoff

Comparisons of text-extraction tools against Apache Tika, scored with
[tika-eval](https://tika.apache.org/) on a shared random sample of the Tika regression corpus.

| Bakeoff | Date | Directory |
| --- | --- | --- |
| Tika vs docling | Dec 2026 | [docling/](docling/), [report](docling/report.md) |

Layout:

- `data/` – the file lists that define each sample (no documents; see [data/README.md](data/README.md))
- `tika/` – the Tika side: batch config, run script, extract post-processing
- `docling/` – the docling wrapper, run scripts, SQL and analysis for that bakeoff

Scripts are Apache-2.0 licensed (see `LICENSE`). The corpus files are not in this repo.
