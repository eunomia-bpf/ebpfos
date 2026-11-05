"""Compare cold Source recipes on a bounded selection of real configured units."""
import argparse
from collections import defaultdict
import json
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
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    popen, lower, invoke = subprocess.Popen, runner.lower, runner.invoke
    pack = source_module.pack_object

    def selected(command, *a, **kw):
        if str(command[0]) == str(args.compiler.resolve()/'units'):
            selection = (['--select='+args.select] if args.select else
                         ['--start='+str(args.start), '--count='+str(args.count)])
            command = [*command, *selection]
        return popen(command, *a, **kw)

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
        with patch.object(subprocess, 'Popen', selected), patch.object(
                runner, 'lower', lowering), patch.object(runner, 'invoke', timed), patch.object(
                source_module, 'pack_object', packing):
            records[variant] = compile_source(args.source, args.compiler, args.native,
                folder, args.jobs, cache=folder/'cache',
                unit_source_root=args.unit_source_root if variant == 'combined' else None)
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


if __name__ == '__main__':
    main()
