"""Build configured source through the shared upstream compiler pipeline.

This produces compiler inputs for AOT export, without measuring image coverage
or assigning a tier. The production verifier/JIT loader decides those later.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from contextlib import ExitStack, nullcontext
import csv
import json
from itertools import islice
import os
from pathlib import Path
from queue import Queue, Full
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from tools import toolchain
from runtime.link.pipeline import PipelineBug
from runtime.link.image import pack_object


def compile_source(source, compiler, native, output, jobs=None, reemit_codegen=False,
                   cache=None, unit_source_root=toolchain.ROOT, extract_options=()):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'eval/whole_image'))
    import run as runner
    sources = [source] if isinstance(source, (str, Path)) else source
    sources = [Path(path).resolve() for path in sources]
    compiler, output = map(lambda p: Path(p).resolve(), (compiler, output))
    output.mkdir(parents=True, exist_ok=True)
    manifest = output/'compilation.json'
    previous = json.loads(manifest.read_text()) if reemit_codegen and manifest.is_file() else None
    partial = output/'compilation.partial.jsonl'
    completed_rows = ({row['id']: row for row in map(json.loads, partial.read_text().splitlines())}
                      if reemit_codegen and previous is None and partial.is_file() else {})
    (output/'compilation.json').unlink(missing_ok=True)
    from cache import Cache, InvalidBlob, key
    shared_units = unit_source_root is not None
    if shared_units:
        from tools.eval.whole_image.source_cache import SourceCache
        cache = SourceCache(output, unit_source_root, compiler=compiler, native=native)
    else:
        cache = Cache(cache or '/var/tmp/ebpfos-source-cache', output)
    # Each command keys its actual IR, pass/backend binaries and options.
    # Include dynamically linked LLVM as part of the compiler build too.
    if not shared_units:
        llvm = toolchain.path('libLLVM.so')
        cache.context = dict(llvm=cache.file(llvm))
    # The shared unit-result cache owns final IR/objects and logs. Retaining
    # every opt intermediate would multiply the image's storage footprint.
    cache.command_outputs = shared_units
    cache.retained_commands = {'lower/codegen'}
    # Consumers read code, symbols, BTF and stack records; DWARF stays in the
    # source bitcode. Strip before the record stores the object, so a hit and a
    # fresh build restore the same bytes instead of retaining both copies.
    cache.output_transforms = {'lower/codegen': lambda path: pack_object(path, path, compress=False)}
    runner.CACHE = cache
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
    from compile_results import CompileResults
    outcomes = (CompileResults(runner, compiler, identify=cache.identify if shared_units else None,
        checkpoint=runner.stages(compiler, None, None)[-1][0] if shared_units else 'memory-lowering') if previous is None and
                runner.stages(compiler, None, None) else None)
    def units():
        # Read cached units without starting another whole-image extractor.
        # A cache miss streams scratch units into durable worker inputs.
        extracted_root = None
        extraction_failure = None
        for index, source in enumerate(sources):
            source_hash = cache.file(source)
            reader_hash = cache.identify(compiler/'units') if shared_units else cache.file(compiler/'units')
            identity = key(dict(kind='source-function-units', input=source_hash,
                                reader=reader_hash, context=cache.context,
                                input_name=None if shared_units else str(source), options=['--native-pointer-results', *extract_options]))
            # Readers share the same extraction key as well as unit results.
            with cache.keyed_lock(identity) if shared_units else nullcontext():
                saved = cache.read(identity)
                restored_ids = set()
                if saved is not None:
                    record, _ = saved
                    for item in record['rows']:
                        row = dict(item)
                        original_id = row['id']
                        if len(sources) != 1:
                            row['id'] = f'{index}_{original_id}'
                        row['input'] = output/row['id']/'source.bc'
                        try:
                            data = cache.read_blob(record['units'][original_id])
                        except (InvalidBlob, FileNotFoundError):
                            cache.count('source_extraction_invalid', False)
                            break
                        cache.atomic(row['input'], lambda temporary: temporary.write_bytes(data))
                        restored_ids.add(original_id)
                        cache.count('source_unit', True)
                        yield row
                    else:
                        cache.count('source_extraction', True)
                        continue
                cache.count('source_extraction', False)
                if extracted_root is None:
                    extracted_root = Path(tempfile.mkdtemp(
                        prefix='compiler-source-', dir=os.environ.get('TMPDIR', '/var/tmp')))
                extracted = extracted_root if len(sources) == 1 else extracted_root/str(index)
                snapshot, unit_hashes = [], {}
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
                                            table = csv.DictReader(resources.enter_context(
                                                (extracted/f'functions-{shard}.tsv').open()), delimiter='\t')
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
                            snapshot.append(dict(row))
                            original = extracted/(row['id']+'.bc')
                            data = original.read_bytes()
                            unit_hashes[row['id']] = cache.blob(data)
                            cache.count('source_unit', False)
                            original.unlink(missing_ok=True)
                            if row['id'] in restored_ids:
                                continue
                            if len(sources) != 1:
                                row['id'] = f'{index}_{row["id"]}'
                            row['input'] = output/row['id']/'source.bc'
                            cache.atomic(row['input'], lambda temporary: temporary.write_bytes(data))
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
                snapshot.sort(key=lambda row: int(row['id']))
                # Publish only a complete split made from these actual inputs.
                # A failed/interrupted extractor cannot stand in for later units.
                if cache.file(source) == source_hash and (cache.identify(compiler/'units') if shared_units else cache.file(compiler/'units')) == reader_hash:
                    cache.put(identity, dict(kind='source-function-units', rows=snapshot,
                              units=unit_hashes, origin=str(output)), {})
        if extraction_failure is not None:
            raise extraction_failure

    def compile_one(row):
        saved = completed_rows.get(row['id'])
        if saved is not None and saved['function'] == row['function'] and outcomes is not None:
            # Reuse the existing source/pass identity, excluding only the
            # backend being repaired. IDs/names alone do not bind old IR.
            identity = outcomes.identity(cache.file(row['input']), outcomes.prefixes[-2])
            if saved.get('lowering_cache_key') == identity:
                row = saved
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
                runner.final_lowered_unit(folder, planned).replace(source)
            stamp = str(time.time_ns())
            for name in ('codegen.gz', 'codegen.pipeline-bug.json'):
                log = folder/'logs'/name
                if log.exists():
                    log.rename(log.with_name('before-'+stamp+'-'+name))
            planned = []
        else:
            source = folder/'source.bc'
        restored = False
        input_hash = cache.file(folder/'source.bc') if planned else None
        try:
            cached = None
            if planned and outcomes is not None:
                try:
                    cached = outcomes.restore(input_hash, row['id'], row['function'], output,
                        raw_outputs=dict(object=folder/'program.o', unit=folder/'lowered.bc'),
                        logdir=folder/'logs')
                except PipelineBug:
                    restored = True
                    raise
            if cached is not None:
                restored = True
                stage, message = cached['compiler_stage'], cached['compiler_message']
                obj = folder/'program.o' if cached['compiled'] else None
            else:
                remaining = planned
                if shared_units and outcomes is not None:
                    prefix = outcomes.resume(input_hash, folder, folder/'logs')
                    if prefix is not None:
                        source, remaining = prefix
                        cache.materialize(source)
                stage, message, obj = runner.lower(compiler, source, folder, folder/'logs', remaining, combine=not shared_units)
        except PipelineBug as error:
            # Retain an actual compiler failure without cancelling unrelated
            # definitions or turning this preparation bug into a native tier.
            stage, message, obj = str(error).split(':', 1)[0], str(error), None
        # The codegen record strips DWARF while it stores, so a fresh build
        # and a cache hit hand consumers the same single object file.
        if planned and not restored and stage in ('compiled', 'codegen'):
            lowered = runner.final_lowered_unit(folder, planned)
            lowered.replace(folder/'lowered.bc')
        if planned and outcomes is not None and not restored:
            saved = dict(id=row['id'], function=row['function'], compiled=bool(obj),
                compiler_stage=stage, compiler_message=message, instructions=None,
                admitted=False, verification='pending', shared_state_external=True,
                input_ir_hash=input_hash)
            unit = folder/'lowered.bc'
            outcomes.save(saved, (obj if shared_units else obj.read_bytes()) if obj else None,
                (unit if shared_units else unit.read_bytes()) if stage in ('compiled', 'codegen') and unit.is_file() else None,
                {path.name:path.read_bytes() for path in (folder/'logs').glob('*.gz')},
                from_files=shared_units)
        # Keep source, the final compiler input, logs and the actual backend
        # object. On failure also retain the input of the failing stage.
        names = [name for name, _, _ in planned]
        keep = names[-1] if stage == 'codegen' and names else (
            names[names.index(stage)-1] if stage in names and names.index(stage) else None)
        for name in names:
            if name != keep:
                (folder/(name+'.bc')).unlink(missing_ok=True)
        result = dict(id=row['id'], function=row['function'], stage=stage,
                      object=str(obj) if obj else '', error=message)
        if outcomes is not None and planned:
            result['lowering_cache_key'] = outcomes.identity(input_hash, outcomes.prefixes[-2])
        elif 'lowering_cache_key' in row:
            result['lowering_cache_key'] = row['lowering_cache_key']
        # One raw write keeps each completed record intact while the input
        # iterator is still extracting later units. No shared text buffer.
        checkpoint.write((json.dumps(result)+'\n').encode())
        return result

    def one(row):
        if shared_units and outcomes is not None:
            with cache.unit_lock(cache.file(row['input']), outcomes.prefixes[-1]):
                return compile_one(row)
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
        cache.close(complete=complete)
        runner.CACHE = None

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
    parser.add_argument('--cache', type=Path, default=os.environ.get('EBPFOS_SOURCE_CACHE'),
                        help='shared content cache (default: EBPFOS_SOURCE_CACHE or /var/tmp/ebpfos-source-cache)')
    parser.add_argument('--unit-source-root', type=Path, default=toolchain.ROOT,
                        help='compiler sources for shared unit identities (default: this source tree)')
    parser.add_argument('--reemit-codegen', action='store_true',
                        help='rerun every completed backend attempt on its retained lowered input')
    args = parser.parse_args(argv)
    compile_source(args.source, args.compiler, args.native, args.output, args.jobs,
                   args.reemit_codegen, args.cache, args.unit_source_root)


if __name__ == '__main__':
    main()
