"""The installed command builds, boots and rolls back a scoped syscall fixture."""
import gzip
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys

import pytest

from tools.kvm_guest import case_option
from tools.release.bundle import prepare_assets, rootfs, manifest

ROOT = Path(__file__).resolve().parents[2]


def vm_overrides(request):
    """Resolve optional guest inputs before changing into the example directory."""
    args = []
    image = request.config.getoption('--kernel-image')
    if image:
        args.extend(['--kernel-image', str(image.resolve())])
    library = case_option(request, '--library', type=Path)
    if library:
        args.extend(['--library', str(library.resolve())])
    return args


@pytest.mark.guest
def test_mcp_hello(request, tmp_path, monkeypatch):
    """Use the public VM command with a guest build or an existing component."""
    from runtime.cli import main

    path = case_option(request, '--bundle', type=Path)
    component = case_option(request, '--component', type=Path)
    if not path:
        pytest.skip('supply --bundle through --guest-config')
    out = request.config.getoption('--guest-results').resolve()
    args = ['--bundle', str(path.resolve()), 'vm', '--current-cli', '--out', str(out), '--idle-timeout', '180']
    args.extend(vm_overrides(request))
    hello = ROOT/'examples/hello'
    (tmp_path/'run.py').symlink_to(hello/'run.py')
    launch = 'set -e\n'
    if component:
        previous = tmp_path/'syscall.component'
        previous.mkdir()
        for name in ('component.json', 'version.o'):
            (previous/name).symlink_to((component/name).resolve())
    else:
        for name in ('syscall.c', 'catalog.json'):
            (tmp_path/name).symlink_to(hello/name)
        # A failed compile in a new directory still saves the row for the next edit.
        target = 'syscall.c:__x64_sys_getpgid'
        btf = '/sys/kernel/btf/vmlinux'
        first = 'edits/first attempt/syscall.component'
        build = dict(target=target, catalog='catalog.json', btf=btf, out=first,
                     cflag=['-DHELLO_RESULT=UNDEFINED_RESULT'])
        call = dict(jsonrpc='2.0', id=1, method='tools/call',
                    params=dict(name='component_build', arguments=build))
        launch += (f"echo '{json.dumps(call)}' | ebpfos mcp > /output/failed-build.json\n"
                   f"test ! -e '{first}/version.o'\n"
                   f"ebpfos component build {target} --catalog '{first}' --btf {btf}\n")
    legacy = case_option(request, '--legacy', flag=True)
    policies = ['livepatch'] if legacy else ['safe', 'livepatch']
    # Keep the same component active for another cgroup throughout the example.
    launch += """publication_id() {
    python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["id"])' "$1"
}
mkdir /sys/fs/cgroup/hello
ebpfos publish syscall.component --scope cgroup --cgroup /sys/fs/cgroup/hello > /output/peer.json
peer=$(publication_id /output/peer.json)
ebpfos list --publication "$peer" > /output/before.json
"""
    for policy in policies:
        launch += f'python3 run.py --mcp {policy} > /output/{policy}.json 2> /output/{policy}.err\n'
    # Use the older receipt in a fresh session, then retry it with a live successor.
    launch += """ebpfos list > /output/after.json
mkdir /sys/fs/cgroup/newer
ebpfos publish syscall.component --scope cgroup --cgroup /sys/fs/cgroup/newer > /output/newer.json
newer=$(publication_id /output/newer.json)
ebpfos list --publication "$newer" > /output/active.json
python3 - <<'PY' > /output/requests.jsonl
import json
handle = json.load(open('/output/peer.json'))['rollback']
for seq in (1, 2):
    print(json.dumps(dict(jsonrpc='2.0', id=seq, method='tools/call',
                          params=dict(name='rollback', arguments=handle))))
PY
ebpfos mcp < /output/requests.jsonl > /output/replies.jsonl
ebpfos list > /output/surviving.json
ebpfos rollback "$newer" > /output/cleanup.json
ebpfos list > /output/remaining.json
"""
    if legacy:
        # Request safe explicitly even on releases predating the policy interface.
        call = dict(jsonrpc='2.0', id=1, method='tools/call', params=dict(name='publish',
                    arguments=dict(component='syscall.component', scope='pid', pid=1, policy='safe')))
        launch += f"echo '{json.dumps(call)}' | ebpfos mcp > /output/refusal.json\n"
    monkeypatch.chdir(tmp_path)
    status = main([*args, '--command', launch])

    def read(name):
        return gzip.decompress((out/'vm'/(name+'.gz')).read_bytes()).decode()

    if not component:
        failure = json.loads(read('failed-build.json'))['result']
        assert failure['isError'] and failure['structuredContent']['result'] is None
        assert 'UNDEFINED_RESULT' in failure['structuredContent']['log']
    assert status == 0, [read(p.stem) for p in (out/'vm').glob('*.err.gz')]
    rows = [json.loads(line) for line in read('commands.jsonl').splitlines()]
    schemas = [tool['outputSchema'] for row in rows if row['request']['method'] == 'tools/list'
               for tool in row['reply']['result']['tools'] if tool['name'] == 'publish']
    publications = [row['reply']['result']['structuredContent']['result']
                    for row in rows if row['request']['params'].get('name') == 'publish']
    assert [record['policy'] for record in publications] == policies
    for record, schema in zip(publications, schemas, strict=True):
        receipt = schema['properties']['result']
        assert set(receipt['required']) <= record.keys()
        for key in ('scope', 'policy', 'tier'):
            assert record[key] in receipt['properties'][key]['enum']
        assert receipt['properties']['rollback']['required'] == list(record['rollback'])
        assert record['library'] == '/usr/share/ebpfos/libcomponent.so'
        assert record['tier'] == (None if legacy else 'verified')
    for policy in policies:
        data = json.loads(read(policy+'.json'))
        assert data == json.loads(read(policy+'/scopes.json'))
        assert data['publications'] == data['rollbacks'] == 1
        assert data['observations'][1]['inside'] == 63001

    def check_survivor(receipt, initial, final):
        before, = json.loads(read(initial))
        after, = json.loads(read(final))
        assert before['id'] == after['id'] == receipt['id']
        assert after['kernel']['program_id'] == before['kernel']['program_id']
        assert not after['kernel']['detached']

    peer = json.loads(read('peer.json'))
    check_survivor(peer, 'before.json', 'after.json')
    first, retry = map(json.loads, read('replies.jsonl').splitlines())
    assert (first['id'], retry['id']) == (1, 2)
    assert not first['result']['isError']
    assert first['result']['structuredContent']['result'] == dict(rolled_back=peer['id'])
    rejection = retry['result']
    assert rejection['isError'] and rejection['structuredContent']['result'] is None
    assert 'no matching publication' in rejection['structuredContent']['log']
    newer = json.loads(read('newer.json'))
    check_survivor(newer, 'active.json', 'surviving.json')
    assert json.loads(read('cleanup.json')) == dict(rolled_back=newer['id'])
    assert json.loads(read('remaining.json')) == []
    lookups = [row['request']['params']['arguments'] for row in rows
               if row['request']['params'].get('name') == 'list']
    assert lookups == [record['rollback'] for record in publications for _ in range(2)]
    for record in publications:
        logs, = out.glob(f"*/{record['policy']}/verifier/*")
        assert logs.name == record['id'] and (logs/'0.gz').stat().st_size > 0
    if legacy:
        refusal = json.loads(read('refusal.json'))['result']
        assert refusal['isError'] and refusal['structuredContent']['result'] is None
        assert 'predates the safety-policy profiles' in refusal['structuredContent']['log']


SOURCE = '''struct pt_regs;
__attribute__((noinline)) long __x64_sys_getpgid(const struct pt_regs *frame)
{
    return 63001;
}
char LICENSE[] __attribute__((section("license"),used)) = "GPL";
'''
CONTROLLER = r'''
import ctypes
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys

libc = ctypes.CDLL(None)
libc.syscall.restype = ctypes.c_long

def call():
    return libc.syscall(121, 0)

if sys.argv[1:] == ['worker']:
    for line in sys.stdin:
        if line.strip() == 'quit':
            break
        print(call(), flush=True)
    raise SystemExit(0)

def command(*arguments, cwd=None):
    result = subprocess.run(['ebpfos', *arguments], cwd=cwd, text=True, capture_output=True)
    with Path('/output/commands.jsonl').open('a') as stream:
        stream.write(json.dumps(dict(argv=arguments,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))+'\n')
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)

assert os.cpu_count() == 4
assert command('list') == []
group = Path('/sys/fs/cgroup/ebpfos_cli')
group.mkdir()
worker = subprocess.Popen([sys.executable, __file__, 'worker'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
observations = []
publications = rollbacks = 0

def inside():
    worker.stdin.write('call\n')
    worker.stdin.flush()
    return int(worker.stdout.readline())

def sample(phase):
    row = dict(phase=phase,inside=inside(),outside=call())
    observations.append(row)
    return row

try:
    (group/'cgroup.procs').write_text(str(worker.pid))
    original = sample('original')
    assert original['inside'] >= 0 and original['outside'] >= 0
    # Reopen the link from a different working directory than the publisher.
    publication = command('publish', *sys.argv[1:], str(Path('syscall.component').resolve()), '--scope', 'cgroup',
                          '--cgroup', 'cgroup/ebpfos_cli', '--pins', 'bpf/ebpfos', cwd='/sys/fs')
    publications = 1
    listing = command('list')
    assert len(listing) == 1 and listing[0]['id'] == publication['id']
    assert listing[0]['pin'] == publication['pin'] == '/sys/fs/bpf/ebpfos/'+publication['id']
    assert listing[0]['scope'] == 'cgroup'
    assert listing[0]['cgroup'] == publication['cgroup'] == str(group)
    selected = sample('published')
    assert selected['inside'] == 63001
    assert selected['outside'] == original['outside']
    command('rollback',publication['id'])
    rollbacks = 1
    assert not Path(publication['pin']).exists()
    restored = sample('rollback')
    assert restored['inside'] == original['inside'] and restored['outside'] == original['outside']
    assert command('list') == []
    assert (Path('syscall.component/verifier')/publication['id']/'0').stat().st_size > 0
    Path('/output/scopes.json').write_text(json.dumps(dict(cpus=4,observations=observations,publications=1,rollbacks=1))+'\n')
    print(json.dumps(dict(cpus=4,observations=observations,publications=1,rollbacks=1)))
finally:
    Path('/output/scopes.json').write_text(json.dumps(dict(cpus=4,observations=observations,publications=publications,rollbacks=rollbacks))+'\n')
    logs = Path('syscall.component/verifier')
    if logs.is_dir():
        shutil.copytree(logs, '/output/verifier', dirs_exist_ok=True)
    worker.stdin.write('quit\n')
    worker.stdin.flush()
    assert worker.wait(timeout=5) == 0
    group.rmdir()
'''


@pytest.mark.guest
def test_current_cli_in_release_guest(request, tmp_path, monkeypatch, capsys):
    """Use the host command and ELF reader with the guest's bundled compiler."""
    from runtime.cli import main

    bundle = case_option(request, '--bundle', type=Path)
    if not bundle:
        pytest.skip('supply --bundle through --guest-config')
    out = request.config.getoption('--guest-results').resolve()
    args = ['--bundle', str(bundle.resolve()), 'vm', '--current-cli', '--out', str(out)]
    image = request.config.getoption('--kernel-image')
    if image:
        args.extend(['--kernel-image', str(image.resolve())])
    # This source needs the compiler's bundled stdbool.h even in the minimal guest.
    example = ROOT/'examples/pg-wakeup'
    (tmp_path/'component.c').symlink_to(example/'component.c')
    assert main(['list', '--catalog', str(example/'catalog.json'), '--limit', '1']) == 0
    (tmp_path/'catalog.json').write_text(capsys.readouterr().out)
    monkeypatch.chdir(tmp_path)
    entry = 'ttwu_queue_wakelist'
    component = 'function:'+entry
    selection = dict(jsonrpc='2.0', id=0, method='tools/call', params=dict(name='list',
                     arguments=dict(catalog='catalog.json', limit=1, summary=True)))
    build = dict(target='component.c:'+entry, catalog='catalog.json', component=component, out='wakeup.component')
    invalid = dict(jsonrpc='2.0', id=1, method='tools/call', params=dict(name='component_build',
                   arguments=dict(build, btf=[])))
    empty = dict(jsonrpc='2.0', id=2, method='tools/call', params=dict(name='component_build',
                 arguments=dict(build, component='')))
    call = dict(jsonrpc='2.0', id=3, method='tools/call', params=dict(name='component_build', arguments=build))
    lookup = dict(jsonrpc='2.0', id=4, method='tools/call', params=dict(name='list',
                  arguments=dict(catalog='wakeup.component', entry=entry, limit=1)))
    requests = ' '.join(f"'{json.dumps(msg)}'" for msg in (selection, invalid, empty, call, lookup))
    command = f"printf '%s\\n' {requests} | ebpfos mcp && test -s wakeup.component/version.o"
    assert main([*args, '--command', command]) == 0
    responses = gzip.decompress((out/'vm/stdout.gz').read_bytes()).splitlines()
    summary, rejected, blank, reply, page = map(json.loads, responses)
    assert summary['result']['structuredContent']['result'] == [dict(id=component, entry_points=[entry])]
    assert rejected['error']['code'] == -32602 and 'btf' in rejected['error']['message']
    failure = blank['result']['structuredContent']
    assert blank['result']['isError'] and failure['result'] is None and '--component' in failure['log']
    assert reply['result']['structuredContent']['result']['id'] == component
    assert page['result']['structuredContent']['result'] == json.loads((example/'catalog.json').read_text())['components']


@pytest.mark.guest
def test_incremental_hello(request, tmp_path, monkeypatch):
    """Roll back CLI and MCP edits and one incorrect result in a single boot."""
    from runtime.cli import main

    bundle = case_option(request, '--bundle', type=Path)
    previous = case_option(request, '--component', type=Path)
    library = case_option(request, '--library', type=Path)
    image = request.config.getoption('--kernel-image')
    if not all((bundle, previous, library, image)):
        pytest.skip('supply --kernel-image and a matching --bundle, --component and --library')
    out = request.config.getoption('--guest-results').resolve()
    for name in ('syscall.c', 'run.py'):
        (tmp_path/name).symlink_to(ROOT/'examples/hello'/name)
    selection = tmp_path/'syscall.component'
    selection.mkdir()
    (selection/'component.json').symlink_to((previous/'component.json').resolve())
    args = ['--bundle', str(bundle.resolve()), 'vm', '--current-cli', '--kernel-image',
            str(image.resolve()), '--library', str(library.resolve()), '--out', str(out)]
    monkeypatch.chdir(tmp_path)
    edits = (63002, 63003)
    command = f'python3 run.py --edit {edits[0]} && python3 run.py --mcp safe --edit {edits[1]}'
    # The original fixture ignores HELLO_RESULT. It publishes but still returns 63001.
    (tmp_path/'unchanged.c').write_text(SOURCE)
    command += (' && mv unchanged.c syscall.c && ! python3 run.py --edit 63004'
                ' && ebpfos list > /output/remaining.json')
    assert main([*args, '--command', command]) == 0
    assert json.loads(gzip.decompress((out/'vm/remaining.json.gz').read_bytes())) == []
    assert b'expected 63004, got 63001' in gzip.decompress((out/'vm/stderr.gz').read_bytes())
    summaries = [json.loads(line) for line in gzip.decompress((out/'vm/stdout.gz').read_bytes()).splitlines()]
    rows = [json.loads(line) for line in gzip.decompress((out/'vm/commands.jsonl.gz').read_bytes()).splitlines()]
    cli, failed_publish = [row for row in rows if row.get('argv', [])[:1] == ['publish']]
    assert '--safe' in cli['argv']
    build, publish = [row for row in rows
                      if row.get('request', {}).get('params', {}).get('name') in ('component_build', 'publish')]
    built = build['reply']['result']['structuredContent']['result']
    assert build['request']['params']['arguments']['catalog'] == 'syscall.component'
    assert publish['request']['params']['arguments']['component'] == built['component']
    receipt = publish['reply']['result']['structuredContent']['result']
    assert receipt['component'] == built['id']
    publications = [json.loads(cli['stdout']), receipt]
    rollbacks = [row['request']['params']['arguments'] for row in rows
                 if row.get('request', {}).get('params', {}).get('name') == 'rollback']
    failed, = (out/'vm').glob('edit-63004-*/scopes.json.gz')
    mismatch = json.loads(gzip.decompress(failed.read_bytes()))
    original, published, restored = mismatch['observations']
    assert [row['phase'] for row in mismatch['observations']] == ['original', 'published', 'rollback']
    assert published['inside'] == 63001
    assert restored['inside'] == original['inside']
    assert restored['outside'] == published['outside'] == original['outside']
    assert mismatch['publications'] == mismatch['rollbacks'] == 1
    last = json.loads(failed_publish['stdout'])
    assert last['policy'] == 'safe' and last['tier'] == 'verified'
    assert rollbacks[-1] == last['rollback'] == dict(publication=last['id'])
    assert len({data['output'] for data in summaries}) == len(edits)
    assert len({data['rolled_back'] for data in summaries}) == len(edits)
    for value, data, publication, rollback in zip(edits, summaries, publications, rollbacks[:-1], strict=True):
        assert data['policy'] == 'safe' and data['tier'] == 'verified'
        assert data['observations'][1]['inside'] == value
        assert data['publications'] == data['rollbacks'] == 1
        assert publication['library'] == '/usr/share/ebpfos/libcomponent.so'
        assert rollback == publication['rollback'] == dict(publication=data['rolled_back'])
        saved = gzip.decompress((out/'vm'/data['output']/'scopes.json.gz').read_bytes())
        assert json.loads(saved)['observations'] == data['observations']


def prepare(work):
    """Host preflight uses the shipped producer and installed console entry."""
    work.mkdir()
    case = work/'case'
    case.mkdir()
    (case/'syscall.c').write_text(SOURCE)
    (case/'run.py').write_text(CONTROLLER)
    # Complete scalar fixture, deliberately separate from Linux-source closure claims.
    component = dict(id='function:__x64_sys_getpgid',kind='function',
        members=['__x64_sys_getpgid'],entry_points=['__x64_sys_getpgid'],
        entry_bindings=[dict(function='__x64_sys_getpgid',target='__x64_sys_getpgid')])
    catalog = case/'catalog.json.gz'
    catalog.write_bytes(gzip.compress(json.dumps(dict(components=[component])).encode()))
    sdk = work/'bundle'
    prepare_assets(Path('/workspaces/store/trees/edit-loop-native'),catalog,
                   ROOT/'.build/toolchain/llvm-bpf/bin',sdk)
    rootfs(work,sdk)
    manifest(sdk)
    install = work/'installed'
    with (work/'install.log').open('w') as log:
        subprocess.run([sys.executable,'-m','pip','install','--no-build-isolation','--no-deps',
            '--target',install,str(ROOT)],check=True,stdout=log,stderr=subprocess.STDOUT)
    environment = dict(os.environ,PYTHONPATH=str(install))
    console = install/'bin/ebpfos'
    with (work/'build.log').open('w') as log:
        subprocess.run([console,'--bundle',sdk,'component','build','syscall.c:__x64_sys_getpgid',
            '--catalog',catalog,'--out','syscall.component'],cwd=case,env=environment,
            check=True,stdout=log,stderr=subprocess.STDOUT)
    (work/'prepared.json').write_text(json.dumps(dict(console=str(console),sdk=str(sdk),case=str(case),install=str(install)))+'\n')
    print(json.dumps(dict(host_builds=1,image_builds=0,prepared=str(work))))


@pytest.mark.guest
def test_saved_selection_hello(request, tmp_path, monkeypatch, capsys):
    """Rebuild on the host from one row and run the new object in the matching release."""
    from runtime.cli import Bundle, main

    bundle = case_option(request, '--bundle', type=Path)
    previous = case_option(request, '--component', type=Path)
    if not bundle or not previous:
        pytest.skip('supply --bundle and a previous hello --component through --guest-config')
    bundle = Bundle(bundle)
    out = request.config.getoption('--guest-results').resolve()
    overrides = vm_overrides(request)
    selection = tmp_path/'previous'
    selection.mkdir()
    (selection/'component.json').symlink_to((previous/'component.json').resolve())
    for name in ('syscall.c', 'run.py'):
        (tmp_path/name).symlink_to(ROOT/'examples/hello'/name)
    monkeypatch.chdir(tmp_path)
    cli = ['--bundle', str(bundle.root)]
    build = [*cli, 'component', 'build', 'syscall.c:__x64_sys_getpgid', '--catalog', 'previous',
             '--out', 'syscall.component']
    assert main([*build, '--btf', 'missing.btf']) == 1
    assert not Path('syscall.component').exists()
    build.extend(['--btf', str(bundle.path('btf'))])
    assert main([*build, '--component', 'stale']) == 1
    selected = json.loads((selection/'component.json').read_text())
    assert '--component '+selected['id'] in capsys.readouterr().err
    assert not Path('syscall.component').exists()
    assert main([*build, '--component', selected['id']]) == 0
    assert json.loads(Path('syscall.component/component.json').read_text()) == json.loads(
        (selection/'component.json').read_text())
    assert main([*cli, 'vm', *overrides, '--out', str(out), '--command', 'python3 run.py']) == 0
    data = json.loads(gzip.decompress((out/'vm/scopes.json.gz').read_bytes()))
    assert data['publications'] == data['rollbacks'] == 1
    assert data['observations'][1]['inside'] == 63001


@pytest.mark.guest
def test_installed_cli_cgroup(request):
    work = case_option(request,'--inputs',type=Path)
    if work is None:
        pytest.skip('supply the prepared CLI input directory through --guest-config')
    settings = json.loads((work/'prepared.json').read_text())
    output = request.config.getoption('--guest-results')
    assert output is not None
    overrides = vm_overrides(request)
    runs = [(output, 'livepatch', 'python3 run.py')]
    if '--kernel-image' in overrides and '--library' in overrides:
        # Run both profiles with the installed command and its matching library.
        overrides.append('--current-cli')
        runs.append((output/'safe', 'safe', 'python3 run.py --safe'))
    environment = dict(os.environ, PYTHONPATH=settings['install'])
    for out, policy, command in runs:
        out.mkdir(parents=True, exist_ok=True)
        with (out/'console.log').open('w') as log:
            result = subprocess.run([settings['console'], '--bundle', settings['sdk'], 'vm',
                *overrides, '--out', out, '--idle-timeout', '180', '--command', command],
                cwd=settings['case'], env=environment, stdout=log, stderr=subprocess.STDOUT)
        assert result.returncode == 0, (out/'console.log').read_text()[-4000:]
        check_installed_cgroup(out, request.config.getoption('--kernel-image'), policy)


def check_installed_cgroup(output, image, policy):
    """Correlate the installed command's receipts with the worker's samples."""
    data = json.loads(gzip.decompress((output/'vm/scopes.json.gz').read_bytes()))
    assert data['cpus'] == 4 and data['publications'] == data['rollbacks'] == 1
    original, active, restored = data['observations']
    assert [row['phase'] for row in data['observations']] == ['original', 'published', 'rollback']
    assert active['inside'] == 63001 and restored['inside'] == original['inside'] != 63001
    assert original['outside'] == active['outside'] == restored['outside']

    lines = gzip.decompress((output/'vm/commands.jsonl.gz').read_bytes()).splitlines()
    rows = [json.loads(line) for line in lines]
    assert [row['argv'][0] for row in rows] == ['list', 'publish', 'list', 'rollback', 'list']
    assert all(row['rc'] == 0 for row in rows)
    before, receipt, listing, rollback, after = [json.loads(row['stdout']) for row in rows]
    assert before == after == []
    link, = listing
    assert link['id'] == receipt['id'] == rollback['rolled_back']
    assert link['pin'] == receipt['pin'] == '/sys/fs/bpf/ebpfos/' + receipt['id']
    assert link['scope'] == receipt['scope'] == 'cgroup'
    assert link['cgroup'] == receipt['cgroup'] == '/sys/fs/cgroup/ebpfos_cli'
    if image:
        argv = json.loads(gzip.decompress((output/'vm-command.json.gz').read_bytes()))['argv']
        assert Path(argv[argv.index('-kernel') + 1]).samefile(image)
        assert link['policy'] == receipt['policy'] == policy
        assert link['entry_tiers'] == receipt['entry_tiers'] == {'__x64_sys_getpgid': 'verified'}
        assert receipt['rollback'] == {'publication': receipt['id']}
    readback = dict(data, kvm_guests=1, image=str(image.resolve()) if image else 'aot',
                    observed_calls=6)
    (output/'readback.json').write_text(json.dumps(readback) + '\n')
