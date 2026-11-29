"""Read the compiler's component catalog through the shared RT command/library.

The catalog is a discovery result. It does not stand in for link-time checks or
the entry-replacement bpf_link. No existing journal is modified by listing it.
"""
import argparse
import csv
import gzip
import io
import json
from contextlib import ExitStack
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


def main(arguments=None):
    parser = argparse.ArgumentParser(description='Manage component catalogs, BPF objects and entry links.')
    commands = parser.add_subparsers(dest='command', required=True)
    discover = commands.add_parser('discover')
    discover.add_argument('--ir', type=Path, help='Supplied original IR, optionally a seed for configured caller intake')
    discover.add_argument('--build', type=Path, help='Configured Native build; derive caller units from its image archive')
    discover.add_argument('--source-tree', type=Path, help='Original source tree if its saved location moved')
    discover.add_argument('--reader', type=Path, help='Existing shared component reader')
    discover.add_argument('--source-module', type=Path, action='append', default=[], help='Additional original Source module in the matching native image')
    discover.add_argument('--image', type=Path, required=True)
    discover.add_argument('--work', type=Path, required=True)
    discover.add_argument('--out', type=Path, required=True)
    discover.add_argument('--remarks', type=Path, action='append', default=[])
    discover.add_argument('--after-initmem', action='store_true')
    discover.add_argument('--task-view', action='store_true', help='Use actual syscall-table task bindings as component entries')
    discover.add_argument('--per-view-change', action='append', default=[],
                          help='changed Source member; derive its caller paths to existing binding holders')
    discover.add_argument('--type-btf', type=Path, help='Original native BTF for production ownership analysis')
    sources = commands.add_parser('discover-users', help='Compile layout users from every configured archive member')
    for name in ['build', 'archive', 'plugin', 'work', 'out']:
        sources.add_argument('--'+name, type=Path, required=True)
    sources.add_argument('--source-tree', type=Path)
    sources.add_argument('--type', dest='types', action='append', default=[], help='Optional record filter; default reads all source records')
    epoch = commands.add_parser('plan-epoch', help='Include source layout users and their containing entries')
    epoch.add_argument('--catalog', type=Path, required=True)
    epoch.add_argument('--inventory', type=Path, required=True)
    epoch.add_argument('--source-users', type=Path, action='append', required=True)
    epoch.add_argument('--type', dest='types', action='append', help='Changed records; --owned defaults to every catalog-owned record')
    epoch.add_argument('--out', type=Path, required=True)
    epoch.add_argument('--owned', action='store_true', help='Require a source owner for every changed type')
    epoch.add_argument('--population-users', type=Path,
                       help='JSON mapping of changed type to original source allocation/free or other lifetime users')
    listing = commands.add_parser('list')
    listing.add_argument('--catalog', type=Path)
    listing.add_argument('--kind')
    listing.add_argument('--name')
    listing.add_argument('--component')
    listing.add_argument('--link-pin', type=Path)
    listing.add_argument('--version-pin', type=Path)
    listing.add_argument('--library', type=Path)
    for operation in ['load', 'link', 'bind', 'update', 'unload']:
        command = commands.add_parser(operation)
        command.add_argument('--catalog', type=Path, required=True)
        command.add_argument('--component', required=True)
        command.add_argument('--library', type=Path)
        if operation == 'load':
            inputs = command.add_mutually_exclusive_group(required=True)
            inputs.add_argument('--object', type=Path)
            inputs.add_argument('--ir', type=Path, help='Compiler-produced BPF IR to package')
            inputs.add_argument('--native-source', type=Path, help='Source build description')
            inputs.add_argument('--native-bundle', type=Path, help='Prepared native component directory')
            command.add_argument('--work', type=Path)
            command.add_argument('--out', type=Path)
            command.add_argument('--prepare-only', action='store_true')
            command.add_argument('--logs', type=Path)
            command.add_argument('--module')
            command.add_argument('--pin', type=Path)
        else:
            command.add_argument('--version-pin', type=Path, required=True)
        if operation in ['link', 'bind']:
            command.add_argument('--pin', type=Path, required=True)
            command.add_argument('--module')
            command.add_argument('--epoch', action='store_true', help='Create an owned-layout epoch link')
        if operation == 'bind':
            command.add_argument('--scope', choices=['global', 'cgroup', 'object'], default='global')
            command.add_argument('--cgroup', type=Path)
        if operation == 'update':
            command.add_argument('--link-pin', type=Path, required=True)
            command.add_argument('--expected-version-pin', type=Path)
            command.add_argument('--migration-member')
            command.add_argument('--reverse-member')
            command.add_argument('--migration-version-pin', type=Path,
                                 help='Retained callback version; defaults to the new version')
            command.add_argument('--migration-component',
                                 help='Callback component in the catalog; requires --migration-version-pin')
        if operation == 'unload':
            command.add_argument('--native-bundle', type=Path,
                                 help='Also remove its source-built module after retirement')
    unlink = commands.add_parser('unlink')
    unlink.add_argument('--link-pin', type=Path, required=True)
    unlink.add_argument('--library', type=Path)
    args = parser.parse_args(arguments)
    if args.command == 'discover-users':
        from runtime.link.layout_sources import scan_archive
        result = scan_archive(args.build, args.archive, args.types, plugin=args.plugin,
                              source_tree=args.source_tree, out=args.work)
        data = (json.dumps(result, indent=2)+'\n').encode()
        args.out.write_bytes(gzip.compress(data, mtime=0) if args.out.suffix == '.gz' else data)
        return
    if args.command == 'discover':
        catalog=Components.discover(args.ir, args.image, work=args.work, remarks=args.remarks,
                                    after_initmem=args.after_initmem, changed_members=args.per_view_change,
                                    build=args.build,source_tree=args.source_tree,reader=args.reader,task_view=args.task_view,source_modules=args.source_module)
        if args.type_btf:
            catalog=catalog.with_owned_types(catalog.catalog.get('source_ir',args.ir),args.type_btf,work=args.work/'ownership')
        catalog.write(args.out)
        return
    if args.command == 'plan-epoch':
        from runtime.link.layout_users import publication, owned_publication
        from runtime.link.link_units import read
        prepare=owned_publication if args.owned else publication
        plan = prepare(Components.open(args.catalog).catalog,
                           [read(path) for path in args.source_users], read(args.inventory), args.types,
                           population_users=read(args.population_users) if args.population_users else None)
        data = (json.dumps(plan, indent=2)+'\n').encode()
        args.out.write_bytes(gzip.compress(data, mtime=0) if args.out.suffix == '.gz' else data)
        print(json.dumps(plan))
        return
    from runtime.link.component_version import ComponentVersion, ComponentLink
    from runtime.link.native_component import NativeComponent
    try:
        if args.command == 'unlink':
            with ComponentLink.open(args.link_pin, library=args.library) as link:
                link.unlink(pin=args.link_pin)
            print(json.dumps(dict(unlinked=True)))
            return
        if args.command == 'list' and args.link_pin:
            with ComponentLink.open(args.link_pin, library=args.library) as link:
                print(json.dumps(link.info()))
            return
        catalog = Components.open(args.catalog)
        if args.command == 'list' and not args.version_pin:
            print(json.dumps(catalog.get(args.name) if args.name else catalog.list(kind=args.kind)))
            return
        component = catalog.get(args.component)
        native = None
        if args.command == 'load':
            if args.ir:
                args.object = ComponentVersion.build(component, args.ir, work=args.work, out=args.out)
            if args.native_source:
                native = NativeComponent.build(component, args.native_source, work=args.work, out=args.out)
            elif args.native_bundle:
                native = NativeComponent(args.native_bundle)
            if args.prepare_only:
                if args.ir:
                    with ComponentVersion(component, args.object, library=args.library) as version:
                        print(json.dumps(dict(component=component['id'], object=str(args.object),
                                              verification=version.verification())))
                    return
                print(json.dumps(dict(component=component['id'], native_module=native.module,
                                      bundle=str(native.directory), staged_native=len(native.document['versions'][0]['entries']))))
                return
        if args.command == 'unload' and args.native_bundle and not args.version_pin.exists():
            NativeComponent(args.native_bundle).uninstall(library=args.library, wait=10)
            print(json.dumps(dict(unpinned=True, native_unloaded=True)))
            return
        path = args.object if args.command == 'load' else args.version_pin
        owner = (native.load(component, library=args.library, logs=args.logs, module=args.module, pin=args.pin)
                 if native else ComponentVersion(component, path, library=args.library, pinned=args.command != 'load'))
        with owner as version:
            if args.command == 'load' and native is None:
                version.load(logs=args.logs, module=args.module).pin(args.pin)
            elif args.command in ['link', 'bind']:
                with version.bind(scope=getattr(args, 'scope', 'global'), module=args.module,
                                  cgroup=getattr(args, 'cgroup', None), epoch=args.epoch) as link:
                    link.pin(args.pin)
                    print(json.dumps(link.info()))
                return
            elif args.command == 'update':
                with ComponentLink.open(args.link_pin, library=args.library) as link:
                    from contextlib import ExitStack
                    with ExitStack() as stack:
                        previous = (stack.enter_context(ComponentVersion(component, args.expected_version_pin,
                                    library=args.library, pinned=True)) if args.expected_version_pin else None)
                        callback_component = catalog.get(args.migration_component) if args.migration_component else component
                        callbacks = (stack.enter_context(ComponentVersion(callback_component, args.migration_version_pin,
                                     library=args.library, pinned=True)) if args.migration_version_pin else version)
                        migration = callbacks.program_fd(args.migration_member) if args.migration_member else None
                        reverse = callbacks.program_fd(args.reverse_member) if args.reverse_member else None
                        link.update(version, expected=previous, migration=migration, reverse=reverse)
                    print(json.dumps(link.info()))
                return
            elif args.command == 'unload':
                version.unpin(args.version_pin)
                if args.native_bundle:
                    version.close()
                    NativeComponent(args.native_bundle).uninstall(library=args.library, wait=10)
                print(json.dumps(dict(unpinned=True, **({'native_unloaded': True} if args.native_bundle else {}))))
                return
            programs = version.programs()
            print(json.dumps(dict(component=component['id'], libbpf=version.libbpf_version,
                                 staged_native=version.verification()['native_members'],
                                 verification=version.verification(), members=version.members(),
                                 programs=programs, tables=version.tables())))
    except OSError as error:
        print(json.dumps(dict(errno=error.errno, error=str(error))), file=sys.stderr)
        raise SystemExit(1) from error
