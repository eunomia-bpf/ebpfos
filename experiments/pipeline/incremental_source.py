"""Compare real rung Native units before/after one tracked kernel edit."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from tools import toolchain
from tools.aot.rung import prepare_tools
from tools.eval.whole_image.source_cache import SourceCache


def extract(inputs, raw, output):
    native = json.loads((raw/'shared-native.json').read_text())
    work = Path(native['work'])
    environment = dict(os.environ, EBPFOS_NATIVE_BUILD_TREE=str(work),
                       EBPFOS_NATIVE_SOURCE_TREE=str((work/'source').resolve()))
    extractor = toolchain.path('units')
    records = {}
    with tempfile.TemporaryDirectory(prefix='incremental-units-', dir='/var/tmp') as scratch:
        for index, module in enumerate(json.loads((inputs/'source-modules.json').read_text())):
            directory = Path(scratch)/str(index)
            with (output/('extract-'+str(index)+'.log')).open('w') as log:
                process = subprocess.Popen([extractor, '--input', module, '--out', directory,
                    '--native-pointer-results', '--source-identities'], stdout=subprocess.PIPE,
                    stderr=log, text=True, env=environment)
                try:
                    with process.stdout:
                        manifest = None
                        for _ in process.stdout:
                            if manifest is None:
                                manifest = (directory/'functions-0.tsv').open()
                                rows = csv.DictReader(manifest, delimiter='\t')
                            row = next(rows)
                            unit = directory/(row['id']+'.bc')
                            data = unit.read_bytes()
                            identity = str(index)+':'+row['function']
                            records[identity] = dict(hash=hashlib.sha256(data).hexdigest(),
                                                     source=row['source_unit'])
                            unit.unlink()
                    if process.wait():
                        raise RuntimeError('unit extraction failed; see '+str(log.name))
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.wait()
                    if manifest is not None:
                        manifest.close()
    with gzip.open(output/'units.json.gz', 'wt') as stream:
        json.dump(records, stream, sort_keys=True)
    # Use the same recipe identities as actual Source, not a parallel cache.
    prepare_tools(inputs, output/'tools', work=work, source_root=toolchain.ROOT)
    import sys
    sys.path.insert(0, str(toolchain.ROOT/'tools/eval/whole_image'))
    import run as runner
    from compile_results import CompileResults
    cache = SourceCache(output/'cache', toolchain.ROOT, compiler=inputs/'compiler',
                        native=inputs/'native.vmlinux')
    try:
        runner.CACHE, runner.FROZEN_STAGES, runner.BPF_CPU = cache, None, 'v4'
        runner.KERNEL_BUILD = output/'native-image'
        runner.KERNEL_BUILD.mkdir()
        (runner.KERNEL_BUILD/'vmlinux').symlink_to((inputs/'native.vmlinux').resolve())
        prefixes = CompileResults(runner, inputs/'compiler', identify=cache.identify).prefixes
    finally:
        cache.close()
        runner.CACHE = None
    (output/'pipeline-prefixes.json').write_text(json.dumps(prefixes)+'\n')
    return records, prefixes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'changed', 'base-raw', 'changed-raw', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--changed-file', default='kernel/bpf/verifier.c')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    results = []
    for label, inputs, raw in [('base', args.base, args.base_raw),
                                ('changed', args.changed, args.changed_raw)]:
        output = args.out/label
        output.mkdir()
        results.append(extract(inputs, raw, output))
    (before, old_pipeline), (after, new_pipeline) = results
    unrelated = {name: row for name, row in before.items()
                 if not row['source'].endswith('/'+args.changed_file)}
    first = next((name for name, row in unrelated.items() if after.get(name) != row), None)
    summary = dict(unit_bytes_equal=first is None, first_difference=first,
                   pipeline_keys_equal=old_pipeline == new_pipeline,
                   changed_file=args.changed_file)
    (args.out/'comparison.json').write_text(json.dumps(summary, indent=2)+'\n')
    with (args.out/'results.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['control', 'passed'])
        writer.writerow(['unrelated_unit_bytes', first is None])
        writer.writerow(['source_recipe_keys', old_pipeline == new_pipeline])
    if first is not None or old_pipeline != new_pipeline:
        if first is not None:
            index, function = first.split(':', 1)
            extractor = toolchain.path('units')
            with tempfile.TemporaryDirectory(dir='/var/tmp', prefix='incremental-diff-') as scratch:
                for label, inputs in [('base', args.base), ('changed', args.changed)]:
                    module = json.loads((inputs/'source-modules.json').read_text())[int(index)]
                    directory = Path(scratch)/label
                    subprocess.run([extractor, '--input', module, '--out', directory,
                                    '--native-pointer-results', '--select-function='+function],
                                   check=True, stdout=subprocess.DEVNULL)
                    for unit in directory.glob('*.bc'):
                        with gzip.open(args.out/(label+'-first-difference.ll.gz'), 'wb') as stream:
                            stream.write(subprocess.check_output(['llvm-dis-18', unit, '-o', '-']))
        raise RuntimeError('incremental identity differs; see '+str(args.out/'comparison.json'))
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
