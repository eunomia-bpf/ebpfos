"""Compare cold Source recipes on a bounded selection of real configured units."""
import argparse
from collections import defaultdict
import json
import gzip
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
import tools.componentizer.whole_kernel.compile_source as source_module
from tools.componentizer.whole_kernel.compile_source import compile_source
import run as runner



def btf_stages(args):
    args.output.mkdir(parents=True, exist_ok=True)
    runner.CACHE, runner.BPF_CPU = None, 'v4'
    runner.KERNEL_BUILD = args.output/'native'
    runner.KERNEL_BUILD.mkdir(exist_ok=True)
    image = runner.KERNEL_BUILD/'vmlinux'
    if not image.exists(): image.symlink_to(args.native.resolve())
    selected = [str(i) for i in range(args.start, args.start+args.count)]
    planned = runner.stages(args.compiler, None, None)
    before = json.loads((args.baseline/'stages.json').read_text()) if args.baseline else None

    def unit(index):
        work = args.output/index
        work.mkdir(exist_ok=True)
        current = args.source/index/'source.bc'
        rows = []
        for stage, plugins, passes in planned:
            measured = stage in ('kernel-globals', 'types')
            if before and not args.full_btf_pipeline:
                if not measured: continue
                current = work/'input.bc'
                with gzip.open(args.baseline/index/(stage+'-input.bc.gz'), 'rb') as stream:
                    current.write_bytes(stream.read())
            output = work/(stage+'.bc')
            if measured:
                with gzip.open(work/(stage+'-input.bc.gz'), 'wb') as stream:
                    stream.write(current.read_bytes())
            command = ['opt-18', *['-load-pass-plugin='+str(args.compiler/(p+'.so')) for p in plugins],
                       '-passes='+passes, str(current), '-o', str(output)]
            if measured and int(index)<args.start+12:
                command += ['-time-trace', '-time-trace-granularity=0',
                            '-time-trace-file='+str(work/(stage+'-trace.json'))]
            started = time.monotonic()
            result = subprocess.run(command, env=runner.lowering_environment(args.compiler, passes),
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            seconds = time.monotonic()-started
            (work/(stage+'.log.gz')).write_bytes(gzip.compress(result.stdout))
            row = dict(stage=stage, seconds=seconds, returncode=result.returncode)
            if measured and output.exists():
                raw = output.read_bytes()
                with gzip.open(work/(stage+'-output.bc.gz'), 'wb') as stream: stream.write(raw)
                if before:
                    with gzip.open(args.baseline/index/(stage+'-output.bc.gz'), 'rb') as stream:
                        row['byte_equal'] = stream.read()==raw
                    row['diagnostic_equal'] = gzip.decompress(
                        (args.baseline/index/(stage+'.log.gz')).read_bytes())==result.stdout
            if measured: rows.append(row)
            if result.returncode:
                return dict(id=index, failed_stage=stage, stages=rows)
            if current.parent==work: current.unlink(missing_ok=True)
            current = output
        logs = work/'logs'
        logs.mkdir(exist_ok=True)
        rc, text = runner.emit_unit('lower/codegen', args.compiler, current, work/'program.o',
                                   logs/'codegen.gz')
        record = dict(id=index, failed_stage='codegen' if rc else '', stages=rows)
        if before and not rc:
            record['object_equal'] = (work/'program.o').read_bytes()==(
                args.baseline/index/'program.o').read_bytes()
        if current.parent==work: current.unlink(missing_ok=True)
        return record

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(unit, selected))
    report = dict(wall_seconds=time.monotonic()-started, workers=args.jobs,
                  compiler=str(args.compiler), native=str(args.native),
                  rows=rows)
    (args.output/'stages.json').write_text(json.dumps(report, indent=2)+chr(10))
    print(json.dumps(dict(wall_seconds=report['wall_seconds'], units=len(rows),
        failed=[(r['id'],r['failed_stage']) for r in rows if r['failed_stage']],
        stage_seconds={s:sum(x['seconds'] for r in rows for x in r['stages'] if x['stage']==s)
                       for s in ('kernel-globals','types')},
        differences=[r['id'] for r in rows if r.get('object_equal') is False or any(
            x.get('byte_equal') is False or x.get('diagnostic_equal') is False for x in r['stages'])])), flush=True)
    assert not any(r['failed_stage'] or r.get('object_equal') is False or any(
        x.get('byte_equal') is False or x.get('diagnostic_equal') is False for x in r['stages']) for r in rows)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'compiler', 'native', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--count', type=int, default=256)
    parser.add_argument('--start', type=int, default=0)
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--unit-source-root', type=Path, help='compare the opt-in shared unit cache')
    parser.add_argument('--baseline', type=Path, help='retain an already measured separate-path run')
    parser.add_argument('--select', help='comma-separated real unit IDs for a focused replay')
    parser.add_argument('--full-btf-pipeline', action='store_true', help='compare after replaying the complete unit pipeline')
    parser.add_argument('--btf-stages', action='store_true', help='retain and compare each BTF stage')
    args = parser.parse_args()
    if args.btf_stages:
        return btf_stages(args)
    args.output.mkdir(parents=True, exist_ok=True)
    popen, lower, invoke = subprocess.Popen, runner.lower, runner.invoke
    pack = source_module.pack_object

    selection = (['--select='+args.select] if args.select else
                 ['--start='+str(args.start), '--count='+str(args.count)])

    records, metrics = {}, {}
    folders = {variant: args.output/variant for variant in ('separate', 'combined')}
    if args.baseline:
        folders['separate'] = args.baseline.resolve()
    for variant in ('separate', 'combined'):
        folder = folders[variant]
        if variant == 'separate' and args.baseline:
            records[variant] = json.loads((folder/'compilation.json').read_text())
            if args.select:
                selected_ids = set(args.select.split(','))
                records[variant] = [row for row in records[variant] if row['id'] in selected_ids]
            metrics[variant] = json.loads((folder/'compilation-metrics.json').read_text())
            continue
        seconds = defaultdict(float)
        lock = threading.Lock()

        def timed(command, *a, **kw):
            started = time.monotonic()
            try:
                return invoke(command, *a, **kw)
            finally:
                kind = Path(str(command[0])).name
                if kind == 'opt-18':
                    kind = next(str(arg) for arg in command if str(arg).startswith('-passes='))
                with lock:
                    seconds[kind] += time.monotonic()-started

        def packing(*a, **kw):
            started = time.monotonic()
            try:
                return pack(*a, **kw)
            finally:
                with lock:
                    seconds['pack_object'] += time.monotonic()-started

        def lowering(*a, **kw):
            kw['combine'] = (variant == 'separate' if args.unit_source_root
                             else variant == 'combined')
            return lower(*a, **kw)

        # Selection is a diagnostic-only extractor option. Production Source
        # and its metrics, records, packaging and cold caches run unchanged.
        with patch.object(runner, 'lower', lowering), patch.object(runner, 'invoke', timed), patch.object(
                source_module, 'pack_object', packing):
            records[variant] = compile_source(args.source, args.compiler, args.native,
                folder, args.jobs, cache=folder/'cache',
                unit_source_root=args.unit_source_root if variant == 'combined' else None,
                extract_options=selection)
        metrics[variant] = json.loads((folder/'compilation-metrics.json').read_text())
        metrics[variant]['command_seconds'] = dict(seconds)
        # These are disposable diagnostic caches, never the shared store.
        if (folder/'cache').exists():
            shutil.rmtree(folder/'cache')

    comparisons = []
    for before, after in zip(records['separate'], records['combined'], strict=True):
        objects_equal = (Path(before['object']).read_bytes() == Path(after['object']).read_bytes()
                         if before['object'] and after['object'] else before['object'] == after['object'])
        def normalized(row, variant):
            return {key: (str(value).replace(str(folders[variant]), '$OUTPUT')
                          if isinstance(value, str) else value)
                    for key, value in row.items() if key not in ('object', 'lowering_cache_key')}
        comparisons.append(dict(id=before['id'], function=before['function'],
            stage_before=before['stage'], stage_after=after['stage'],
            object_equal=objects_equal, cache_key_equal=before.get('lowering_cache_key') ==
                after.get('lowering_cache_key'), record_equal=normalized(before, 'separate') ==
                                                        normalized(after, 'combined')))
    result = dict(metrics=metrics, comparisons=comparisons)
    (args.output/'comparison.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(units=len(comparisons),
        object_mismatches=sum(not row['object_equal'] for row in comparisons),
        record_mismatches=sum(not row['record_equal'] for row in comparisons),
        cache_key_changes=sum(not row['cache_key_equal'] for row in comparisons),
        metrics=metrics)), flush=True)

    if any(not row['object_equal'] or not row['record_equal'] for row in comparisons):
        raise SystemExit('Source object or record comparison failed')


if __name__ == '__main__':
    main()
