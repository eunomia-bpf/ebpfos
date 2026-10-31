"""Build configured source through the shared upstream compiler pipeline.

This produces compiler inputs for AOT export, without measuring image coverage
or assigning a tier. The production verifier/JIT loader decides those later.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack
import csv
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from tools.kvm_guest import wait_for_guest_memory
from runtime.link.pipeline import PipelineBug


def compile_source(source, compiler, native, output, jobs=None, reemit_codegen=False,
                   resume_extracted=None, cache=None):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'eval/whole_image'))
    import run as runner
    sources = [source] if isinstance(source, (str, Path)) else source
    sources = [Path(path).resolve() for path in sources]
    compiler, output = map(lambda p: Path(p).resolve(), (compiler, output))
    output.mkdir(parents=True, exist_ok=True)
    previous = json.loads((output/'compilation.json').read_text()) if reemit_codegen else None
    (output/'compilation.json').unlink(missing_ok=True)
    from cache import Cache
    cache = Cache(cache or os.environ.get('EBPFOS_SOURCE_CACHE',
                                         '/var/tmp/ebpfos-source-cache'), output)
    # Each command keys its actual IR, pass/backend binaries and options.
    # Include dynamically linked LLVM as part of the compiler build too.
    llvm = Path(subprocess.check_output(['llvm-config-18', '--libdir'],
                                       text=True).strip())/'libLLVM.so'
    cache.context = dict(llvm=cache.file(llvm))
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
    def units():
        if resume_extracted:
            # Resume the retained inputs of this fixed compiler/native/source
            # cohort. Completed lowering inputs still reach the backend again.
            extracted_root = Path(resume_extracted).resolve()
            for index, source in enumerate(sources):
                extracted = extracted_root if len(sources) == 1 else extracted_root/str(index)
                with (extracted/'functions-0.tsv').open() as stream:
                    for row in csv.DictReader(stream, delimiter='\t'):
                        row['input'] = extracted/(row['id']+'.bc')
                        if len(sources) != 1:
                            row['id'] = f'{index}_{row["id"]}'
                        yield row
            return
        # The canonical configured modules stay with the image inputs. Their
        # per-function copies are regenerable scratch, not another workspace
        # copy of the whole source set. A fresh directory preserves inputs
        # referenced by a previous preparation when this producer is rerun.
        extracted_root = Path(tempfile.mkdtemp(
            prefix='compiler-source-', dir=os.environ.get('TMPDIR', '/var/tmp')))
        for index, source in enumerate(sources):
            extracted = extracted_root if len(sources) == 1 else extracted_root/str(index)
            command = [str(compiler/'units'), '--input', str(source), '--out', str(extracted),
                       '--native-pointer-results']
            log = output/('extract.log' if len(sources) == 1 else f'extract-{index}.log')
            with log.open('w') as stream, ExitStack() as resources:
                stream.write(json.dumps(dict(argv=command))+'\n')
                stream.flush()
                process = resources.enter_context(subprocess.Popen(
                    command, stdout=subprocess.PIPE, stderr=stream, text=True))
                resources.enter_context(process.stdout)
                manifest = None
                # The shared extractor flushes a manifest row, closes its
                # bitcode output, then announces that unit on stdout. Compile
                # it immediately with the existing worker pool, rather than
                # postponing every compiler result until extraction finishes.
                for ready in process.stdout:
                    stream.write(ready)
                    stream.flush()
                    if manifest is None:
                        manifest = csv.DictReader(resources.enter_context(
                            (extracted/'functions-0.tsv').open()), delimiter='\t')
                    row = next(manifest)
                    row['input'] = extracted/(row['id']+'.bc')
                    if len(sources) != 1:
                        row['id'] = f'{index}_{row["id"]}'
                    yield row
                code = process.wait()
                if code:
                    raise subprocess.CalledProcessError(code, command)

    wait_for_guest_memory('AOT source class')
    def one(row):
        if reemit_codegen and row['stage'] not in ('compiled', 'codegen'):
            checkpoint.write((json.dumps(row)+'\n').encode())
            return row  # A backend retry cannot repair an earlier source failure.
        folder = output/row['id']
        folder.mkdir(exist_ok=True)
        planned = runner.stages(compiler, folder/'source.bc', folder)
        if reemit_codegen or (resume_extracted and (folder/'lowered.bc').is_file()):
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
            # The requested output is the durable workspace input for later
            # preparation/retries. Scratch extraction may be collected at any
            # time after compilation: retain bytes here, never a scratch link.
            # Atomic replacement also preserves earlier hard-linked snapshots.
            source = folder/'source.bc'
            cache.atomic(source, lambda temporary: shutil.copyfile(row['input'], temporary))
        try:
            stage, message, obj = runner.lower(compiler, source, folder, folder/'logs', planned)
        except PipelineBug as error:
            # Retain an actual compiler failure without cancelling unrelated
            # definitions or turning this preparation bug into a native tier.
            stage, message, obj = str(error).split(':', 1)[0], str(error), None
        if planned and stage in ('compiled', 'codegen'):
            lowered = runner.final_lowered_unit(folder, planned)
            lowered.replace(folder/'lowered.bc')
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
        # One raw write keeps each completed record intact while the input
        # iterator is still extracting later units. No shared text buffer.
        checkpoint.write((json.dumps(result)+'\n').encode())
        return result

    records = {}
    # Keep actual completed outcomes when a controller is interrupted. The
    # final manifest remains absent until every input has been attempted.
    complete = False
    started = time.monotonic()
    peak_rss = 0
    finished = threading.Event()
    def observe_memory():
        nonlocal peak_rss
        while not finished.is_set():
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
            finished.wait(1)
    observer = threading.Thread(target=observe_memory, daemon=True)
    observer.start()
    try:
        with (output/'compilation.partial.jsonl').open('wb', buffering=0) as checkpoint:
            with ThreadPoolExecutor(max_workers=jobs) as pool:
                pending = {pool.submit(one, row): index for index, row in enumerate(
                    previous if reemit_codegen else units())}
                for completed in as_completed(pending):
                    row = completed.result()
                    records[pending[completed]] = row
        complete = True
    finally:
        finished.set()
        observer.join()
        (output/'compilation-metrics.json').write_text(json.dumps(dict(
            wall_seconds=time.monotonic()-started, peak_job_rss_bytes=peak_rss,
            memory_sample_seconds=1, workers=jobs, complete=complete), indent=2)+'\n')
        cache.close(complete=complete)
        runner.CACHE = None

    records = [records[index] for index in sorted(records)]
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
    parser.add_argument('--cache', type=Path,
                        help='shared content cache (default: EBPFOS_SOURCE_CACHE or /var/tmp/ebpfos-source-cache)')
    parser.add_argument('--reemit-codegen', action='store_true',
                        help='rerun every completed backend attempt on its retained lowered input')
    parser.add_argument('--resume-extracted', type=Path,
                        help='continue retained units of the same fixed source/native/compiler cohort; rerun completed backend inputs and lower unfinished units')
    args = parser.parse_args(argv)
    compile_source(args.source, args.compiler, args.native, args.output, args.jobs,
                   args.reemit_codegen, args.resume_extracted, args.cache)


if __name__ == '__main__':
    main()
