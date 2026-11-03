"""Prepare original function bodies from shared compiler results for AOT export.

Only packaging and BPF emission are repeated. The retained lowered units are
the compiler input; component membership and live entry eligibility are unused.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import subprocess
from pathlib import Path

from runtime.link.pipeline import BackendFailure, PipelineBug, cached_failure, emit, run
from runtime.link.image import prepare as prepare_image
from tools.aot.elf import ELF
from tools.aot.frames import frames
from tools.aot.sections import read_entry_program, read_source_origins
from tools.aot.prepare import prepare as prepare_export
from tools.aot.reemit import PREPARATION_FIELDS, pin
from tools.aot.link import read_tiers, write_tiers


def prepare(census, native, output, compiler, codegen, *, jobs=4, init_only=False,
            reuse_lowered=None, reuse_prepared=None, refresh_symbols=False, reemit_codegen=False,
            providers=None, native_symbols=None, selection=None):
    census, output = Path(census), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    for artifact in ('manifest.json',):
        (output/artifact).unlink(missing_ok=True)
    (output/'entries.json').unlink(missing_ok=True)
    image = ELF(native)
    functions = {}
    for _, name, section, _, _ in image.functions():
        functions.setdefault(name, []).append(image.sections[section].name)
    # No-instrumentation bodies have no independent publication entry. They
    # remain compilation inputs, but their compiled definitions belong in each
    # caller/holder rather than at an ordinary native call boundary.
    private = {name for name, sections in functions.items()
               if any(section == '.noinstr.text' or section.startswith('.noinstr.text.')
                      for section in sections)}
    native_functions = set(functions)-private
    if native_symbols is not None and private:
        names = set(Path(native_symbols).read_text().splitlines())-private
        native_symbols = output/'native-symbols.txt'
        native_symbols.write_text('\n'.join(sorted(names))+'\n')
    callable_functions = (set(Path(native_symbols).read_text().splitlines())
                          if native_symbols is not None else native_functions)
    compilation = census/'compilation.json'
    if compilation.is_file():
        rows = json.loads(compilation.read_text())
        failures = [row for row in rows if row['stage'] not in ('compiled', 'codegen')]
        if failures:
            for name in ('entries.json', 'manifest.json'):
                (output/name).unlink(missing_ok=True)
            raise RuntimeError('AOT source preparation failed before backend emission; see '+str(compilation))
        # A stage name alone cannot distinguish an emission refusal from a
        # missing backend, bad input or interrupted process at that stage.
        # Reuse the producer's retained command result before omitting a body.
        for row in rows:
            if row['stage'] == 'codegen':
                logs = census/str(row['id'])/'logs'
                cached_failure(logs, 'codegen', (logs/'codegen.gz').read_bytes())
        rows = [dict(row, compiled=row['stage'] == 'compiled') for row in rows]
    else:
        rows = [json.loads(gzip.decompress(path.read_bytes()))
                for path in (census/'rows').iterdir() if path.name.endswith('.json.gz')]
    rows.sort(key=lambda row: row['id'])
    selected = [row for row in rows if row['compiled'] and
                (selection is None or row['function'] in selection) and
                (not init_only or any(section.startswith('.init.text')
                                     for section in functions.get(row['function'], [])))]
    previous = {row['id']: row for row in read_tiers(Path(reuse_prepared)/'preparation.csv')} if reuse_prepared else {}

    def package(row, standalone=False):
        index, name = row['id'], row['function']
        folder = output/str(index)
        folder.mkdir(exist_ok=True)
        source, load, obj = (folder/n for n in ('source.bc', 'load.bc', 'program.o'))
        record = dict(id=index, function=name, native_sections=';'.join(functions.get(name, [])),
                      status='', error='')
        source_providers, source_symbols = providers, native_symbols
        original = census/str(index)/'source.bc'
        if original.is_file():
            available = json.loads(Path(providers).read_text()) if providers else {}
            # LLVM's bitcode symbol class W can mean either a function or
            # data. Remove function definitions with LLVM's own extractor;
            # discover objects without parsing IR or guessing from names.
            objects = folder/'source-objects.bc'
            run(folder, 'source-objects', ['llvm-extract-18', '--delete', '--rfunc=.*',
                                         original, '-o', objects])
            symbols = subprocess.check_output(['llvm-nm-18', '--format=just-symbols',
                                              '--defined-only', str(objects)], text=True)
            objects.unlink()
            available.update({name: str(original.resolve()) for name in symbols.splitlines()})
            if available:
                source_providers = folder/'providers.json'
                source_providers.write_text(json.dumps(available)+'\n')
                if not source_symbols:
                    source_symbols = folder/'native-symbols.txt'
                    source_symbols.write_text(''.join(name+'\n' for name in sorted(native_functions)))
        reusable = previous.get(str(index), {}).get('status') == 'prepared'
        # A supplied source closure changes the compiler input even when the
        # root's retained package succeeded. Reuse its source, then link those
        # definitions and emit again instead of returning the old object.
        if reusable:
            previous_source = (Path(reuse_prepared)/str(index)/'source.bc').resolve()
            if source != previous_source:
                source.unlink(missing_ok=True)
                source.symlink_to(previous_source)
            if not refresh_symbols and not source_providers:
                previous_load = (Path(reuse_prepared)/str(index)/load.name).resolve()
                if load != previous_load:
                    load.unlink(missing_ok=True)
                    load.symlink_to(previous_load)
                if not reemit_codegen:
                    previous_object = (Path(reuse_prepared)/str(index)/obj.name).resolve()
                    if obj != previous_object:
                        obj.unlink(missing_ok=True)
                        obj.symlink_to(previous_object)
                    record['status'] = 'prepared'
                    return record, dict(object=str(obj), program=read_entry_program(obj), target=name, tier='auto')
        elif reuse_lowered:
            source.symlink_to((Path(reuse_lowered)/str(index)/'source.bc').resolve())
        else:
            source.unlink(missing_ok=True)
            if compilation.is_file():
                pin(census/str(index)/'lowered.bc', source)
            else:
                source.write_bytes(gzip.decompress((census/'units'/f'{index}.bc.gz').read_bytes()))
        try:
            if not (reusable and not refresh_symbols and not source_providers):
                # Providers read each other's canonical load.bc. Publish a
                # completed module atomically, including an in-place refresh.
                next_load = folder/'load.tmp.bc'
                next_load.unlink(missing_ok=True)
                command = [compiler,
                           *(['--imports', source_providers, source_symbols] if source_providers else []),
                           *(['--native-entry', functions[name][0]
                              if len(set(functions[name])) == 1 else ''] if name in functions else []),
                           *(['--refresh-imports'] if reusable and source_providers else []),
                           *(['--refresh-symbols'] if reusable and refresh_symbols and not source_providers else []),
                           source, name, next_load]
                rc = run(folder, 'package', command, environment={'TMPDIR': '/var/tmp'},
                         success_codes=(0, 3) if reusable and (refresh_symbols or source_providers) else (0,))
                if rc == 3:
                    previous_load = (Path(reuse_prepared)/str(index)/load.name).resolve()
                    if load != previous_load:
                        load.unlink(missing_ok=True)
                        load.symlink_to(previous_load)
                    if not reemit_codegen:
                        previous_object = (Path(reuse_prepared)/str(index)/obj.name).resolve()
                        if obj != previous_object:
                            obj.unlink(missing_ok=True)
                            obj.symlink_to(previous_object)
                        record['status'] = 'prepared'
                        return record, dict(object=str(obj), program=read_entry_program(obj), target=name, tier='auto')
                else:
                    next_load.replace(load)
        except PipelineBug as error:
            record.update(status='package_failed', error=str(error))
            return record, None
        if standalone:
            record['status'] = 'prepared'
            return record, None
        # Binding must retain the refreshed compiler body on its next pass.
        (folder/'compiled.o').unlink(missing_ok=True)
        try:
            emit(folder, load, obj, codegen=codegen, environment={'TMPDIR': '/var/tmp'})
        except BackendFailure as error:
            record.update(status='codegen_failed', error=str(error.returncode))
            return record, None
        except PipelineBug as error:
            record.update(status='pipeline_bug', error=str(error))
            return record, None
        record['status'] = 'prepared'
        # Duplicate local names need a source-unit binding at final link. Keep
        # each census unit as an independent load rather than merging callers.
        return record, dict(object=str(obj), program=read_entry_program(obj), target=name, tier='auto')

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        if providers is None:
            # Every provider needs its restored native ABI before another body
            # imports it. Complete that existing packaging step for the corpus
            # first, then close transitive imports before emitting BPF.
            standalone = [record for record, _ in pool.map(
                lambda row: package(row, standalone=True), selected)]
            if any(record['status'] != 'prepared' for record in standalone):
                write_tiers(output/'preparation.csv', standalone, fieldnames=PREPARATION_FIELDS)
                raise PipelineBug('AOT packaging pipeline bug; see '+str(output/'preparation.csv'))
            providers = output/'providers.json'
            providers.write_text(json.dumps({row['function']: str(output/str(row['id'])/'load.bc')
                                             for row in selected}, indent=2)+'\n')
            if native_symbols is None:
                native_symbols = output/'native-symbols.txt'
                native_symbols.write_text('\n'.join(sorted(native_functions))+'\n')
        results = list(pool.map(package, selected))
    records = [record for record, _ in results]
    entries = [{**entry, 'source_sections': sorted(set(functions.get(entry['target'], []))),
                'text_target': entry['target'] in callable_functions,
                'scope_records': {entry['target']: dict(source_origins=read_source_origins(entry['object']))}}
               for _, entry in results if entry]
    # Baseline source authority accompanies the original native image. Never
    # derive permissions from this census's proposed replacement bodies.
    authority = Path(native).absolute().parent/'field-authority.tsv'
    if authority.is_file():
        for entry in entries:
            entry['field_authority'] = str(authority)
    write_tiers(output/'preparation.csv', records, fieldnames=PREPARATION_FIELDS)
    packaging_bugs = [record for record in records if record['status'] in ('package_failed', 'pipeline_bug')]
    if packaging_bugs:
        # Preserve every diagnostic, but never publish a partial body set as
        # if packaging failures were backend/JIT decisions to remain native.
        for name in ('entries.json', 'manifest.json'):
            (output/name).unlink(missing_ok=True)
        raise PipelineBug('AOT packaging pipeline bug; see '+str(output/'preparation.csv'))
    (output/'entries.json').write_text(json.dumps(entries, indent=2)+'\n')
    if entries:
        prepare_image(entries, output, frame_reader=frames)
    else:
        # An image whose every backend attempt failed is a valid all-native
        # result. Live publication still rejects an empty transaction.
        (output/'image.tsv').write_text('')
    prepare_export(output, output/'export')
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--census', type=Path, required=True)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--codegen', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--init-only', action='store_true')
    parser.add_argument('--reuse-lowered', type=Path,
                        help='reuse a retained AOT preparation directory instead of copying its lowered units')
    parser.add_argument('--reuse-prepared', type=Path,
                        help='retain successful emitted inputs and retry every packaging/codegen refusal')
    parser.add_argument('--refresh-symbols', action='store_true',
                        help='repair finite pointer result codecs and retain other prepared objects')
    parser.add_argument('--reemit-codegen', action='store_true',
                        help='rerun the selected backend on retained load.bc even when packaging is unchanged')
    parser.add_argument('--providers', type=Path,
                        help='JSON map of compiled callee names to retained ABI-restored modules')
    parser.add_argument('--native-symbols', type=Path,
                        help='native function names; other available compiled callees join the load closure')
    parser.add_argument('--selection', type=Path,
                        help='JSON functions list for a focused compiler failure class')
    args = parser.parse_args()
    prepare(args.census, args.native, args.output, args.compiler.resolve(), args.codegen.resolve(),
            jobs=args.jobs, init_only=args.init_only,
            reuse_lowered=args.reuse_lowered, reuse_prepared=args.reuse_prepared,
            refresh_symbols=args.refresh_symbols, reemit_codegen=args.reemit_codegen,
            providers=args.providers, native_symbols=args.native_symbols,
            selection=set(json.loads(args.selection.read_text())['functions']) if args.selection else None)


if __name__ == '__main__':
    main()
