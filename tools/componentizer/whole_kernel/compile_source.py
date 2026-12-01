"""Build configured source through the shared upstream compiler pipeline.

This produces compiler inputs for AOT export, without measuring image coverage
or assigning a tier. The production verifier/JIT loader decides those later.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from contextlib import ExitStack
import csv
import json
from itertools import islice
import os
from pathlib import Path
from queue import Queue, Full
import subprocess
import shutil
import sys
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from tools import toolchain
from runtime.link.pipeline import PipelineBug
from runtime.link.image import pack_object


def compile_source(source, compiler, native, output, jobs=None, reemit_codegen=False,
                   extract_options=()):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'eval/whole_image'))
    import run as runner
    sources = [source] if isinstance(source, (str, Path)) else source
    sources = [Path(path).resolve() for path in sources]
    compiler, output = map(lambda p: Path(p).resolve(), (compiler, output))
    output.mkdir(parents=True, exist_ok=True)
    manifest = output/'compilation.json'
    previous = json.loads(manifest.read_text()) if reemit_codegen and manifest.is_file() else None
    jobs = jobs or len(os.sched_getaffinity(0))
    runner.BPF_CPU = 'v4'
    runner.FROZEN_STAGES = None
    # Each rung supplies its own layouts. A compiler directory can be reused
    # across rungs; its earlier vmlinux alias must not select old BTF.
    runner.KERNEL_BUILD = output/'native-image'
    runner.KERNEL_BUILD.mkdir(exist_ok=True)
    target = runner.KERNEL_BUILD/'vmlinux'
    target.unlink(missing_ok=True)
    target.symlink_to(Path(native).resolve())
    def units():
        # Stream each extracted unit into its durable worker input.
        extracted_root = None
        extraction_failure = None
        for index, source in enumerate(sources):
            if extracted_root is None:
                extracted_root = output/'extracted'
                extracted_root.mkdir(exist_ok=True)
            extracted = extracted_root if len(sources) == 1 else extracted_root/str(index)
            command = [str(compiler/'units'), '--input', str(source), '--out', str(extracted),
                       '--native-pointer-results', *extract_options]
            log = output/('extract.log' if len(sources) == 1 else f'extract-{index}.log')
            ready_units = Queue(maxsize=jobs)
            cancelled = threading.Event()
            readers, reader_lock = set(), threading.Lock()
            def publish(item):
                while not cancelled.is_set():
                    try:
                        ready_units.put(item, timeout=.1)
                        return
                    except Full:
                        pass
            def extract(shard):
                argv = [*command, '--shard', str(shard), '--shards', str(jobs)]
                try:
                    with reader_lock:
                        stream.write(json.dumps(dict(argv=argv))+'\n')
                        stream.flush()
                    with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=stream,
                            text=True, env=runner.environment()) as process:
                        with reader_lock:
                            readers.add(process)
                            if cancelled.is_set():
                                process.kill()
                        try:
                            with process.stdout, ExitStack() as resources:
                                table = None
                                for ready in process.stdout:
                                    if cancelled.is_set():
                                        break
                                    with reader_lock:
                                        stream.write(ready)
                                        stream.flush()
                                    if table is None:
                                        # The producer renames its pending manifest when it finishes, which can
                                        # precede this first read.
                                        try:
                                            handle = (extracted/f'functions-{shard}.tsv.pending').open()
                                        except FileNotFoundError:
                                            handle = (extracted/f'functions-{shard}.tsv').open()
                                        table = csv.DictReader(resources.enter_context(handle), delimiter='\t')
                                    publish(next(table))
                            code = process.wait()
                            return subprocess.CalledProcessError(code, argv) if code else None
                        finally:
                            with reader_lock:
                                readers.discard(process)
                            if process.poll() is None:
                                process.kill()
                finally:
                    publish(None)
            # Each existing reader selects disjoint inventory IDs. Its
            # flushed row/closed bitcode streams into the same bounded
            # compiler window; units and extraction keys stay unchanged.
            with log.open('w') as stream, ThreadPoolExecutor(max_workers=jobs) as extractors:
                futures = [extractors.submit(extract, shard) for shard in range(jobs)]
                try:
                    finished_readers = 0
                    while finished_readers < jobs:
                        row = ready_units.get()
                        if row is None:
                            finished_readers += 1
                            continue
                        original = extracted/(row['id']+'.bc')
                        data = original.read_bytes()
                        if len(sources) != 1:
                            row['id'] = f'{index}_{row["id"]}'
                        row['input'] = output/row['id']/'source.bc'
                        row['input'].parent.mkdir(parents=True, exist_ok=True)
                        row['input'].write_bytes(data)
                        yield row
                    for future in futures:
                        failure = future.result()
                        if failure is not None and extraction_failure is None:
                            extraction_failure = failure
                finally:
                    cancelled.set()
                    with reader_lock:
                        for process in readers:
                            if process.poll() is None:
                                process.kill()
                if any(future.result() is not None for future in futures):
                    # Keep completed units and independent source modules,
                    # but never publish an interrupted extraction as whole.
                    continue
        if extraction_failure is not None:
            raise extraction_failure

    def compile_one(row):
        if reemit_codegen and 'stage' in row and row['stage'] not in ('compiled', 'codegen'):
            checkpoint.write((json.dumps(row)+'\n').encode())
            return row  # A backend retry cannot repair an earlier source failure.
        folder = output/row['id']
        folder.mkdir(exist_ok=True)
        planned = runner.stages(compiler, folder/'source.bc', folder)
        if reemit_codegen and row.get('stage') in ('compiled', 'codegen') and (
                previous is not None or (folder/'lowered.bc').is_file()):
            # Reuse the actual input of every completed backend attempt. This
            # is the same terminal stage, without replaying source extraction
            # or earlier LLVM transformations after a backend-only repair.
            source = folder/'lowered.bc'
            if not source.exists():
                shutil.copy2(runner.final_lowered_unit(folder, planned), source)
            stamp = str(time.time_ns())
            for name in ('codegen.gz', 'codegen.pipeline-bug.json'):
                log = folder/'logs'/name
                if log.exists():
                    log.rename(log.with_name('before-'+stamp+'-'+name))
            planned = []
        else:
            source = folder/'source.bc'
        try:
            stage, message, obj = runner.lower(compiler, source, folder, folder/'logs', planned, combine=True)
        except PipelineBug as error:
            stage, message, obj = str(error).split(':', 1)[0], str(error), None
        if obj is not None and (planned or reemit_codegen):
            pack_object(obj, obj, compress=False)
        if planned and stage in ('compiled', 'codegen'):
            lowered = runner.final_lowered_unit(folder, planned)
            shutil.copy2(lowered, folder/'lowered.bc')
        result = dict(id=row['id'], function=row['function'], stage=stage,
                      object=str(obj) if obj else '', error=message)
        checkpoint.write((json.dumps(result)+'\n').encode())
        return result

    def one(row):
        return compile_one(row)

    records = {}
    # Keep actual completed outcomes when a controller is interrupted. The
    # final manifest remains absent until every input has been attempted.
    complete = False
    started = time.monotonic()
    peak_rss = 0
    finished = threading.Event()
    def observe_memory():
        nonlocal peak_rss
        while True:
            final = finished.is_set()
            pending, seen, rss = [os.getpid()], set(), 0
            while pending:
                pid = pending.pop()
                if pid in seen:
                    continue
                seen.add(pid)
                try:
                    proc = Path('/proc')/str(pid)
                    rss += int((proc/'statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')
                    for children in (proc/'task').glob('*/children'):
                        pending.extend(map(int, children.read_text().split()))
                except (FileNotFoundError, ProcessLookupError):
                    pass
            peak_rss = max(peak_rss, rss)
            temporary = output/'compilation-metrics.json.new'
            temporary.write_text(json.dumps(dict(
                wall_seconds=time.monotonic()-started, peak_job_rss_bytes=peak_rss,
                memory_sample_seconds=1, workers=jobs, complete=complete), indent=2)+'\n')
            temporary.replace(output/'compilation-metrics.json')
            if final:
                break
            finished.wait(1)
    observer = threading.Thread(target=observe_memory, daemon=True)
    observer.start()
    try:
        with (output/'compilation.partial.jsonl').open('wb', buffering=0) as checkpoint:
            with ThreadPoolExecutor(max_workers=jobs) as pool, ExitStack() as resources:
                inputs = iter(previous) if previous is not None else units()
                if previous is None:
                    resources.callback(inputs.close)
                rows = enumerate(inputs)
                pending = {pool.submit(one, row): index
                           for index, row in islice(rows, jobs)}
                while pending:
                    completed, _ = wait(pending, return_when=FIRST_COMPLETED)
                    for future in completed:
                        records[pending.pop(future)] = future.result()
                        # Consume another unit only after a worker completes.
                        # Extraction and queued work share the worker window.
                        for index, row in islice(rows, 1):
                            pending[pool.submit(one, row)] = index
        complete = True
    finally:
        finished.set()
        observer.join()

    records = [records[index] for index in sorted(records)]
    if previous is None:
        records.sort(key=lambda row: tuple(map(int, row['id'].split('_'))))
    temporary = output/'compilation.json.new'
    temporary.write_text(json.dumps(records, indent=2)+'\n')
    temporary.replace(output/'compilation.json')
    return records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('compiler', 'native'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True,
                        help='durable compilation directory under /workspaces, reused by preparation and retries')
    parser.add_argument('--source', type=Path, action='append', required=True,
                        help='configured compiler module; repeat for non-LTO C inputs')
    parser.add_argument('--jobs', type=int, help='compiler processes (default: available CPUs)')
    parser.add_argument('--reemit-codegen', action='store_true',
                        help='rerun every completed backend attempt on its retained lowered input')
    args = parser.parse_args(argv)
    compile_source(args.source, args.compiler, args.native, args.output, args.jobs,
                   args.reemit_codegen)


if __name__ == '__main__':
    main()
