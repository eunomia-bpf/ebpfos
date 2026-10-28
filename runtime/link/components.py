"""Read the compiler's component catalog through the shared RT command/library.

The catalog is a discovery result. It does not stand in for link-time checks or
the entry-replacement bpf_link. No existing journal is modified by listing it.
"""
import argparse
import csv
import gzip
import json
import shlex
import subprocess
import sys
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
                 kbuild_arch='x86'):
        """Run the LLVM analysis; keep generated tools on the node disk."""
        work = Path(work).resolve()
        work.mkdir(parents=True, exist_ok=True)
        source = ROOT/'tools/componentizer/discovery/image.cpp'
        tool = work/'component-discovery'
        flags = shlex.split(subprocess.check_output([
            'llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
            '--libs', 'core', 'irreader', 'support'], text=True))
        subprocess.run(['clang++-18', '-O2', source, *flags, '-std=c++17', '-o', tool], check=True)
        command = [str(tool), str(Path(ir).resolve())]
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


def main(arguments=None):
    parser = argparse.ArgumentParser(description='Discover components and manage component BPF objects.')
    commands = parser.add_subparsers(dest='command', required=True)
    discover = commands.add_parser('discover')
    discover.add_argument('--ir', type=Path, required=True)
    discover.add_argument('--source-root')
    discover.add_argument('--kbuild-source', type=Path)
    discover.add_argument('--kbuild-config', type=Path)
    discover.add_argument('--kbuild-arch', default='x86')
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
            command.add_argument('--object', type=Path, required=True)
            command.add_argument('--logs', type=Path)
            command.add_argument('--module')
            command.add_argument('--pin', type=Path, required=True)
        else:
            command.add_argument('--version-pin', type=Path, required=True)
        if operation in ['link', 'bind']:
            command.add_argument('--pin', type=Path, required=True)
            command.add_argument('--module')
        if operation == 'bind':
            command.add_argument('--scope', choices=['global', 'cgroup', 'object'], default='global')
            command.add_argument('--cgroup', type=Path)
        if operation == 'update':
            command.add_argument('--link-pin', type=Path, required=True)
            command.add_argument('--expected-version-pin', type=Path)
    unlink = commands.add_parser('unlink')
    unlink.add_argument('--link-pin', type=Path, required=True)
    unlink.add_argument('--library', type=Path)
    args = parser.parse_args(arguments)
    if args.command == 'discover':
        catalog = Components.discover(args.ir, work=args.work, source_root=args.source_root,
                                      kbuild_source=args.kbuild_source, kbuild_config=args.kbuild_config,
                                      kbuild_arch=args.kbuild_arch)
        catalog.report(args.out)
        print(json.dumps(catalog.coverage()))
    else:
        from runtime.link.component_version import ComponentVersion, ComponentLink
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
            path = args.object if args.command == 'load' else args.version_pin
            with ComponentVersion(component, path, library=args.library,
                                  pinned=args.command != 'load') as version:
                if args.command == 'load':
                    version.load(logs=args.logs, module=args.module).pin(args.pin)
                elif args.command in ['link', 'bind']:
                    with version.bind(scope=getattr(args, 'scope', 'global'), module=args.module,
                                      cgroup=getattr(args, 'cgroup', None)) as link:
                        link.pin(args.pin)
                        print(json.dumps(link.info()))
                    return
                elif args.command == 'update':
                    with ComponentLink.open(args.link_pin, library=args.library) as link:
                        if args.expected_version_pin:
                            with ComponentVersion(component, args.expected_version_pin,
                                                  library=args.library, pinned=True) as previous:
                                link.update(version, expected=previous)
                        else:
                            link.update(version)
                        print(json.dumps(link.info()))
                    return
                elif args.command == 'unload':
                    version.unpin(args.version_pin)
                    print(json.dumps(dict(unpinned=True)))
                    return
                programs = version.programs()
                print(json.dumps(dict(component=component['id'], libbpf=version.libbpf_version,
                                     staged_native=sum(p['staged'] for p in programs), programs=programs, tables=version.tables())))
        except OSError as error:
            print(json.dumps(dict(errno=error.errno, error=str(error))), file=sys.stderr)
            raise SystemExit(1) from error
