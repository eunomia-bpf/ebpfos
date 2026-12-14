"""Read the compiler's component catalog through the shared component library.

The catalog is a discovery result. It does not stand in for link-time checks or
the entry-replacement bpf_link. No existing journal is modified by listing it.
"""
import csv
from contextlib import ExitStack
import gzip
import io
import json
import sys
import subprocess
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def source_identity(row, name='source_function'):
    """Source owner key shared by caller selectors and emitted-copy joins."""
    return (row.get('unit'), row.get('file'), row.get('line'), row.get(name))


def _catalog_object(row):
    # Whole-image holders repeat the same immutable Source identifiers.
    # Coalesce each parsed record before the next holder is decoded, rather
    # than retaining a new string for every copy of the same member.
    for name, value in row.items():
        if isinstance(value, str):
            row[name] = sys.intern(value)
        elif isinstance(value, list):
            for index, item in enumerate(value):
                if isinstance(item, str):
                    value[index] = sys.intern(item)
    return row


def iter_components(path):
    """Read one catalog component at a time, including compressed image catalogs."""
    path = Path(path)
    opener = gzip.open if path.suffix == '.gz' else open
    # The CLI streams rows. Interning every member for sharing across a
    # retained whole-image catalog would walk each streamed row a second time.
    decoder = json.JSONDecoder()
    with opener(path, 'rt', encoding='utf-8') as stream:
        buffer = ''
        ended = False
        def fill(*, in_object=False):
            nonlocal buffer, ended
            chunks = [buffer]
            while not ended:
                chunk = stream.read(65536)
                ended = not chunk
                chunks.append(chunk)
                # An incomplete object needs a closing brace. A brace in a
                # string or nested object only triggers another decode attempt.
                if not in_object or '}' in chunk:
                    break
            buffer = ''.join(chunks)
        def whitespace():
            nonlocal buffer
            buffer = buffer.lstrip()
            while not buffer and not ended:
                fill()
                buffer = buffer.lstrip()
        def token(expected):
            nonlocal buffer
            whitespace()
            if not buffer.startswith(expected):
                raise ValueError('invalid component catalog')
            buffer = buffer[len(expected):]
        def value():
            nonlocal buffer
            whitespace()
            while True:
                try:
                    item, end = decoder.raw_decode(buffer)
                except json.JSONDecodeError:
                    if ended:
                        raise
                    fill(in_object=buffer.startswith('{'))
                else:
                    buffer = buffer[end:]
                    return item
        # A saved list page contains the component array directly.
        whitespace()
        page = buffer.startswith('[')
        if not page:
            token('{')
            while True:
                name = value()
                token(':')
                if name == 'components':
                    break
                value()
                whitespace()
                if buffer.startswith('}'):
                    raise ValueError('catalog has no components')
                token(',')
        token('[')
        whitespace()
        if buffer.startswith(']'):
            return
        while True:
            item = value()
            if not isinstance(item, dict):
                raise ValueError('catalog component must be an object')
            if page and not {'id', 'members', 'entry_points'} <= item.keys():
                raise ValueError('save full rows with ebpfos list --catalog without --summary')
            yield item
            whitespace()
            if buffer.startswith(']'):
                return
            token(',')


class Components:
    def __init__(self, catalog):
        self.catalog = catalog

    @classmethod
    def open(cls, path):
        path = Path(path)
        opener = gzip.open if path.suffix == '.gz' else open
        with opener(path, 'rt', encoding='utf-8') as stream:
            return cls(json.load(stream, object_hook=_catalog_object))

    @classmethod
    def from_entries(cls, entries):
        """Recover only the holder graphs and bindings present in saved entries.

        This is not full-image rediscovery: callers retain the missing changed
        members and any unknown inlined holders as explicit experiment limits.
        """
        groups={};member_sets={}
        for entry in entries:
            identity=entry['component_id']
            group=groups.setdefault(identity,dict(id=identity,kind=identity.split(':',1)[0],
                members=[],entry_points=[],entry_bindings=[],bindings=[]))
            seen=member_sets.setdefault(identity,set())
            for member in entry['members']:
                if member not in seen:
                    group['members'].append(member);seen.add(member)
            if entry['program']not in group['entry_points']:group['entry_points'].append(entry['program'])
            if entry.get('text_target',True):
                binding=dict(function=entry['program'],target=entry['target'])
                if binding not in group['entry_bindings']:group['entry_bindings'].append(binding)
            for binding in entry.get('operations_bindings',[]):
                if binding not in group['bindings']:group['bindings'].append(dict(binding))
        for group in groups.values():
            group['private_members']=[name for name in group['members']if name not in group['entry_points']]
        return cls(dict(components=list(groups.values()),
            scope='Retained entry holder graphs only; missing caller/inline holders are not inferred'))

    @classmethod
    def discover(cls, ir, image, *, work, remarks=(), after_initmem=False, changed_members=(),
                 build=None, source_tree=None, reader=None, task_view=False, source_modules=(), report_source=None, both_scopes=False):
        """Derive components, or needed per-view caller paths for changed members."""
        work = Path(work).resolve()
        work.mkdir(parents=True, exist_ok=True)
        tool = Path(reader).resolve() if reader else work/"link-units"
        if reader is None:
            subprocess.run([sys.executable, ROOT/"tools/compiler.py", "component-link",
                            "build-link-units", tool], check=True)

        def discover_module(path):
            command = [tool, Path(path).resolve(), Path(image).resolve(), "--components",
                       *map(str, remarks)]
            for extra in source_modules:
                command.extend(['--source-module', str(Path(extra).resolve())])
            for member in changed_members:
                command.extend(['--per-view-change',member])
            if after_initmem:
                command.append("--after-initmem")
            if both_scopes:
                command.append("--both-scopes")
            elif task_view:
                command.append("--task-view")
            if report_source is not None:
                # The reader streams scalar CSV rows and retains only the
                # complete experiment selection, rather than all closures.
                command += ['--component-report', str(work), '--component-source', report_source]
                selection = work/'selection'
                if not both_scopes:
                    selection.mkdir(exist_ok=True)
                path = selection/'catalog.json.gz'
                with (work/'discovery-resource.txt').open('wb') as diagnostics, subprocess.Popen(
                        command, stdout=subprocess.PIPE, stderr=diagnostics) as process:
                    if both_scopes:
                        # Each line is one selected closure, never the full
                        # overlapping catalog. Release it before the next view.
                        for line in process.stdout:
                            scope = json.loads(line)['binding_scope']
                            target = work/('components' if scope == 'global' else 'components-view')/'selection'
                            target.mkdir(parents=True, exist_ok=True)
                            with (target/'catalog.json.gz').open('wb') as raw, gzip.GzipFile(
                                    filename='', mode='wb', fileobj=raw, mtime=0) as output:
                                output.write(line)
                    else:
                        with path.open('wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as output:
                            shutil.copyfileobj(process.stdout, output, length=1024*1024)
                    process.stdout.close()
                    rc = process.wait()
                    if rc:
                        raise subprocess.CalledProcessError(rc, command)
                return dict(components=[]) if both_scopes else cls.open(path).catalog
            with tempfile.TemporaryFile(mode='w+', encoding='utf-8', dir=work) as output:
                subprocess.run(command, stdout=output, check=True)
                output.seek(0)
                return json.load(output, object_hook=_catalog_object)

        if build is None:
            return cls(discover_module(ir))
        from .source_names import source_manifest
        from tools.componentizer.native_set.compile_original_unit import frontend_command
        from .pipeline import run
        build = Path(build).resolve()
        source_tree = Path(source_tree).resolve() if source_tree else (build/'source').resolve()
        changed = set(changed_members)
        symbols = subprocess.check_output(['llvm-nm-18','--format=posix',build/'vmlinux.a'],text=True)
        (work/'archive-symbols.txt.gz').write_bytes(gzip.compress(symbols.encode()))
        modules = [Path(ir).resolve()] if ir is not None else []
        known_units, compiled, requests = set(), [], set(changed)

        def needed_symbols(catalog):
            selected = [c for c in catalog['components'] if changed.intersection(
                set(c['members']) | set(c.get('source_functions', [])))]
            # The reader already separates needed caller paths from copied,
            # unchanged inline helpers. Only changed inline members require
            # their other holders; copied callees remain Native boundaries.
            members = set(catalog['needed_members'])
            result, identities, represented = set(), {}, set()
            for function in catalog['functions']:
                if function['function'] not in members:
                    continue
                names = set(function['native_definitions'] + function['native_copies'])
                represented.update(names)
                scoped = set()
                for identity in function.get('native_copy_sources', []):
                    name = identity['native_symbol']
                    if name not in names:
                        continue
                    selector = json.dumps([name, *source_identity(identity)], separators=(',', ':'))
                    result.add(selector)
                    identities[selector] = identity
                    scoped.add(name)
                # Missing debug identity remains an explicit input obligation.
                # A scoped same-named body elsewhere must not hide it.
                result.update(names - scoped)
            result.update(name for c in selected for name in c.get('native_only_holders', [])
                          if name not in represented)
            return result, identities

        identities = {}

        if ir is not None:
            catalog = discover_module(ir)
            known_units.update(str(Path(p).resolve()) for p in catalog.get('source_units', []))
            requests, identities = needed_symbols(catalog)
        while True:
            rows = source_manifest(sorted(requests),build,source_tree,source_identities=identities,include_users=True,symbol_text=symbols) if requests else []
            (work/'source-manifest.json').write_text(json.dumps(rows,indent=2)+'\n')
            additions = {}
            for row in rows:
                for unit in [row, *row['source_users']]:
                    if 'source_error' in unit:
                        # An absent input is not a compiler/JIT Native verdict.
                        raise ValueError('configured caller input unavailable: '+json.dumps(unit))
                    identities={str(Path(unit[key]).resolve()) for key in ('source','source_original') if key in unit}
                    if not identities.intersection(known_units):
                        additions[unit['source_command']] = unit
            if not additions:
                break
            for recipe, unit in sorted(additions.items()):
                directory=work/('unit-'+str(len(compiled)));directory.mkdir(exist_ok=True)
                output=directory/'source.bc'
                command=frontend_command(build,Path(recipe),output,
                                         source_root=source_tree,preserve_identity=True)
                # Replay the actual frontend, including its own diagnostics.
                run(directory,'frontend',command,environment=None,cwd=build)
                modules.append(output)
                known_units.update(str(Path(unit[key]).resolve()) for key in ('source','source_original') if key in unit)
                compiled.append(unit)
            merged=work/'source.bc'
            run(work,'source-link',['llvm-link-18',*modules,'-o',merged])
            catalog=discover_module(merged)
            requests,identities=needed_symbols(catalog)
        catalog.update(source_ir=str(work/'source.bc') if compiled else str(Path(ir).resolve()),
                       source_inputs=compiled,
                       source_intake='configured Native definitions/references; only needed Source caller paths, not callee graphs')
        return cls(catalog)

    def with_owned_types(self, original_ir, native_btf, *, work, tool=None):
        """Attach positive production ownership facts from the complete original IR.

        This is original-image preparation, before extraction or Native imports;
        it supplies no live population, lifetime or differential contract.
        """
        work=Path(work).resolve();work.mkdir(parents=True,exist_ok=True)
        if tool is None:
            tool=work/'owned-components'
            subprocess.run([sys.executable,ROOT/'tools/compiler.py','migrate',
                            'build-owned-components',tool],check=True)
        catalog=work/'components.json';self.write(catalog)
        output=work/'owned-components.json'
        subprocess.run([Path(tool).resolve(),Path(original_ir).resolve(),
                        Path(native_btf).resolve(),catalog,output],check=True)
        return Components.open(output)

    def list(self, *, kind=None):
        return [c for c in self.catalog['components'] if kind is None or c['kind'] == kind]

    def with_source_providers(self,units,native_symbols,compiled):
        """Include available Source-only callees from retained compiler graphs."""
        with Path(units).open()as stream:
            providers={row['function']for row in csv.DictReader(stream,delimiter='\t')}
        native=set(Path(native_symbols).read_text().splitlines())
        compiled=Path(compiled)
        old=Components.open(compiled/'catalog.json').list()if (compiled/'catalog.json').exists()else[]
        positions={row['id']:index for index,row in enumerate(old)}
        groups=[]
        for original in self.list():
            group=dict(original);position=positions.get(group['id'])
            graph=compiled/'source'/('component-'+str(position))/'calls.tsv'
            additional=set()
            if position is not None and graph.exists():
                with graph.open()as stream:
                    for row in csv.DictReader(stream,delimiter='\t'):
                        name=row['callee']
                        if name in providers and name not in native and name not in group['members']:
                            additional.add(name)
            if additional:
                group['members']=sorted(set(group['members'])|additional)
                group['source_functions']=sorted(set(group.get('source_functions',[]))|additional)
                group['private_members']=sorted(set(group['members'])-set(group.get('entry_points',[])))
            groups.append(group)
        return Components(dict(self.catalog,components=groups))

    def with_source_storage(self, units, owners):
        """Publish an explicitly selected source storage owner's holders together.

        A source-version allocation then has one object/map instance across
        its initializer, readers and destructor. Membership still comes from
        the existing component catalog and retained producer index.
        """
        with Path(units).open()as stream:rows=list(csv.DictReader(stream,delimiter='\t'))
        groups=[dict(c)for c in self.list()]
        for owner in owners:
            marker='/candidate-units/'+owner.strip('/')+'/compiled/'
            names=set();cells=set()
            for row in rows:
                if marker not in row['unit']:continue
                report=Path(row['unit']).parent/'logs/kernel-globals.gz'
                if not report.exists():continue
                for line in gzip.decompress(report.read_bytes()).decode().splitlines():
                    if not line.startswith('{'):continue
                    record=json.loads(line)
                    allocated={binding['symbol']for binding in record.get('bindings',[])
                               if binding.get('status')=='version-local source allocation'}
                    if allocated:names.add(row['function']);cells.update(allocated)
            selected=[c for c in groups if names.intersection(c['members'])]
            if not selected:continue
            merged=self.merge_groups(selected,'source-storage:'+owner,'source-storage')
            merged.update(storage_owner=owner,storage_cells=sorted(cells),storage_consumers=sorted(names))
            groups=[c for c in groups if c not in selected]+[merged]
        return Components(dict(self.catalog,components=groups))

    @staticmethod
    def merge_groups(groups, identity, kind):
        merged=dict(groups[0],id=identity,kind=kind)
        for key in ('members','entry_points','source_functions','storage_cells','storage_consumers'):
            values=sorted({name for group in groups for name in group.get(key,[])})
            if values:merged[key]=values
        for key in ('entry_bindings','bindings','operations_tables','callable_bindings'):
            values=[]
            for group in groups:
                for row in group.get(key,[]):
                    if row not in values:values.append(row)
            if values:merged[key]=values
        merged['private_members']=sorted(set(merged['members'])-set(merged['entry_points']))
        return merged

    def coalesced(self, identity, *, source_members=()):
        if not self.list():return self
        merged=self.merge_groups(self.list(),identity,'source-version')
        merged['members']=sorted(set(merged['members'])|set(source_members))
        merged['private_members']=sorted(set(merged['members'])-set(merged['entry_points']))
        return Components(dict(self.catalog,components=[merged]))

    def get(self, name):
        return next(c for c in self.list() if c['id'] == name)

    def coverage(self):
        rows = []
        for kind in sorted({c['kind'] for c in self.list()}):
            components = self.list(kind=kind)
            replaceable = [c for c in components if c['replaceable']]
            rows.append(dict(kind=kind, components=len(components),
                             empty_components=sum(not c['members'] for c in components),
                             multi_member_components=sum(len(c['members']) > 1 for c in components),
                             multi_entry_components=sum(len(c['entry_points']) > 1 for c in components),
                             functions=len({f for c in components for f in c['members']}),
                             entry_points=len({f for c in components for f in c['entry_points']}),
                             replaceable_components=len(replaceable),
                             replaceable_functions=len({f for c in replaceable for f in c['members']})))
        return rows

    def write(self, path):
        path = Path(path)
        with ExitStack() as stack:
            stream = stack.enter_context(path.open('wb'))
            if path.suffix == '.gz':
                stream = stack.enter_context(gzip.GzipFile(filename='', mode='wb',
                    fileobj=stream, mtime=0))
            text = stack.enter_context(io.TextIOWrapper(stream, encoding='utf-8'))
            json.dump(self.catalog, text, separators=(',', ':'))
            text.write('\n')

    def report(self, out):
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        self.write(out/'catalog.json.gz')
        fields = ['kind', 'components', 'empty_components', 'multi_member_components',
                  'multi_entry_components', 'functions', 'entry_points',
                  'replaceable_components', 'replaceable_functions']
        with (out/'coverage.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(self.coverage())
        # Discovery eligibility is distinct from a compiled, loaded or executed
        # component. Retain every component, including boot-only/unbound ones.
        sizes = ['members', 'private_members', 'entry_points', 'entry_bindings',
                 'operations_tables', 'imports', 'native_only_holders', 'unbound_entries']
        facts = ['replaceable', 'boot_only', 'inline_ranges_complete', 'open_indirect_calls']
        with (out/'components.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, ['id', 'kind', *sizes, *facts], lineterminator='\n')
            writer.writeheader()
            for component in self.list():
                writer.writerow(dict(id=component['id'], kind=component['kind'],
                    **{key: len(component.get(key, [])) for key in sizes},
                    **{key: component.get(key) for key in facts}))
        if 'type_accesses' in self.catalog:
            with (out/'component-types.csv').open('w', newline='') as stream:
                fields = ['component', 'read_types', 'write_types', 'observed_writer_candidates',
                          'shared_or_unresolved_write_types', 'owned_types_complete']
                writer = csv.DictWriter(stream, fields, lineterminator='\n')
                writer.writeheader()
                for component in self.list():
                    writer.writerow(dict(component=component['id'],
                        read_types=len(component['read_type_versions']),
                        write_types=len(component['write_type_versions']),
                        **{key: len(component[key]) for key in fields[3:-1]},
                        owned_types_complete=component['owned_types_complete']))

