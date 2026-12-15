"""The public component lifecycle and image launcher."""
import argparse
from contextlib import contextmanager
import fcntl
from itertools import islice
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

RELEASE = 'https://github.com/eunomia-bpf/ebpfos/releases/download/v0.1.0/ebpfos-x86_64.tar.gz'
DEFAULT_BUNDLE = (Path('/usr/share/ebpfos') if Path('/usr/share/ebpfos/manifest.json').is_file()
                  else Path.home()/'.local/share/ebpfos/bundle')


def document(path):
    return json.loads(Path(path).read_text())


def output(value):
    print(json.dumps(value, sort_keys=True), flush=True)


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
            if path.stat().st_size != expected['size']:
                raise ValueError('bundle size mismatch: '+name)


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


SETUP = ('/bin/busybox --install -s /bin\n'
    '/bin/busybox mkdir -p /sys/fs/bpf /sys/fs/cgroup\n'
    '/bin/busybox mount -t bpf bpf /sys/fs/bpf\n'
    '/bin/busybox mount -t cgroup2 none /sys/fs/cgroup\n'
    'export PATH=/usr/local/bin:/usr/bin:/bin\nexport PYTHONPATH=/usr/lib/ebpfos\n'
    # The release relocates clang-18 to /usr/bin but keeps its built-in headers under llvm-18.
    'if [ -d /usr/lib/llvm-18/lib/clang ] && [ ! -e /usr/lib/clang ]; then\n'
    '  /bin/busybox ln -s llvm-18/lib/clang /usr/lib/clang\n'
    'fi\n'
    'cd /workspace\n')

# Every shard is one image-link process: it loads its objects, publishes them through one
# machine-wide entry link and keeps them published until /tmp/release appears. The shards
# stay published side by side while the command runs.
PUBLISH = r'''mark() {
 echo "$1 $(cut -d' ' -f1 /proc/uptime) $(grep -E '^(MemTotal|MemAvailable|Slab|SUnreclaim|VmallocUsed):' /proc/meminfo | tr -s ' ' | tr '\n' ' ')" | tee -a /output/progress.txt
}
mark boot
for plan in /plan/shard-*.tsv; do
 name=${plan##*/}; name=${name%.tsv}
 image-link --result /output/$name.json --load-verified-tiers --keep-native $plan -- /bin/sh -c 'while [ ! -e /tmp/release ]; do sleep 1; done' > /output/$name.out 2>&1 &
 pid=$!
 until grep -q '"publication_attempted":true' /output/$name.json 2>/dev/null || ! kill -0 $pid 2>/dev/null; do sleep 1; done
 mark $name
done
mark published
bpftool prog show > /output/prog-show.txt 2>&1
mark listed
/bin/busybox sh -c COMMAND > /output/stdout 2> /output/stderr
echo $? > /output/command.rc
mark checked
: > /tmp/release
wait
mark restored
'''


def plan_check(plan):
    """Host dry run: the plan is whole before a guest boots it."""
    summary = document(plan/'plan.json')
    members, size = set(), (plan/'plan.json').stat().st_size
    for shard in summary['shards']:
        lines = (plan/shard['plan']).read_text().splitlines()
        if len(lines) != shard['definitions']:
            raise ValueError('shard size differs from plan.json: '+shard['plan'])
        for line in lines:
            fields = line.split('\t')
            if len(fields) < 5 or fields[3] not in ('verified', 'trusted'):
                raise ValueError('bad plan line in '+shard['plan']+': '+line[:80])
            members.update(name for name in (fields[0], fields[4]) if name != '-')
        size += (plan/shard['plan']).stat().st_size
    for name in sorted(members):
        path = plan/name
        if not path.is_file():
            raise ValueError('missing plan member: '+name)
        size += path.stat().st_size
        if name.startswith('object-') and path.open('rb').read(2) != b'\x1f\x8b':
            raise ValueError('object is not packed: '+name)
    if sum(shard['definitions'] for shard in summary['shards']) != summary['definitions']:
        raise ValueError('shards do not add up to the plan')
    return dict(summary, members=len(members), bytes=size)


def publish_summary(raw):
    """What the guest recorded: programs loaded per tier, publication, restoration, time, memory."""
    def read(name):
        return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
    shards, totals = {}, dict(verified=0, trusted=0, linked=0, restored=0, refused=0, pipeline_bugs=0)
    for path in sorted(raw.glob('shard-*.json.gz')):
        receipt = json.loads(gzip.decompress(path.read_bytes()))
        shards[path.name.removesuffix('.json.gz')] = dict(returncode=receipt['returncode'],
            loaded=receipt['loaded_programs'], linked=receipt['linked_entries'],
            restored=receipt['restored_entries'], functions=receipt['function_counts'])
        totals['verified'] += receipt['loaded_programs']['verified']
        totals['trusted'] += receipt['loaded_programs']['trusted']
        totals['linked'] += receipt['linked_entries']
        totals['restored'] += receipt['restored_entries']
        totals['refused'] += receipt['refused']
        totals['pipeline_bugs'] += receipt['pipeline_bugs']
    marks = [line.split() for line in read('progress.txt').splitlines()]
    return dict(totals=totals, shards=shards, marks=marks, command_rc=int(read('command.rc')))


def vm(args):
    from tools.kvm_guest import guest
    bundle = Bundle(args.bundle)
    if bundle.manifest.get('rootfs_format') != 'tar':
        raise ValueError('the bundle must contain a rootfs tar payload')
    plan = args.publish_image.resolve() if args.publish_image else None
    if args.dry_run and not plan:
        raise ValueError('--dry-run needs --publish-image')
    image = args.kernel_image.resolve() if args.kernel_image else bundle.path(args.image)
    if args.library and not args.library.is_file():
        raise ValueError(f'--library needs a component library file: {args.library}')
    if plan:
        summary = plan_check(plan)
        image.stat()
        bundle.path('rootfs')
        if args.dry_run:
            output(summary)
            return 0
    source, out = Path.cwd().resolve(), args.out.resolve()
    if out == source or source.is_relative_to(out):
        raise ValueError('--out must be outside or below the current folder')
    files = {}
    if args.library:
        files['usr/share/ebpfos/libcomponent.so'] = args.library.resolve()
    for path in source.rglob('*'):
        relative = path.relative_to(source)
        if '.git' in relative.parts or path.is_relative_to(out) or not path.is_file():
            continue
        files['workspace/'+str(relative)] = path
    for path in (sorted(plan.iterdir()) if plan else []):
        files['plan/'+path.name] = path
    if args.current_cli:
        import elftools
        root = Path(__file__).resolve().parents[1]
        # Keep the host packages together, separate from the release's Python modules.
        for package in (root/'runtime', root/'tools', Path(elftools.__file__).parent):
            for path in package.rglob('*.py'):
                files['usr/lib/ebpfos-current/'+str(path.relative_to(package.parent))] = path
    out.mkdir(parents=True, exist_ok=True)
    command = args.command if args.command is not None else ('true' if plan else '/bin/busybox sh')
    setup = SETUP + ('export PYTHONPATH=/usr/lib/ebpfos-current\n' if args.current_cli else '')
    if plan:
        launch = setup+PUBLISH.replace('COMMAND', shlex.quote(command))+'exit "$(cat /output/command.rc)"\n'
    else:
        launch = (setup +
            ('/bin/busybox sh -c '+shlex.quote(command)+' > /output/stdout 2> /output/stderr\n'
             if args.command is not None else command+'\n') +
            'status=$?\necho "$status" > /output/command.rc\nexit "$status"\n')
    def console(process, data):
        sys.stdout.write(data.decode(errors='replace'))
        sys.stdout.flush()
    guest(out/'work', out, image, files, launch, 'vm',
          memory_mib=args.memory, timeout_seconds=args.idle_timeout,
          rootfs=bundle.path('rootfs'), reserve_mib=0,
          interactive=args.command is None and not plan,
          on_serial=console if args.command is None or plan else None, export_transport='ram')
    if args.command is not None or plan:
        for name, stream in [('stdout',sys.stdout),('stderr',sys.stderr)]:
            stream.write(gzip.decompress((out/'vm'/(name+'.gz')).read_bytes()).decode(errors='replace'))
    if plan:
        output(publish_summary(out/'vm'))
    print('ebpfos: guest output '+str(out), file=sys.stderr)
    return int(gzip.decompress((out/'vm/command.rc.gz').read_bytes()).strip())


def catalog_rows(path):
    """A previous build directory carries the selected catalog row."""
    from runtime.link.components import iter_components
    if path.is_dir():
        return (document(path/'component.json'),)
    return iter_components(path)


def build_input(path, label):
    if not path.is_file():
        raise ValueError(f'{label} needs an existing file: {path}')
    # Surface open errors before reserving the output. The compiler reads the contents.
    with path.open('rb'):
        return path


def build_tool(name):
    path = shutil.which(str(name))
    if path is None:
        raise ValueError(f'cannot find executable for component build: {name}')
    return path


def build(args):
    from runtime.link.component_version import ComponentVersion
    source, separator, function = args.target.rpartition(':')
    if not separator or not function or not source:
        raise ValueError('expected an existing file.c:function')
    if args.component == '':
        raise ValueError('empty --component ID. Omit --component to select by entry point')
    source = build_input(Path(source), 'component source')
    bundle = Bundle(args.bundle)
    catalog = args.catalog or bundle.path('catalog')
    # A full image catalog can take longer to scan than the build itself.
    # Resolve paths first, but only create the output after selecting a row.
    destination = (args.out or Path(source.stem+'.component')).resolve()
    conflict = f'output already exists: {destination}. Use --out with a new directory'
    if destination.exists():
        raise ValueError(conflict)
    btf = build_input(args.btf or bundle.path('btf'), '--btf')
    driver = build_tool(bundle.path('driver'))
    packager = build_tool(bundle.path('packager'))
    codegen = build_tool(bundle.path('codegen'))
    clang, opt = build_tool(args.clang), build_tool(args.opt)

    component, matches, entries, holders = None, 0, [], []
    for row in catalog_rows(catalog):
        entry = function in row['entry_points']
        if entry and len(entries) < 5:
            entries.append(row['id'])
        if not entry and len(holders) < 5 and function in row['members']:
            holders.append(row['id'])
        selected = row['id'] == args.component if args.component else entry
        if selected:
            component, matches = row, matches+1
            if args.component:
                break
    if not matches:
        if args.component:
            message = f'component {args.component} not found in {catalog}'
            candidates = entries or holders
            if len(candidates) == 1:
                message += f'. For {function} try --component {candidates[0]}'
            elif candidates:
                message += f'. For {function} choose one with --component: '+', '.join(candidates)
            raise ValueError(message)
        if holders:
            raise ValueError(f'{function} is a private member of '+', '.join(holders)
                             +'. Select its owner with --component')
        raise ValueError(f'{function} not found in {catalog}. Check the function name and --catalog')
    if matches > 1:
        raise ValueError(f'{function} selects {matches} components. Choose one with --component: '
                         +', '.join(entries))
    if function not in component['members']:
        raise ValueError(f"{function} is outside the selected component {component['id']} in {catalog}")

    try:
        destination.mkdir(parents=True)
    except FileExistsError:
        # Another build can claim this name during catalog selection.
        raise ValueError(conflict) from None
    (destination/'component.json').write_text(json.dumps(component, indent=2)+'\n')
    ir = destination/'source.bc'
    frontend = destination/'frontend.bc'
    subprocess.run([clang, '-target', 'bpf', '-g', '-O1', '-fno-discard-value-names',
        '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c',
        str(source.resolve()), '-o', str(frontend), *args.cflag], check=True)
    simplified = destination/'simplified.bc'
    subprocess.run([opt, '-passes=sroa,mem2reg,simplifycfg', str(frontend),
                    '-o', str(simplified)], check=True)
    entries = destination/'entries.txt'
    entries.write_text(''.join(name+'\n' for name in component['entry_points']))
    subprocess.run([driver, '--input', simplified,
        '--entry-list', entries, '--trusted-entry', '--native-export-names',
        '--btf', btf, '--out', ir], check=True)
    ComponentVersion.build(component, ir, work=destination/'build', out=destination/'version.o',
        packager=packager, codegen=codegen)
    output(dict(component=str(destination), id=component['id'], members=len(component['members'])))


@contextmanager
def state_lock(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory/'lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def library(args):
    return args.library or Bundle(args.bundle).path('library')


def entry_tiers(version):
    tiers = dict.fromkeys(version.component['entry_points'])
    try:
        for program in version.programs():
            tiers[program['member']] = program.get('tier')
    except OSError:
        pass  # Optional metadata must not change the load verdict.
    return tiers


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
    if args.field_requests is not None and args.policy != 'safe':
        raise ValueError('--field-requests requires --safe')
    component = document(args.component/'component.json')
    lib = Path(library(args)).resolve()
    with state_lock(args.state):
        identity = uuid.uuid4().hex
        args.pins.mkdir(parents=True, exist_ok=True)
        pin = args.pins/identity
        with ComponentVersion(component, args.component/'version.o', library=lib, policy=args.policy) as version:
            logs = args.component/'verifier'/identity
            logs.mkdir(mode=0o700, parents=True)
            try:
                version.load(logs=logs, module=args.module, field_requests=args.field_requests)
            except OSError as error:
                raise OSError(error.errno, f'{error.strerror} (verifier log directory {logs})') from error
            tiers = entry_tiers(version)
            kinds = set(tiers.values())
            tier = None
            if kinds and None not in kinds:
                tier = kinds.pop() if len(kinds) == 1 else 'mixed'
            with version.bind(scope=args.scope, cgroup=args.cgroup, pid=args.pid, module=args.module) as link:
                try:
                    link.pin(pin)
                    record = dict(id=identity, component=component['id'], scope=args.scope,
                                  policy=args.policy, tier=tier, entry_tiers=tiers,
                                  rollback=dict(publication=identity),
                                  pid=args.pid, cgroup=str(args.cgroup.absolute()) if args.cgroup else None,
                                  pin=str(pin.absolute()), library=str(lib))
                    (args.state/(identity+'.json')).write_text(json.dumps(record)+'\n')
                except BaseException:
                    if pin.exists():
                        link.unlink(pin=pin)
                    raise
        output(record)


def publication_paths(args):
    """Match IDs as literal names before reading records or opening their links."""
    return (path for path in args.state.glob('*.json')
            if args.publication is None or path.stem == args.publication)


def listing(args):
    if args.catalog:
        rows = catalog_rows(args.catalog)
        if args.entry is not None:
            rows = (row for row in rows if args.entry in row['entry_points'])
        start = args.offset or 0
        if start < 0 or (args.limit is not None and args.limit < 1):
            raise ValueError('--offset must be nonnegative and --limit must be positive')
        page = islice(rows, start, None if args.limit is None else start + args.limit)
        print('[', end='')
        separator = ''
        for row in page:
            if args.summary:
                row = dict(id=row['id'], entry_points=row['entry_points'])
            print(separator+json.dumps(row), end='')
            separator = ','
        print(']')
        return
    if args.summary or any(value is not None for value in (args.entry, args.offset, args.limit)):
        raise ValueError('--entry, --offset, --limit and --summary require --catalog')
    from runtime.link.component_version import ComponentLink
    with state_lock(args.state):
        records = []
        for path in sorted(publication_paths(args)):
            record = document(path)
            with ComponentLink.open(record['pin'], library=record['library']) as link:
                record['kernel'] = link.info()
            records.append(record)
        output(records)


def rollback(args):
    from runtime.link.component_version import ComponentLink
    with state_lock(args.state):
        records = sorted(publication_paths(args), key=lambda p: p.stat().st_mtime_ns)
        if not records:
            raise ValueError('no matching publication')
        path = records[-1]
        record = document(path)
        with ComponentLink.open(record['pin'], library=record['library']) as link:
            link.unlink(pin=record['pin'])
        path.unlink()
        output(dict(rolled_back=record['id']))


CATALOG_HELP = 'catalog file, saved full list page or previous component build directory'

# Run each subcommand in a child so compiler output stays off the protocol stream.
TOOLS = {
    'fetch': ('Download the release bundle to --bundle and check member sizes.',
              dict(url=('string', 'release archive URL; defaults to the v0.1.0 release')), []),
    'component_build': ('Build one component version from file.c:function against the bundle.',
              dict(target=('string', 'existing file.c:function'),
                   component=('string', 'catalog component ID when selection is ambiguous'),
                   catalog=('string', CATALOG_HELP + ' (defaults to bundle catalog)'),
                   btf=('string', 'BTF of the target kernel; defaults to bundle BTF'),
                   out=('string', 'new output directory, including any missing parents'),
                   cflag=('array', 'extra clang flags')), ['target']),
    'publish': ('Publish one component. Pass the returned rollback object as the arguments to rollback.',
              dict(component=('string', 'component directory from component_build'),
                   policy=('string', 'admission policy, defaults to livepatch'),
                   scope=('string', 'global, pid, cgroup or object'),
                   pid=('integer', 'process for scope pid'),
                   cgroup=('string', 'cgroup directory for scope cgroup or object'),
                   module=('string', 'kernel module'),
                   library=('string', 'component library; defaults to the bundle library')),
              ['component', 'scope']),
    'list': ('List live publications with their kernel links, or the components of a catalog.',
              dict(publication=('string', 'only this publication ID, as returned in the rollback object'),
                   catalog=('string', CATALOG_HELP + ' to list instead of publications'),
                   entry=('string', 'exact catalog entry point to match'),
                   summary=('boolean', 'return only component IDs and entry points for catalog rows'),
                   offset=('integer', 'number of matching catalog rows to skip'),
                   limit=('integer', 'maximum number of matching catalog rows to return')), []),
    'rollback': ('Detach a publication and restore the original code; defaults to the most recent.',
              dict(publication=('string', 'publication ID')), []),
}


POSITIONAL = {'component_build': 'target', 'publish': 'component', 'rollback': 'publication'}
POLICIES = ('safe', 'livepatch')
SCOPES = ('global', 'pid', 'cgroup', 'object')


def publish_output_schema():
    """Describe the command envelope, including a failed load with no receipt."""
    tiers = ('verified', 'trusted', 'native', None)
    handle = dict(type='object', required=['publication'], additionalProperties=False,
                  properties=dict(publication=dict(type='string', minLength=1)))
    receipt = dict(id=dict(type='string'), component=dict(type='string'),
                   scope=dict(enum=SCOPES), pid=dict(type=['integer', 'null']),
                   cgroup=dict(type=['string', 'null']), policy=dict(enum=POLICIES),
                   tier=dict(enum=(*tiers, 'mixed')),
                   entry_tiers=dict(type='object', additionalProperties=dict(enum=tiers)),
                   rollback=handle)
    result = dict(type=['object', 'null'], required=list(receipt), properties=receipt)
    return dict(type='object', required=['returncode', 'result', 'log'],
                properties=dict(returncode=dict(type='integer'), result=result, log=dict(type='string')))


def tool_arguments(args, name, values):
    command, positional = ['--bundle', str(args.bundle)]+(['component', 'build'] if name == 'component_build' else [name]), []
    for key, value in values.items():
        if key not in TOOLS[name][1]:
            raise ValueError('unknown argument for '+name+': '+key)
        if name == 'publish':
            # Only component_build.cflag can expand into repeated CLI options.
            kind = TOOLS[name][1][key][0]
            if type(value) is not (int if kind == 'integer' else str):
                raise ValueError(f'{key} must be a single {kind} value')
            if key == 'policy' and value not in POLICIES:
                raise ValueError('policy must be safe or livepatch')
            if key == 'scope' and value not in SCOPES:
                raise ValueError('scope must be one of '+', '.join(SCOPES))
        if key == 'publication' and (not isinstance(value, str) or not value):
            raise ValueError('publication must be a nonempty ID')
        if key in ('offset', 'limit') and type(value) is not int:
            raise ValueError(key+' must be an integer')
        # Dropping an empty array or null would silently select the bundle
        # defaults for a build, or live publications for a catalog query.
        if key == 'cflag':
            if not isinstance(value, list) or not all(isinstance(flag, str) for flag in value):
                raise ValueError('cflag must be an array of strings')
        elif (name == 'component_build' or key in ('catalog', 'entry')) and not isinstance(value, str):
            raise ValueError(key+' must be a string')
        if key == 'summary':
            if not isinstance(value, bool):
                raise ValueError('summary must be a boolean')
            if value:
                command.append('--summary')
            continue
        if value is None:
            continue
        if key == POSITIONAL.get(name):
            positional = ['--', str(value)]
        else:
            for item in (value if isinstance(value, list) else [value]):
                command.append('--'+key+'='+str(item))
    if name in ('publish', 'list', 'rollback'):
        command += ['--state', str(args.state)]
    if name == 'publish':
        command += ['--pins', str(args.pins)]
    return command+positional


def call_tool(args, name, values):
    if not isinstance(name, str) or name not in TOOLS:
        raise ValueError('unknown tool: '+str(name))
    if not isinstance(values, dict):
        raise ValueError('arguments must be an object')
    missing = [key for key in TOOLS[name][2] if key not in values]
    if missing:
        raise ValueError('missing argument: '+', '.join(missing))
    root = str(Path(__file__).resolve().parent.parent)
    environment = dict(os.environ, PYTHONPATH=os.pathsep.join(
        [root]+([os.environ['PYTHONPATH']] if os.environ.get('PYTHONPATH') else [])))
    child = subprocess.run([sys.executable, '-c', 'import sys\nfrom runtime.cli import main\nsys.exit(main())',
                            *tool_arguments(args, name, values)],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, env=environment)
    lines = child.stdout.rstrip('\n').split('\n')
    try:
        result = json.loads(lines[-1])
        lines.pop()
    except ValueError:
        result = None
    log = ('\n'.join(lines)+'\n'+child.stderr).strip()[-4000:]
    content = dict(returncode=child.returncode, result=result, log=log)
    return dict(content=[dict(type='text', text=json.dumps(content, sort_keys=True))],
                structuredContent=content, isError=child.returncode != 0)


PROTOCOLS = ('2025-06-18', '2025-03-26', '2024-11-05')


def mcp(args):
    """A Model Context Protocol server on stdin/stdout, one JSON-RPC message per line."""
    tools = [dict(name=name, description=description, inputSchema=dict(type='object',
                  properties={key: dict(type=kind, description=text, **({'items': {'type': 'string'}}
                                                                         if kind == 'array' else {}))
                              for key, (kind, text) in properties.items()},
                  required=required, additionalProperties=False))
             for name, (description, properties, required) in TOOLS.items()]
    for tool in tools:
        if tool['name'] == 'publish':
            properties = tool['inputSchema']['properties']
            properties['policy'].update(enum=POLICIES, default='livepatch')
            properties['scope']['enum'] = SCOPES
            tool['outputSchema'] = publish_output_schema()
        elif tool['name'] == 'list':
            properties = tool['inputSchema']['properties']
            properties['offset']['minimum'] = 0
            properties['limit']['minimum'] = 1
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except ValueError:
            output(dict(jsonrpc='2.0', id=None, error=dict(code=-32700, message='parse error')))
            continue
        if not isinstance(message, dict):
            output(dict(jsonrpc='2.0', id=None, error=dict(code=-32600, message='invalid request')))
            continue
        if 'id' not in message or 'method' not in message:
            continue  # notifications, including notifications/initialized, and responses
        method, params = message.get('method'), message.get('params')
        params = params if isinstance(params, dict) else {}
        reply = dict(jsonrpc='2.0', id=message['id'])
        if method == 'initialize':
            version = params.get('protocolVersion')
            reply['result'] = dict(protocolVersion=version if version in PROTOCOLS else PROTOCOLS[0],
                                   capabilities=dict(tools={}),
                                   serverInfo=dict(name='ebpfos', version='0.1.0'))
        elif method == 'ping':
            reply['result'] = {}
        elif method == 'tools/list':
            reply['result'] = dict(tools=tools)
        elif method == 'tools/call':
            try:
                reply['result'] = call_tool(args, params.get('name'), params.get('arguments', {}))
            except ValueError as error:
                reply['error'] = dict(code=-32602, message=str(error))
        else:
            reply['error'] = dict(code=-32601, message='method not found: '+str(method))
        output(reply)


def parser():
    result = argparse.ArgumentParser(prog='ebpfos')
    result.add_argument('--bundle', type=Path, default=DEFAULT_BUNDLE,
                        help='release bundle or built distribution directory')
    commands = result.add_subparsers(dest='verb', required=True)
    command = commands.add_parser('fetch', help='download a release bundle and check member sizes')
    command.add_argument('--url', default=RELEASE)
    command.set_defaults(handler=fetch)
    command = commands.add_parser('vm', help='boot a four-vCPU KVM guest with current files; return /output')
    image = command.add_mutually_exclusive_group()
    image.add_argument('--image', choices=('aot', 'native'), default='aot')
    image.add_argument('--kernel-image', type=Path, metavar='BZIMAGE',
                       help='boot a prebuilt kernel with the bundle rootfs')
    command.add_argument('--library', type=Path, metavar='FILE',
                         help='replace the guest libcomponent.so for this boot only')
    command.add_argument('--current-cli', action='store_true',
                         help='use the host command and its Python packages in the guest')
    command.add_argument('--memory', type=int, default=2048, metavar='MIB')
    command.add_argument('--out', type=Path, default=Path('output'))
    command.add_argument('--idle-timeout', type=float, default=600)
    command.add_argument('--command', help='run a shell command and power off, returning its guest status')
    command.add_argument('--publish-image', type=Path, metavar='PLAN',
                         help='boot the image, load every definition of an eBPF image plan (tools.release.bytecode) '
                              'and publish it machine-wide while the command runs; use with --image native')
    command.add_argument('--dry-run', action='store_true',
                         help='with --publish-image: check the plan on the host and boot nothing')
    command.set_defaults(handler=vm)
    command = commands.add_parser('component').add_subparsers(dest='action', required=True).add_parser('build')
    command.add_argument('target', metavar='file.c:function')
    command.add_argument('--component', help='catalog component ID when selection is ambiguous')
    command.add_argument('--catalog', type=Path, help=CATALOG_HELP)
    command.add_argument('--btf', type=Path, help='target kernel BTF file, defaults to bundle BTF')
    command.add_argument('--out', type=Path, help='new output directory, including any missing parents')
    command.add_argument('--clang', default='clang-18')
    command.add_argument('--opt', default='opt-18')
    command.add_argument('--cflag', action='append', default=[])
    command.set_defaults(handler=build)
    command = commands.add_parser('publish', help='load and publish one complete component')
    command.add_argument('component', type=Path)
    command.add_argument('--scope', choices=SCOPES, required=True)
    command.add_argument('--pid', type=int)
    command.add_argument('--module')
    command.add_argument('--cgroup', type=Path)
    command.add_argument('--library', type=Path)
    command.add_argument('--field-requests', type=Path,
                         help='compiler field write table for safe loading (requires matching boot grants)')
    policy = command.add_mutually_exclusive_group()
    # Keep the default on the opposite flag so explicit livepatch selections
    # still count as conflicting arguments on Python 3.12.
    policy.add_argument('--safe', dest='policy', action='store_const', const='safe', default='livepatch',
                        help='equivalent to --policy safe')
    policy.add_argument('--livepatch', dest='policy', action='store_const', const='livepatch',
                        help='equivalent to --policy livepatch (default)')
    policy.add_argument('--policy', choices=POLICIES,
                        help='admission profile of the load: safe enforces the static sleepable, '
                             'lock/refcount pairing and field-write allowlist checks (verified tier only); '
                             'livepatch keeps the existing publication behavior')
    command.set_defaults(handler=publish)
    command = commands.add_parser('list', help='read published kernel links or a compiler catalog')
    selection = command.add_mutually_exclusive_group()
    selection.add_argument('--publication', help='only show the link with this publication ID')
    selection.add_argument('--catalog', type=Path, help=CATALOG_HELP)
    command.add_argument('--entry', help='only catalog rows with this exact entry point')
    command.add_argument('--summary', action='store_true', help='show only catalog IDs and entry points')
    command.add_argument('--offset', type=int, help='skip this many matching catalog rows')
    command.add_argument('--limit', type=int, help='stop after this many matching catalog rows')
    command.set_defaults(handler=listing)
    command = commands.add_parser('rollback', help='detach a publication, restoring the original')
    command.add_argument('publication', nargs='?', help='publication ID; defaults to the most recent')
    command.set_defaults(handler=rollback)
    command = commands.add_parser('mcp', help='serve fetch, component build, publish, list and rollback '
                                  'as Model Context Protocol tools on stdin/stdout')
    command.set_defaults(handler=mcp)
    for name in ('publish', 'list', 'rollback', 'mcp'):
        commands.choices[name].add_argument('--state', type=Path, default=Path('/run/ebpfos'))
    for name in ('publish', 'mcp'):
        commands.choices[name].add_argument('--pins', type=Path, default=Path('/sys/fs/bpf/ebpfos'))
    return result


def main(arguments=None):
    args = parser().parse_args(arguments)
    try:
        return args.handler(args) or 0
    except (OSError, ValueError, tarfile.TarError, subprocess.CalledProcessError) as error:
        print('ebpfos: '+str(error), file=sys.stderr)
        return 1
