"""The public component lifecycle and image launcher."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import shlex
import gzip
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import uuid

RELEASE = 'https://github.com/eunomia-bpf/ebpfos/releases/latest/download/ebpfos-x86_64.tar.gz'
DEFAULT_BUNDLE = (Path('/usr/share/ebpfos') if Path('/usr/share/ebpfos/manifest.json').is_file()
                  else Path.home()/'.local/share/ebpfos/bundle')


def document(path):
    return json.loads(Path(path).read_text())


def output(value):
    print(json.dumps(value, sort_keys=True))


class Bundle:
    def __init__(self, directory):
        self.root = Path(directory).expanduser().resolve()
        self.manifest = document(self.root/'manifest.json')

    def path(self, name):
        relative = self.manifest.get('paths', {}).get(name)
        if relative is None:
            raise ValueError('bundle has no '+name+' asset')
        path = (self.root/relative).resolve()
        if not path.is_relative_to(self.root) or not path.is_file():
            raise ValueError('missing bundle member: '+name)
        return path

    def verify(self):
        for relative in self.manifest['paths'].values():
            if relative not in self.manifest['files']:
                raise ValueError('unlisted bundle path: '+relative)
        for name, expected in self.manifest['files'].items():
            path = (self.root/name).resolve()
            if not path.is_relative_to(self.root) or not path.is_file():
                raise ValueError('missing bundle file: '+name)
            with path.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            if path.stat().st_size != expected['size'] or digest != expected['sha256']:
                raise ValueError('bundle checksum mismatch: '+name)


def fetch(args):
    destination = args.bundle.expanduser().resolve()
    if destination.exists():
        raise ValueError('bundle destination exists: '+str(destination))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        work = Path(temporary)
        archive = work/'download.tar.gz'
        with urllib.request.urlopen(args.url) as source, archive.open('wb') as target:
            shutil.copyfileobj(source, target)
        unpacked = work/'bundle'
        unpacked.mkdir()
        with tarfile.open(archive) as source:
            source.extractall(unpacked, filter='data')
        bundle = Bundle(unpacked)
        bundle.verify()
        unpacked.rename(destination)
    output(dict(bundle=str(destination), files=len(bundle.manifest['files'])))


def vm(args):
    from tools.kvm_guest import guest
    bundle = Bundle(args.bundle)
    if bundle.manifest.get('rootfs_format') != 'tar':
        raise ValueError('the bundle must contain a rootfs tar payload')
    source, out = Path.cwd().resolve(), args.out.resolve()
    if out == source or source.is_relative_to(out):
        raise ValueError('--out must be outside or below the current folder')
    files = {}
    for path in source.rglob('*'):
        relative = path.relative_to(source)
        if '.git' in relative.parts or path.is_relative_to(out) or not path.is_file():
            continue
        files['workspace/'+str(relative)] = path
    out.mkdir(parents=True, exist_ok=True)
    command = args.command if args.command is not None else '/bin/busybox sh'
    launch = ('/bin/busybox --install -s /bin\n'
        '/bin/busybox mkdir -p /sys/fs/bpf /sys/fs/cgroup\n'
        '/bin/busybox mount -t bpf bpf /sys/fs/bpf\n'
        '/bin/busybox mount -t cgroup2 none /sys/fs/cgroup\n'
        'export PATH=/usr/bin:/bin\nexport PYTHONPATH=/usr/lib/ebpfos\n'
        'cd /workspace\n' +
        ('/bin/busybox sh -c '+shlex.quote(command)+' > /output/stdout 2> /output/stderr\n'
         if args.command is not None else command+'\n') +
        'status=$?\necho "$status" > /output/command.rc\nexit "$status"\n')
    def console(process, data):
        sys.stdout.write(data.decode(errors='replace'))
        sys.stdout.flush()
    guest(out/'work', out, bundle.path(args.image), files, launch, 'vm',
          memory_mib=args.memory, timeout_seconds=args.idle_timeout,
          rootfs=bundle.path('rootfs'), reserve_mib=0,
          interactive=args.command is None,
          on_serial=console if args.command is None else None, export_transport='ram')
    if args.command is not None:
        for name, stream in [('stdout',sys.stdout),('stderr',sys.stderr)]:
            stream.write(gzip.decompress((out/'vm'/(name+'.gz')).read_bytes()).decode(errors='replace'))
    print('ebpfos: guest output '+str(out), file=sys.stderr)
    return int(gzip.decompress((out/'vm/command.rc.gz').read_bytes()).strip())


def build(args):
    from runtime.link.components import iter_components
    from runtime.link.component_version import ComponentVersion
    source, separator, function = args.target.rpartition(':')
    if not separator or not function or not Path(source).is_file():
        raise ValueError('expected an existing file.c:function')
    bundle = Bundle(args.bundle)
    catalog = args.catalog or bundle.path('catalog')
    component, matches = None, 0
    for row in iter_components(catalog):
        selected = row['id'] == args.component if args.component else function in row['entry_points']
        if selected:
            component, matches = row, matches+1
            if args.component:
                break
    if matches != 1:
        raise ValueError('function selects '+str(matches)+' components; select --component')
    if function not in component['members']:
        raise ValueError('function is outside the selected component')
    destination = (args.out or Path(Path(source).stem+'.component')).resolve()
    destination.mkdir()  # Preserve earlier builds, including failed attempts.
    (destination/'component.json').write_text(json.dumps(component, indent=2)+'\n')
    ir = destination/'source.bc'
    frontend = destination/'frontend.bc'
    subprocess.run([args.clang, '-target', 'bpf', '-g', '-O1', '-fno-discard-value-names',
        '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c',
        str(Path(source).resolve()), '-o', str(frontend), *args.cflag], check=True)
    simplified = destination/'simplified.bc'
    subprocess.run([args.opt, '-passes=sroa,mem2reg,simplifycfg', str(frontend),
                    '-o', str(simplified)], check=True)
    entries = destination/'entries.txt'
    entries.write_text(''.join(name+'\n' for name in component['entry_points']))
    subprocess.run([bundle.path('driver'), '--input', simplified,
        '--entry-list', entries, '--trusted-entry', '--native-export-names',
        '--btf', bundle.path('btf'), '--out', ir], check=True)
    ComponentVersion.build(component, ir, work=destination/'build', out=destination/'version.o',
        packager=bundle.path('packager'), codegen=str(bundle.path('codegen')))
    output(dict(component=str(destination), id=component['id'], members=len(component['members'])))


@contextmanager
def state_lock(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory/'lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def library(args):
    return args.library or Bundle(args.bundle).path('library')


def publish(args):
    from runtime.link.component_version import ComponentVersion
    if args.scope == 'pid' and (args.pid is None or args.pid <= 0):
        raise ValueError('--scope pid requires --pid PID')
    if args.scope == 'cgroup' and args.cgroup is None:
        raise ValueError('--scope cgroup requires --cgroup DIRECTORY')
    if args.scope != 'pid' and args.pid is not None:
        raise ValueError('--pid requires --scope pid')
    if args.scope not in ('cgroup', 'object') and args.cgroup is not None:
        raise ValueError('--cgroup requires --scope cgroup or object')
    component = document(args.component/'component.json')
    lib = Path(library(args)).resolve()
    with state_lock(args.state):
        identity = uuid.uuid4().hex
        args.pins.mkdir(parents=True, exist_ok=True)
        pin = args.pins/identity
        with ComponentVersion(component, args.component/'version.o', library=lib) as version:
            (args.component/'verifier').mkdir(exist_ok=True)
            version.load(logs=args.component/'verifier', module=args.module)
            with version.bind(scope=args.scope, cgroup=args.cgroup, pid=args.pid, module=args.module) as link:
                try:
                    link.pin(pin)
                    record = dict(id=identity, component=component['id'], scope=args.scope,
                                  pid=args.pid, cgroup=str(args.cgroup) if args.cgroup else None,
                                  pin=str(pin), library=str(lib))
                    (args.state/(identity+'.json')).write_text(json.dumps(record)+'\n')
                except BaseException:
                    if pin.exists():
                        link.unlink(pin=pin)
                    raise
        output(record)


def listing(args):
    if args.catalog:
        from runtime.link.components import iter_components
        print('[', end='')
        separator = ''
        for row in iter_components(args.catalog):
            print(separator+json.dumps(row), end='')
            separator = ','
        print(']')
        return
    from runtime.link.component_version import ComponentLink
    with state_lock(args.state):
        records = []
        for path in sorted(args.state.glob('*.json')):
            record = document(path)
            with ComponentLink.open(record['pin'], library=record['library']) as link:
                record['kernel'] = link.info()
            records.append(record)
        output(records)


def rollback(args):
    from runtime.link.component_version import ComponentLink
    with state_lock(args.state):
        records = sorted(args.state.glob('*.json'), key=lambda p: p.stat().st_mtime_ns)
        if args.publication:
            records = [p for p in records if p.stem == args.publication]
        if not records:
            raise ValueError('no matching publication')
        path = records[-1]
        record = document(path)
        with ComponentLink.open(record['pin'], library=record['library']) as link:
            link.unlink(pin=record['pin'])
        path.unlink()
        output(dict(rolled_back=record['id']))


def parser():
    result = argparse.ArgumentParser(prog='ebpfos')
    result.add_argument('--bundle', type=Path, default=DEFAULT_BUNDLE,
                        help='release bundle or built distribution directory')
    commands = result.add_subparsers(dest='verb', required=True)
    command = commands.add_parser('fetch', help='download and verify a release bundle')
    command.add_argument('--url', default=RELEASE)
    command.set_defaults(handler=fetch)
    command = commands.add_parser('vm', help='boot a four-vCPU KVM guest with current files; return /output')
    command.add_argument('--image', choices=('aot', 'native'), default='aot')
    command.add_argument('--memory', type=int, default=2048, metavar='MIB')
    command.add_argument('--out', type=Path, default=Path('output'))
    command.add_argument('--idle-timeout', type=float, default=600)
    command.add_argument('--command', help='run a shell command and power off, returning its guest status')
    command.set_defaults(handler=vm)
    command = commands.add_parser('component').add_subparsers(dest='action', required=True).add_parser('build')
    command.add_argument('target', metavar='file.c:function')
    command.add_argument('--component', help='catalog component ID when selection is ambiguous')
    command.add_argument('--catalog', type=Path)
    command.add_argument('--out', type=Path)
    command.add_argument('--clang', default='clang-18')
    command.add_argument('--opt', default='opt-18')
    command.add_argument('--cflag', action='append', default=[])
    command.set_defaults(handler=build)
    command = commands.add_parser('publish', help='load and publish one complete component')
    command.add_argument('component', type=Path)
    command.add_argument('--scope', choices=('global', 'pid', 'cgroup', 'object'), required=True)
    command.add_argument('--pid', type=int)
    command.add_argument('--module')
    command.add_argument('--cgroup', type=Path)
    command.add_argument('--library', type=Path)
    command.set_defaults(handler=publish)
    command = commands.add_parser('list', help='read published kernel links or a compiler catalog')
    command.add_argument('--catalog', type=Path)
    command.set_defaults(handler=listing)
    command = commands.add_parser('rollback', help='detach a publication, restoring the original')
    command.add_argument('publication', nargs='?', help='publication ID; defaults to the most recent')
    command.set_defaults(handler=rollback)
    for name in ('publish', 'list', 'rollback'):
        commands.choices[name].add_argument('--state', type=Path, default=Path('/run/ebpfos'))
    commands.choices['publish'].add_argument('--pins', type=Path, default=Path('/sys/fs/bpf/ebpfos'))
    return result


def main(arguments=None):
    args = parser().parse_args(arguments)
    try:
        return args.handler(args) or 0
    except (OSError, ValueError, tarfile.TarError, subprocess.CalledProcessError) as error:
        print('ebpfos: '+str(error), file=sys.stderr)
        return 1