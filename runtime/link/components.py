"""Read the compiler's component catalog through the shared RT command/library.

The catalog is a discovery result. It does not stand in for link-time checks or
the entry-replacement bpf_link. No existing journal is modified by listing it.
"""
import argparse
import csv
import gzip
import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Components:
    def __init__(self, catalog):
        self.catalog = catalog

    @classmethod
    def open(cls, path):
        path = Path(path)
        data = path.read_bytes()
        return cls(json.loads(gzip.decompress(data) if path.suffix == '.gz' else data))

    @classmethod
    def discover(cls, ir, *, work, source_root=None, kbuild_source=None, kbuild_config=None,
                 kbuild_arch='x86', btf=None, elf=None):
        """Run the LLVM analysis; keep generated tools on the node disk."""
        work = Path(work).resolve()
        work.mkdir(parents=True, exist_ok=True)
        source = ROOT/'tools/componentizer/discovery/image.cpp'
        tool = work/'component-discovery'
        flags = shlex.split(subprocess.check_output([
            'llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
            '--libs', 'core', 'irreader', 'support'], text=True))
        subprocess.run(['clang++-18', '-O2', source, ROOT/'tools/ownership/btf_model.cpp',
                        '-I'+str(ROOT/'kernel/tools/lib'), *flags, '-std=c++17',
                        '-l:libbpf.so.1', '-lelf', '-lz', '-o', tool], check=True)
        command = [str(tool), str(Path(ir).resolve())]
        if bool(btf) != bool(elf):
            raise ValueError('type discovery requires both BTF and its native ELF')
        if btf:
            # Reuse the existing LLVM field analysis; Python only runs tools.
            plugin = work/'ownership.so'
            plugin_flags = shlex.split(subprocess.check_output([
                'llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
                '--libs', 'core', 'analysis', 'passes'], text=True))
            subprocess.run(['clang++-18', '-O2', '-fPIC', '-shared',
                            ROOT/'tools/ownership/ir_pass.cpp', *plugin_flags,
                            '-Wl,-z,defs', '-o', plugin], check=True)
            # A fresh directory prevents records from a previous image being
            # read together with this one. Keep each diagnostic inventory.
            facts = Path(tempfile.mkdtemp(prefix='type-facts-', dir=work))
            env = dict(os.environ, E2_WHOLE_IR='1', E2_OWNERSHIP_DIR=str(facts))
            for name in ['E2_INSTRUMENT', 'E2_SYNC_INSTRUMENT']:
                env.pop(name, None)
            subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin),
                            '-passes=default<O0>', '-disable-output', str(Path(ir).resolve())],
                           env=env, check=True)
            command += ['--type-facts', str(facts), '--btf', str(Path(btf).resolve()),
                        '--elf', str(Path(elf).resolve())]
        if source_root:
            command += ['--source-root', str(source_root).rstrip('/')]
        if kbuild_source:
            if not kbuild_config:
                raise ValueError('Kbuild discovery requires the configured image .config')
            command += ['--kbuild-source', str(Path(kbuild_source).resolve()),
                        '--kbuild-config', str(Path(kbuild_config).resolve()),
                        '--kbuild-work', str(work/'kbuild'), '--kbuild-arch', kbuild_arch]
        return cls(json.loads(subprocess.check_output(command)))

    def list(self, *, kind=None):
        return [c for c in self.catalog['components'] if kind is None or c['kind'] == kind]

    def get(self, name):
        return next(c for c in self.list() if c['id'] == name)

    def coverage(self):
        rows = []
        for kind in sorted({c['kind'] for c in self.list()}):
            components = self.list(kind=kind)
            replaceable = [c for c in components if c['replaceable']]
            rows.append(dict(kind=kind, components=len(components),
                             empty_components=sum(not c['members'] for c in components),
                             functions=len({f for c in components for f in c['members']}),
                             entry_points=len({f for c in components for f in c['entry_points']}),
                             replaceable_components=len(replaceable),
                             replaceable_functions=len({f for c in replaceable for f in c['members']})))
        return rows

    def write(self, path):
        path = Path(path)
        data = (json.dumps(self.catalog, separators=(',', ':')) + '\n').encode()
        path.write_bytes(gzip.compress(data, mtime=0) if path.suffix == '.gz' else data)

    def report(self, out):
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        self.write(out/'catalog.json.gz')
        fields = ['kind', 'components', 'empty_components', 'functions', 'entry_points',
                  'replaceable_components', 'replaceable_functions']
        with (out/'coverage.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(self.coverage())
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
    parser = argparse.ArgumentParser(description='Discover components and manage component BPF objects.')
    commands = parser.add_subparsers(dest='command', required=True)
    discover = commands.add_parser('discover')
    discover.add_argument('--ir', type=Path, required=True)
    discover.add_argument('--source-root')
    discover.add_argument('--kbuild-source', type=Path)
    discover.add_argument('--kbuild-config', type=Path)
    discover.add_argument('--kbuild-arch', default='x86')
    discover.add_argument('--btf', type=Path, help='Include observed type users and BTF layout versions')
    discover.add_argument('--elf', type=Path, help='Native ELF corresponding to --btf')
    discover.add_argument('--work', type=Path, required=True)
    discover.add_argument('--out', type=Path, required=True)
    listing = commands.add_parser('list')
    listing.add_argument('--catalog', type=Path)
    listing.add_argument('--kind', choices=['operations', 'syscalls', 'object', 'subsystem', 'kconfig'])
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
    if args.command == 'update' and args.migration_component and not args.migration_version_pin:
        parser.error('--migration-component requires --migration-version-pin')
    if args.command == 'discover':
        catalog = Components.discover(args.ir, work=args.work, source_root=args.source_root,
                                      kbuild_source=args.kbuild_source, kbuild_config=args.kbuild_config,
                                      kbuild_arch=args.kbuild_arch, btf=args.btf, elf=args.elf)
        catalog.report(args.out)
        print(json.dumps(catalog.coverage()))
    else:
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
            if not args.catalog:
                parser.error('--catalog is required to list components or versions')
            catalog = Components.open(args.catalog)
            if args.command == 'list' and not args.version_pin:
                print(json.dumps(catalog.get(args.name) if args.name else catalog.list(kind=args.kind)))
                return
            if not args.component:
                parser.error('--component is required for a version')
            component = catalog.get(args.component)
            native = None
            if args.command == 'load':
                if args.ir:
                    if not args.work or not args.out:
                        parser.error('--ir requires --work and --out')
                    args.object = ComponentVersion.build(component, args.ir, work=args.work, out=args.out)
                if args.prepare_only and not (args.native_source or args.ir):
                    parser.error('--prepare-only requires --native-source or --ir')
                if args.native_source:
                    if not args.work or not args.out:
                        parser.error('--native-source requires --work and --out')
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
                if not args.pin:
                    parser.error('--pin is required to load a version')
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
