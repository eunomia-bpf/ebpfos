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

from runtime.link.pipeline import BackendFailure, emit, run
from tools.aot.boot_scope import scopes
from tools.aot.link import write_tiers
from tools.common import thread_map


PREPARATION_FIELDS = ('id', 'function', 'native_sections', 'status', 'error')


def pin(source, destination):
    source = Path(source).resolve()
    try:
        os.link(source, destination)
    except OSError:
        shutil.copy2(source, destination)


def reemit(prepared, native, source_sections, codegen, output, jobs=2, selection=None):
    prepared, output = Path(prepared), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    for artifact in ('manifest.json',):
        (output/artifact).unlink(missing_ok=True)
    sections, stages, _ = scopes(native, source_sections)
    selected = stages['early'] if selection is None else set(selection)
    entries = [entry for entry in json.loads((prepared/'entries.json').read_text())
               if entry['target'] in selected]
    (output/'entries.json').unlink(missing_ok=True)

    def one(original):
        source = Path(original['object']).parent
        folder = output/source.name
        folder.mkdir(exist_ok=True)
        for name in ('source.bc', 'load.bc'):
            destination = folder/name
            original_ir = Path(original['ir']) if name == 'load.bc' and original.get('ir') else source/name
            if not destination.exists() or not destination.samefile(original_ir):
                destination.unlink(missing_ok=True)
                pin(original_ir, destination)
        obj = folder/'program.o'
        # prepare_image_inputs retains compiled.o before binding constants.
        # A retry must replace that input too, without truncating a hard link.
        obj.unlink(missing_ok=True)
        (folder/'compiled.o').unlink(missing_ok=True)
        try:
            emit(folder, folder/'load.bc', obj, codegen=codegen,
                 environment={'TMPDIR': '/var/tmp'})
            rc = 0
        except BackendFailure as error:
            rc = error.returncode
        command = json.loads((folder/'codegen.json').read_text())
        record = dict(id=source.name, function=original['target'], rc=rc, command=command)
        entry = {key: value for key, value in original.items() if key != 'constant_pool'}
        entry['object'] = str(obj)
        return record, entry if rc == 0 else None

    with thread_map(one, entries, jobs=jobs) as mapped_results:
        results = list(mapped_results)
    (output/'codegen-results.json').write_text(json.dumps([r for r, _ in results], indent=2)+'\n')
    (output/'entries.json').write_text(json.dumps([e for _, e in results if e], indent=2)+'\n')
    records = [dict(id=r['id'], function=r['function'],
        native_sections=sections.get(r['function'], ''),
        status='prepared' if r['rc'] == 0 else 'codegen_failed', error=r['rc'])
        for r, _ in results]
    write_tiers(output/'preparation.csv', records, fieldnames=PREPARATION_FIELDS)
    return results


def package_class(class_inputs, compiler, native, source_sections, codegen, output):
    """Package boot members of an already repaired compiler class.

    Class inputs use the shared source compiler's functions-*.tsv and
    ID/types.bc outputs. This includes newly emitted bodies missing from
    an older census preparation, without choosing individual function names.
    """
    class_inputs, output = Path(class_inputs), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    (output/'manifest.json').unlink(missing_ok=True)
    (output/'entries.json').unlink(missing_ok=True)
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
            run(folder, 'package', [compiler, source, name, load])
            records.append(dict(id=index, function=name, status='prepared', error=0))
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
    parser.add_argument('--selection', type=Path,
                        help='repair a complete named class, including permanent functions')
    args = parser.parse_args()
    sections = json.loads(args.source_sections.read_text())
    if args.class_inputs:
        if not args.compiler:
            parser.error('--class-inputs requires --compiler')
        package_class(args.class_inputs, args.compiler, args.native, sections,
                      args.codegen.resolve(), args.output)
    else:
        selection = {row['function'] for row in json.loads(args.selection.read_text())} if args.selection else None
        reemit(args.prepared, args.native, sections, args.codegen.resolve(), args.output, args.jobs,
               selection=selection)


if __name__ == '__main__':
    main()
