"""Prepare original function bodies from shared compiler results for AOT export.

The retained lowered units supply roots and imported providers directly.
Only the final load ABI and BPF emission are prepared here.
"""
import argparse
import gzip
import json
import os
import subprocess
import threading
from pathlib import Path

from tools.common import thread_map, memory_workers, unit_memory_slot
from runtime.link.pipeline import BackendFailure, PipelineBug, cached_failure, emit, run
from runtime.link.image import prepare as prepare_image
from tools.aot.elf import ELF
from tools.aot.frames import frames
from tools.aot.sections import read_entry_program, read_source_origins
from tools.aot.prepare import prepare as prepare_export
from tools.aot.reemit import PREPARATION_FIELDS
from tools.aot.link import read_tiers, write_tiers
from tools.aot.outputs import point, publish, replace_if_changed, set_aside, retained_gzip_path


def bitcode_names(*paths):
    """Every symbol name of these modules. The packager consults native and
    provider bindings only for names its input and output modules hold."""
    names = set()
    for path in paths:
        names.update(subprocess.run(['llvm-nm-18', '--format=just-symbols', str(path)],
                                    capture_output=True, text=True, check=True).stdout.split())
    return names


class ProviderLowering:
    """One make writer, batching imports discovered by concurrent packages."""

    def __init__(self, census, jobs, *, build=True):
        self.census, self.jobs = Path(census), jobs
        self.build = build
        self.ready, self.pending = set(), set()
        self.condition = threading.Condition()
        self.active, self.error = False, None

    def require(self, units):
        required = set(units)
        with self.condition:
            if not self.build:
                self.ready.update(required)
                return
            self.pending.update(required - self.ready)
            self.condition.notify_all()
            while not required <= self.ready:
                if self.error is not None:
                    raise RuntimeError('provider lowering failed') from self.error
                if self.active:
                    self.condition.wait()
                    continue
                pending = self.pending - self.ready
                self.pending.clear()
                self.active = True
                # Other packages can enqueue imports during this make. Its
                # successor consumes their union rather than running a make
                # (and scanning all unit memory records) for each package.
                self.condition.release()
                try:
                    subprocess.run(['make', '-f', 'tools/aot/units.mk',
                                    'T='+str(self.census.parent), '-j'+str(self.jobs),
                                    'JOBS='+str(self.jobs),
                                    *(str(self.census/unit/'lowered.bc')
                                      for unit in sorted(pending))], check=True)
                except BaseException as error:
                    self.condition.acquire()
                    self.active, self.error = False, error
                    self.condition.notify_all()
                    raise
                else:
                    self.condition.acquire()
                    self.ready.update(pending)
                    self.active = False
                    self.condition.notify_all()


class Inputs:
    """What one package was made from, compared as make compares a target.

    A package is current when its record is newer than its own unit, every
    provider unit it can import and the tools, and every name it holds still
    has the same native and provider binding (docs/design/engineering.md,
    "Three minutes from edit to boot").
    """

    def __init__(self, census, native_symbols, providers, tools):
        self.census, self.tools = Path(census), [Path(tool) for tool in tools]
        self.native = set(Path(native_symbols).read_text().splitlines())
        self.units = json.loads(Path(providers).read_text()).get('units', {})

    @staticmethod
    def object_mtime(compiled_object):
        path = retained_gzip_path(compiled_object) if compiled_object else None
        return path.stat().st_mtime_ns if path is not None and path.is_file() else None

    def bindings(self, names):
        return {name: [name in self.native, self.units.get(name)] for name in sorted(names)}

    def record(self, folder, index, entry, source, load, compiled_object=None):
        bindings = self.bindings(bitcode_names(source, load))
        (folder/'inputs.json').write_text(json.dumps(dict(object_mtime_ns=self.object_mtime(compiled_object), entry=entry, bindings=bindings))+'\n')

    def current(self, folder, index, entry, compiled_object=None):
        record = folder/'inputs.json'
        if not record.is_file():
            return False
        recorded = json.loads(record.read_text())
        if recorded.get("object_mtime_ns") != self.object_mtime(compiled_object):
            return False
        if recorded['entry'] != entry or self.bindings(recorded['bindings']) != recorded['bindings']:
            return False
        stamp = record.stat().st_mtime
        units = {str(index)} | {binding[1][0] for binding in recorded['bindings'].values() if binding[1]}
        for path in [*self.tools, *(self.census/unit/name for unit in sorted(units)
                                    for name in ('lowered.bc', 'source.bc'))]:
            if not path.exists():
                if path.name == 'source.bc':
                    continue  # a unit without native source objects
                return False
            if path.stat().st_mtime > stamp:
                return False
        return True


def prepare(census, native, output, compiler, codegen, *, jobs=4, init_only=False,
            reuse_lowered=None, reuse_prepared=None, refresh_symbols=False, reemit_codegen=False,
            providers=None, native_symbols=None, selection=None, finalize_entry=None,
            codegen_options=('--source-invariants',), report_output=None, object_arguments=None,
            build_providers=True):
    census, output = Path(census), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    # Focused class iterations update the same canonical unit products, while
    # their derived load plan stays separate from the whole-corpus make target.
    report = Path(report_output).resolve() if report_output is not None else output
    report.mkdir(parents=True, exist_ok=True)
    # A run in progress or failed publishes no entries: the last ones move
    # aside, and the next success writes them again.
    for artifact in ('manifest.json', 'entries.json'):
        set_aside(report/artifact)
    # The one fact this step reads out of the Native object is which section
    # each function is in, and the tree writes it as its own table (make target
    # `tree sections`). Reading the table when it is beside the object keeps the
    # object's mtime out of the corpus's freshness: a verifier edit relinks the
    # object, changes no section, and must recompile nothing (operator,
    # 2026-11-18: "verifier 要确保不允许重新编译").
    table = Path(native).parent/'native-sections.tsv'
    functions = {}
    if table.is_file():
        for line in table.read_text().splitlines():
            if '\t' in line:
                name, sections = line.split('\t', 1)
                functions[name] = sections.split(';')
    else:
        image = ELF(native)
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
    supplied_providers = providers is not None
    if compilation.is_file():
        rows = json.loads(compilation.read_text())
        failures = [row for row in rows if row['stage'] not in ('compiled', 'codegen')]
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
    default_symbols = output/'native-symbols.txt'
    if native_symbols is None:
        default_symbols.write_text('\n'.join(sorted(native_functions))+'\n')
    previous = {row['id']: row for row in read_tiers(Path(reuse_prepared)/'preparation.csv')} if reuse_prepared else {}
    inputs = None
    layout = Path(native).parent/'percpu-layout.tsv'
    # Packaging reads the type graph out of the Native ELF it was lowered from.
    # A detached native.btf beside it is a separate product that can lag the
    # image (KOPS 2026-11-15: IDs 71176/71220/71268 named kop_* in the image
    # and irq_* in the Nov-13 detached BTF), so it is only the fallback for a
    # base that carries no ELF of its own.
    type_btf = Path(native).parent/'native.vmlinux'
    if not type_btf.is_file():
        type_btf = Path(native).parent/'native.btf'
    if not type_btf.is_file():
        type_btf = Path(native)
    # The image itself is what the type walk opens, so `type_btf` must stay the
    # ELF: a detached .BTF section parses through the same libbpf call but
    # reports type id 0 for every reference (measured on 0_0, 17:22), because
    # the walk asks the image for ids, not only for names. A package is
    # therefore current against the type bytes the image carries, which
    # `native.btf` holds and replaces only when they differ, so a relink that
    # changes no type wakes no package (operator, 2026-11-18).
    type_fact = Path(native).parent/'native.btf'
    if not type_fact.is_file():
        type_fact = None

    def native_entry(name):
        return (functions[name][0] if len(set(functions[name])) == 1 else '') if name in functions else None

    provider_lowering = ProviderLowering(census, jobs, build=build_providers)
    ready_providers = provider_lowering.ready
    make_providers = (census/'stages.mk').is_file()

    def package(row, standalone=False):
        attempt = 0
        while True:
            with unit_memory_slot(output/str(row['id']), 'package'):
                record, entry = package_body(row, standalone, attempt)
            requested = record.pop('_provider_units', None)
            if requested is None:
                return record, entry
            # No package memory reservation is held while make admits
            # parallel provider lowering. One make writes the shared units;
            # the existing importer supplies their actual dependency graph.
            provider_lowering.require(requested)
            attempt += 1

    def package_body(row, standalone=False, attempt=0):
        index, name = row['id'], row['function']
        folder = output/str(index)
        folder.mkdir(exist_ok=True)
        source, load, obj = (folder/n for n in ('source.bc', 'load.bc', 'program.o'))
        record = dict(id=index, function=name, native_sections=';'.join(functions.get(name, [])),
                      status='', error='')
        source_providers = providers
        source_symbols = native_symbols or default_symbols
        original = census/str(index)/'source.bc'
        source_imports = bool(source_providers) or original.is_file()
        reusable = previous.get(str(index), {}).get('status') == 'prepared'
        if reusable and inputs is not None:
            reusable = inputs.current(Path(reuse_prepared)/str(index), index, native_entry(name), compiled_object=row.get("object"))
        if reusable and not refresh_symbols and not supplied_providers:
            source_imports = False
        # A supplied source closure changes the compiler input even when the
        # root's retained package succeeded. Reuse its source, then link those
        # definitions and emit again instead of returning the old object.
        if reusable:
            previous_source = (Path(reuse_prepared)/str(index)/'source.bc').resolve()
            if source != previous_source:
                point(source, previous_source)
            if not refresh_symbols and not source_imports:
                previous_load = (Path(reuse_prepared)/str(index)/load.name).resolve()
                if load != previous_load:
                    point(load, previous_load)
                if not reemit_codegen:
                    previous_object = (Path(reuse_prepared)/str(index)/obj.name).resolve()
                    if (obj != previous_object):
                        point(obj, previous_object)
                    record['status'] = 'prepared'
                    entry = dict(object=str(obj), program=read_entry_program(obj), target=name, tier='auto')
                    return record, finalize_entry(entry) if finalize_entry is not None else entry
        elif reuse_lowered:
            point(source, (Path(reuse_lowered)/str(index)/'source.bc').resolve())
        elif compilation.is_file():
            # A link to the lowered unit; equal bytes keep the file and time.
            publish((census/str(index)/'lowered.bc').resolve(), source)
        else:
            pending = folder/'source.new.bc'
            pending.write_bytes(gzip.decompress((census/'units'/f'{index}.bc.gz').read_bytes()))
            os.replace(pending, source)
        # inputs.json stays: it is older than the inputs that brought this
        # package here, so it is not current until a success rewrites it.
        try:
            if not (reusable and not refresh_symbols and not source_imports):
                # Providers read each other's canonical load.bc. Publish a
                # completed module atomically, including an in-place refresh.
                next_load = folder/'load.tmp.bc'
                dependencies = folder/('provider-units-'+str(attempt)+'.json')
                command = [compiler, *(['--provider-units', dependencies] if make_providers else []),
                           '--type-btf', type_btf,
                           *(['--imports', source_providers, source_symbols] if source_providers else []),
                           *(['--source-objects', original, source_symbols] if original.is_file() else []),
                           *(['--native-entry', functions[name][0]
                              if len(set(functions[name])) == 1 else ''] if name in functions else []),
                           *(['--refresh-imports'] if reusable and source_imports else []),
                           *(['--refresh-symbols'] if reusable and refresh_symbols and not source_imports else []),
                           source, name, next_load]
                stage = 'package' if not attempt else 'package-providers-'+str(attempt)
                rc = run(folder, stage, command, environment={'TMPDIR': '/var/tmp'},
                         success_codes=(0, 3) if reusable and (refresh_symbols or source_imports) else (0,))
                if make_providers:
                    requested = json.loads(dependencies.read_text())
                    if set(requested)-ready_providers:
                        record['_provider_units'] = requested
                        return record, None
                if rc == 3:
                    previous_load = (Path(reuse_prepared)/str(index)/load.name).resolve()
                    if load != previous_load:
                        point(load, previous_load)
                    if not reemit_codegen:
                        previous_object = (Path(reuse_prepared)/str(index)/obj.name).resolve()
                        if (obj != previous_object):
                            point(obj, previous_object)
                        record['status'] = 'prepared'
                        entry = dict(object=str(obj), program=read_entry_program(obj), target=name, tier='auto')
                        return record, finalize_entry(entry) if finalize_entry is not None else entry
                else:
                    # Unchanged bytes keep the file and its time for make.
                    replace_if_changed(next_load, load)
        except PipelineBug as error:
            if make_providers and 'dependencies' in locals() and dependencies.is_file():
                requested = json.loads(dependencies.read_text())
                if set(requested)-ready_providers:
                    record['_provider_units'] = requested
                    return record, None
            record.update(status='package_failed', error=str(error))
            return record, None
        if standalone:
            record['status'] = 'prepared'
            return record, None
        try:
            if object_arguments is not None:
                # Packaging restores Native source ABI and debug layouts.
                # Refresh existing nominal descriptions after reconstruction.
                described = folder/'object-arguments.bc'
                run(folder, 'object-arguments', ['opt-18', '-load-pass-plugin='+str(object_arguments),
                    '-passes=ebpfos-btf-native-object-descriptions,verify', load, '-o', described],
                    environment={'EBPFOS_TYPE_BTF': str(type_btf)})
                replace_if_changed(described, load)
            emitted = folder/'program.new.o'
            emit(folder, load, emitted, codegen=codegen, environment={'TMPDIR': '/var/tmp'},
                 strip_debug=True, options=codegen_options)
            replace_if_changed(emitted, obj)
            entry = dict(object=str(obj), program=read_entry_program(obj), target=name, tier='auto')
            if finalize_entry is not None:
                entry = finalize_entry(entry)
        except BackendFailure as error:
            record.update(status='codegen_failed', error=str(error.returncode))
            return record, None
        except PipelineBug as error:
            record.update(status='pipeline_bug', error=str(error))
            return record, None
        record['status'] = 'prepared'
        if inputs is not None:
            inputs.record(folder, index, native_entry(name), source, load, compiled_object=row.get("object"))
        # Duplicate local names need a source-unit binding at final link. Keep
        # each census unit as an independent load rather than merging callers.
        return record, entry

    if providers is None:
        if compilation.is_file() and not reuse_lowered:
            # A provider already has lowered Source IR. Restore its load ABI
            # in the importing compiler process instead of packaging every
            # unit, writing it, then reading Source and packaging it again.
            providers = output/'source-providers.json'
            providers.write_text(json.dumps(dict(source_root=str(census.resolve()), units={
                row['function']: [str(row['id']),
                    (functions[row['function']][0]
                     if len(set(functions[row['function']])) == 1 else '')
                    if row['function'] in functions else None]
                for row in selected}), indent=2)+'\n')
        else:
            # Retained preparations and historical compressed units supply
            # their existing canonical provider modules.
            workers = memory_workers(jobs, root=output) if selected else 1
            print(f'census-unit workers: {workers} (requested {jobs}; recorded per-unit peaks, median for new units)', flush=True)
            with thread_map(lambda row: package(row, standalone=True), selected, jobs=workers) as packaged:
                standalone = [record for record, _ in packaged]
            if any(record['status'] != 'prepared' for record in standalone):
                write_tiers(output/'preparation-failed.csv', standalone, fieldnames=PREPARATION_FIELDS)
                raise PipelineBug('AOT packaging pipeline bug; see '+str(output/'preparation-failed.csv'))
            providers = output/'providers.json'
        (output/'providers.json').write_text(json.dumps({
            row['function']: str(output/str(row['id'])/'load.bc')
            for row in selected}, indent=2)+'\n')
        if native_symbols is None:
            native_symbols = default_symbols
        if compilation.is_file() and not reuse_lowered:
            code = [Path(__file__), Path(__file__).parents[2]/'runtime/link/pipeline.py']
            inputs = Inputs(census, native_symbols, providers,
                            (compiler, codegen, type_fact or type_btf,
                             *([object_arguments] if object_arguments else []),
                             *([layout] if layout.is_file() else []), *code))
    workers = memory_workers(jobs, root=output) if selected else 1
    print(f'census-unit workers: {workers} (requested {jobs}; recorded per-unit peaks, median for new units)', flush=True)
    with thread_map(package, selected, jobs=workers) as packaged:
        results = list(packaged)
    records = [dict(id=row['id'], function=row['function'],
                    native_sections=';'.join(functions.get(row['function'], [])),
                    status='lowering_failed', error=row.get('error') or row['stage'])
               for row in (failures if compilation.is_file() else [])
               if selection is None or row['function'] in selection]
    records += [record for record, _ in results]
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
    packaging_bugs = [record for record in records if record['status'] in ('package_failed', 'pipeline_bug')]
    if packaging_bugs:
        # Preserve every diagnostic, but never publish a partial body set as
        # if packaging failures were backend/JIT decisions to remain native.
        # preparation.csv keeps its time, so make runs census again.
        write_tiers(report/'preparation-failed.csv', records, fieldnames=PREPARATION_FIELDS)
        raise PipelineBug('AOT packaging pipeline bug; see '+str(report/'preparation-failed.csv'))
    write_tiers(report/'preparation.csv', records, fieldnames=PREPARATION_FIELDS)
    (report/'entries.json').write_text(json.dumps(entries, indent=2)+'\n')
    if entries:
        prepare_image(entries, report, frame_reader=frames)
    else:
        # An image whose every backend attempt failed is a valid all-native
        # result. Live publication still rejects an empty transaction.
        (report/'image.tsv').write_text('')
    prepare_export(report, report/'export')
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
    parser.add_argument('--reuse-providers', dest='build_providers', action='store_false',
                        help='import retained provider lowered IR without invoking the Source unit producer')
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
    parser.add_argument('--object-arguments', type=Path,
                        help='existing type plugin, to refresh nominal inputs after ABI restoration')
    args = parser.parse_args()
    prepare(args.census, args.native, args.output, args.compiler.resolve(), args.codegen.resolve(),
            jobs=args.jobs, init_only=args.init_only,
            reuse_lowered=args.reuse_lowered, reuse_prepared=args.reuse_prepared,
            build_providers=args.build_providers,
            refresh_symbols=args.refresh_symbols, reemit_codegen=args.reemit_codegen,
            providers=args.providers, native_symbols=args.native_symbols, object_arguments=args.object_arguments,
            selection=set(json.loads(args.selection.read_text())['functions']) if args.selection else None)


if __name__ == '__main__':
    main()
