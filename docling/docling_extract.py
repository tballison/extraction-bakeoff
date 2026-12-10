#!/usr/bin/env python3
"""Run docling (default config) over a file list and write tika-eval-readable extracts.
Content is docling's markdown (compact tables unless --padded-tables).

Each input <relpath> yields <output-root>/<relpath>.json.gz: a one-element RMETA-style list
using Tika 4.x (tk:) keys. As with tika-pipes, TIMEOUT/OOM/crash get no extract, only a row in
<output-root>/.run-info/crashes-batch.jsonl, so tika-eval Compare (-pb) classifies them as CRASH.
"""
import argparse
import csv
import gzip
import json
import multiprocessing as mp
import os
import queue
import signal
import sys
import threading
import time
import traceback
from pathlib import Path

CONTENT = "tk:content"
EXCEPTION = "tk:exception:container-exception"
PARSE_MS = "tk:parse-time-millis"
STATUS = "docling:status"


def atomic_write(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def extract_path(out_root: Path, rel: str) -> Path:
    return out_root / (rel + ".json.gz")


def ledger_path(out_root: Path) -> Path:
    return out_root / ".run-info" / "crashes-batch.jsonl"


def write_extract(out_root: Path, rel: str, md: dict):
    atomic_write(extract_path(out_root, rel),
                 gzip.compress(json.dumps([md], ensure_ascii=False).encode("utf-8")))


def cpu_seconds():
    """user+sys of this process and its reaped children (soffice, ffmpeg)."""
    import resource
    s, c = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    return s.ru_utime + s.ru_stime + c.ru_utime + c.ru_stime


def load_mime_hints(path):
    """rel<TAB>mime, e.g. from Tika extracts; used only for files without an extension."""
    hints = {}
    if path:
        with open(path, encoding="utf-8") as f:
            for line in f:
                rel, _, mime = line.rstrip("\n").partition("\t")
                if mime:
                    hints[rel] = mime.split(";")[0].strip()
    return hints


def worker_main(conn, input_root, output_root, sidecar_root, threads, mime_hints_path,
                compact_tables):
    # own process group, so a kill also takes out docling's subprocesses (e.g. soffice)
    os.setsid()
    # setsid detaches us from the supervisor's signals; die with it anyway
    import ctypes
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGKILL)  # PR_SET_PDEATHSIG
    if os.getppid() == 1:
        os._exit(1)
    # must be set before torch is imported
    os.environ["OMP_NUM_THREADS"] = str(threads)
    os.environ["DOCLING_NUM_THREADS"] = str(threads)
    from io import BytesIO

    from docling.datamodel.base_models import (ConversionStatus, DocumentStream,
                                               FormatToExtensions, FormatToMimeType, InputFormat)
    from docling.document_converter import DocumentConverter
    from docling.exceptions import ConversionError

    # corpus files are often hash-named; docling partly keys on the extension
    mime_to_ext = {}
    for fmt, mimes in FormatToMimeType.items():
        for m in mimes:
            if FormatToExtensions.get(fmt):
                mime_to_ext.setdefault(m, FormatToExtensions[fmt][0])
    # Tika names docling's table lacks, or where the format's first extension is the wrong one
    mime_to_ext.update({
        "application/vnd.ms-outlook": "msg",
        "text/plain": "txt",
        "application/vnd.ms-word.document.macroenabled.12": "docm",
        "application/vnd.ms-word.template.macroenabled.12": "dotm",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.template": "dotx",
        "application/vnd.ms-excel.sheet.macroenabled.12": "xlsm",
        "application/vnd.ms-excel.template.macroenabled.12": "xltm",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.template": "xltx",
        "application/vnd.ms-powerpoint.presentation.macroenabled.12": "pptm",
        "application/vnd.ms-powerpoint.slideshow.macroenabled.12": "ppsm",
        "application/vnd.ms-powerpoint.template.macroenabled.12": "potm",
        "application/vnd.openxmlformats-officedocument.presentationml.slideshow": "ppsx",
        "application/vnd.openxmlformats-officedocument.presentationml.template": "potx",
        "audio/vnd.wave": "wav",
        "video/x-m4v": "mp4",
    })
    hints = load_mime_hints(mime_hints_path)

    def source_for(rel):
        path = in_root / rel
        ext = mime_to_ext.get(hints.get(rel, "")) if not path.suffix else None
        if ext is None:
            return path, None
        return DocumentStream(name=f"{path.name}.{ext}", stream=BytesIO(path.read_bytes())), ext

    def to_markdown(doc):
        # padded tables inflate length ~3x (and can hit tika-eval's 10M-char truncation)
        return doc.export_to_markdown(compact_tables=compact_tables)

    conv = DocumentConverter()
    try:
        # load PDF models up front so the first file's parse time isn't inflated
        conv.initialize_pipeline(InputFormat.PDF)
    except Exception:
        traceback.print_exc()
    conn.send("ready")

    in_root, out_root = Path(input_root), Path(output_root)
    sc_root = Path(sidecar_root) if sidecar_root else None
    while True:
        rel = conn.recv()
        if rel is None:
            return
        md = {}
        cpu0 = cpu_seconds()
        start = time.monotonic()
        try:
            src, ext_hint = source_for(rel)
            if ext_hint:
                md["docling:ext-hint"] = ext_hint
            try:
                res = conv.convert(src, raises_on_error=False)
            except ConversionError as e:
                if "multiple documents" not in str(e):
                    raise
                res = None
            if res is None:
                # archives: concatenate members, like tika-eval's CONCATENATE_CONTENT_INTO_FIRST
                src, _ = source_for(rel)
                results = list(conv.convert_all([src], raises_on_error=False))
                md[PARSE_MS] = str(int((time.monotonic() - start) * 1000))
                ok = [r for r in results if r.document is not None
                      and r.status != ConversionStatus.FAILURE]
                md[STATUS] = "SUCCESS" if len(ok) == len(results) else "PARTIAL_SUCCESS"
                md["docling:members"] = str(len(results))
                md[CONTENT] = "\n\n".join(to_markdown(r.document) for r in ok)
                md["docling:cpu-millis"] = str(int((cpu_seconds() - cpu0) * 1000))
                write_extract(out_root, rel, md)
                conn.send((md[STATUS], md[PARSE_MS], ""))
                continue
            md[PARSE_MS] = str(int((time.monotonic() - start) * 1000))
            fmt = getattr(res.input, "format", None)
            if fmt is None or res.status == ConversionStatus.SKIPPED:
                md[STATUS] = "UNSUPPORTED"
                md[EXCEPTION] = "docling-unsupported-format"
            else:
                md[STATUS] = res.status.name
                # docling has formats, not MIMEs: prefer the hint's MIME if this format accepts it
                hint = hints.get(rel, "").lower()
                md["Content-Type"] = (hint if hint in {m.lower() for m in FormatToMimeType[fmt]}
                                      else FormatToMimeType[fmt][0])
                md["docling:format"] = fmt.name
                if res.errors:
                    md["docling:errors"] = [str(e) for e in res.errors]
                if res.status == ConversionStatus.FAILURE:
                    md[EXCEPTION] = "docling-failure: " + "; ".join(str(e) for e in res.errors)
                if res.document is not None and res.status != ConversionStatus.FAILURE:
                    doc = res.document
                    md[CONTENT] = to_markdown(doc)
                    if doc.pages:
                        md["xmpTPg:NPages"] = str(len(doc.pages))
                    md["docling:tables"] = str(len(doc.tables))
                    if sc_root:
                        atomic_write(sc_root / (rel + ".docling.json.gz"),
                                     gzip.compress(json.dumps(doc.export_to_dict()).encode("utf-8")))
        except Exception as e:
            md.setdefault(PARSE_MS, str(int((time.monotonic() - start) * 1000)))
            md[STATUS] = "UNSUPPORTED" if "format not allowed" in str(e).lower() else "EXCEPTION"
            md[EXCEPTION] = traceback.format_exc()
        md["docling:cpu-millis"] = str(int((cpu_seconds() - cpu0) * 1000))
        write_extract(out_root, rel, md)
        conn.send((md[STATUS], md[PARSE_MS], md.get("xmpTPg:NPages", "")))


class Slot:
    """One supervisor thread driving one worker process, respawning it after timeouts/crashes."""

    def __init__(self, args, ctx, ledger):
        self.args, self.ctx, self.ledger, self.proc, self.conn = args, ctx, ledger, None, None

    def spawn(self):
        parent, child = self.ctx.Pipe()
        self.proc = self.ctx.Process(target=worker_main, daemon=True,
                                     args=(child, self.args.input_root, self.args.output_root,
                                           self.args.sidecar_root, self.args.threads_per_worker,
                                           self.args.mime_hints, not self.args.padded_tables))
        self.proc.start()
        child.close()
        self.conn = parent
        try:
            ok = self.conn.poll(self.args.startup_timeout) and self.conn.recv() == "ready"
        except EOFError:
            ok = False
        if not ok:
            self.kill()
            raise RuntimeError("docling worker failed to start")

    def kill(self):
        if self.proc is not None:
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.proc.join()
        self.proc = None

    def rss_mb(self):
        try:
            with open(f"/proc/{self.proc.pid}/status") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        return int(line.split()[1]) // 1024
        except OSError:
            pass
        return 0

    def run_one(self, rel):
        if self.proc is None or not self.proc.is_alive():
            self.spawn()
        start = time.monotonic()
        deadline = start + self.args.timeout
        self.conn.send(rel)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                status, msg = "TIMEOUT", f"docling-timeout: >{self.args.timeout}s"
                break
            try:
                if self.conn.poll(min(1.0, remaining)):
                    return self.conn.recv()
            except EOFError:
                self.proc.join(5)
                # -9 without our kill is usually the kernel OOM killer
                status = "UNSPECIFIED_CRASH"
                msg = f"docling-crash: worker died (exitcode={self.proc.exitcode})"
                break
            rss = self.rss_mb()
            if self.args.max_rss_mb and rss > self.args.max_rss_mb:
                status, msg = "OOM", f"docling-oom: worker rss {rss}MB > {self.args.max_rss_mb}MB"
                break
        self.kill()
        ms = str(int((time.monotonic() - start) * 1000))
        # stale extract from an earlier run would make Compare read this as a lost status
        extract_path(Path(self.args.output_root), rel).unlink(missing_ok=True)
        self.ledger({"id": rel, "status": status, "category": "PROCESS_CRASH", "message": msg})
        return status, ms, ""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input-root", required=True)
    p.add_argument("--file-list", required=True, help="one path per line, relative to --input-root")
    p.add_argument("--output-root", required=True, help="extracts for tika-eval")
    p.add_argument("--sidecar-root", help="optional: docling markdown + DoclingDocument json")
    p.add_argument("--workers", type=int, default=max(1, os.cpu_count() // 4))
    p.add_argument("--threads-per-worker", type=int, default=4, help="docling's default is 4")
    p.add_argument("--timeout", type=int, default=300, help="seconds per file")
    p.add_argument("--startup-timeout", type=int, default=600)
    p.add_argument("--max-rss-mb", type=int, default=8000, help="kill worker above this; 0 = no cap")
    p.add_argument("--log", default="docling-run.csv")
    p.add_argument("--padded-tables", action="store_true",
                   help="docling's default padded markdown tables instead of compact ones")
    p.add_argument("--mime-hints", help="optional rel<TAB>mime (e.g. from Tika); applied only to "
                                        "files with no extension")
    args = p.parse_args()

    out_root = Path(args.output_root)
    lp = ledger_path(out_root)
    lp.parent.mkdir(parents=True, exist_ok=True)
    crashed = set()
    if lp.exists():
        with open(lp, encoding="utf-8") as f:
            crashed = {json.loads(line)["id"] for line in f if line.strip()}
    todo = queue.Queue()
    n = 0
    with open(args.file_list, encoding="utf-8") as f:
        for line in f:
            rel = line.rstrip("\n")
            if rel and rel not in crashed and not extract_path(out_root, rel).exists():
                todo.put(rel)
                n += 1
    print(f"{n} files to process with {args.workers} workers", file=sys.stderr)

    ctx = mp.get_context("spawn")
    log_lock = threading.Lock()
    log_f = open(args.log, "a", newline="", encoding="utf-8")
    log = csv.writer(log_f)
    done = [0]
    t0 = time.monotonic()
    ledger_f = open(lp, "a", encoding="utf-8")

    def ledger(row):
        with log_lock:
            ledger_f.write(json.dumps(row) + "\n")
            ledger_f.flush()

    def drive():
        slot = Slot(args, ctx, ledger)
        try:
            while True:
                try:
                    rel = todo.get_nowait()
                except queue.Empty:
                    return
                try:
                    status, ms, pages = slot.run_one(rel)
                except RuntimeError as e:
                    # not the file's fault: leave it unwritten so a rerun picks it up
                    print(f"{e}; stopping this slot (unprocessed: {rel})", file=sys.stderr)
                    return
                with log_lock:
                    log.writerow([rel, status, ms, pages])
                    done[0] += 1
                    if done[0] % 100 == 0:
                        log_f.flush()
                        rate = done[0] / (time.monotonic() - t0)
                        print(f"{done[0]}/{n} {rate:.2f} files/s", file=sys.stderr)
        finally:
            if slot.proc is not None and slot.proc.is_alive():
                slot.conn.send(None)
                slot.proc.join(10)
                slot.kill()

    threads = [threading.Thread(target=drive) for _ in range(args.workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    log_f.close()
    ledger_f.close()


if __name__ == "__main__":
    main()
