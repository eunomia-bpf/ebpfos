"""Re-emit prepared boot inputs with a repaired upstream BPF backend.

Reuse the packaged LLVM input, then use the existing constant-pool, import,
frame and verifier-first export preparation. No source function is rewritten.
The producer's files remain untouched and the new inputs survive retirement
of the producer directory.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess

from tools.aot.boot_scope import scopes
from tools.aot.link import write_tiers


def pin(source, destination):
    source = Path(source).resolve()
    try:
        os.link(source, destination)
    except OSError:
        shutil.copyfile(source, destination)


def reemit(prepared, native, source_sections, codegen, output, jobs=2):
    prepared, output = Path(prepared), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    sections, stages, _ = scopes(native, source_sections)
    entries = [entry for entry in json.loads((prepared/'entries.json').read_text())
               if entry['target'] in stages['early']]

    def one(original):
        source = Path(original['object']).parent
        folder = output/source.name
        folder.mkdir(exist_ok=True)
        for name in ('source.bc', 'load.bc'):
            destination = folder/name
            if not destination.exists():
                pin(source/name, destination)
        obj = folder/'program.o'
        # prepare_image_inputs retains compiled.o before binding constants.
        # A retry must replace that input too, without truncating a hard link.
        obj.unlink(missing_ok=True)
        (folder/'compiled.o').unlink(missing_ok=True)
        command = [str(codegen), '-mtriple=bpf', '-mcpu=v4', '-stack-size-section',
                   '-filetype=obj', str(folder/'load.bc'), '-o', str(obj)]
        with (folder/'codegen.log').open('w') as log:
            rc = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, 'TMPDIR': '/var/tmp'}).returncode
        record = dict(id=source.name, function=original['target'], rc=rc, command=command)
        entry = {key: value for key, value in original.items() if key != 'constant_pool'}
        entry['object'] = str(obj)
        return record, entry if rc == 0 else None

    with ThreadPoolExecutor(max_workers=jobs) as workers:
        results = list(workers.map(one, entries))
    (output/'codegen-results.json').write_text(json.dumps([r for r, _ in results], indent=2)+'\n')
    (output/'entries.json').write_text(json.dumps([e for _, e in results if e], indent=2)+'\n')
    records = [dict(id=r['id'], function=r['function'],
        native_sections=sections.get(r['function'], ''),
        status='prepared' if r['rc'] == 0 else 'codegen_failed', error=r['rc'])
        for r, _ in results]
    if records:
        write_tiers(output/'preparation.csv', records)
    else:
        (output/'preparation.csv').write_text('id,function,native_sections,status,error\n')
    return results


def package_class(class_inputs, compiler, native, source_sections, codegen, output):
    """Package boot members of an already repaired compiler class.

    Class inputs use the shared source compiler's functions-*.tsv and
    ID/types.bc outputs. This includes newly emitted bodies missing from
    an older census preparation, without choosing individual function names.
    """
    class_inputs, output = Path(class_inputs), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    _, stages, _ = scopes(native, source_sections)
    entries, records = [], []
    for table in sorted(class_inputs.glob('functions-*.tsv')):
        for line in table.read_text().splitlines():
            index, name, *_ = line.split('\t')
            if name not in stages['early']:
                continue
            folder = output/index
            folder.mkdir(exist_ok=True)
            source, load = folder/'source.bc', folder/'load.bc'
            if not source.exists():
                pin(class_inputs/index/'types.bc', source)
            with (folder/'package.log').open('w') as log:
                rc = subprocess.run([str(compiler), str(source), name, str(load)],
                                    stdout=log, stderr=subprocess.STDOUT).returncode
            records.append(dict(id=index, function=name, status='prepared' if rc == 0
                                else 'package_failed', error=rc))
            if rc == 0:
                entries.append(dict(object=str(folder/'program.o'), program='__wk_load_test',
                                    target=name, tier='auto'))
    (output/'package-results.json').write_text(json.dumps(records, indent=2)+'\n')
    (output/'entries.json').write_text(json.dumps(entries, indent=2)+'\n')
    # Reuse the ordinary emitter and keep the source package in this same
    # directory; it already owns both LLVM files, so pinning is unnecessary.
    return reemit(output, native, source_sections, codegen, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--prepared', type=Path)
    inputs.add_argument('--class-inputs', type=Path)
    parser.add_argument('--compiler', type=Path)
    for name in ('native', 'source-sections', 'codegen', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    sections = json.loads(args.source_sections.read_text())
    if args.class_inputs:
        if not args.compiler:
            parser.error('--class-inputs requires --compiler')
        package_class(args.class_inputs, args.compiler, args.native, sections,
                      args.codegen.resolve(), args.output)
    else:
        reemit(args.prepared, args.native, sections, args.codegen.resolve(), args.output, args.jobs)


if __name__ == '__main__':
    main()
