
import argparse
import ctypes
from itertools import count
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import time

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

def command(*arguments):
    start = time.monotonic_ns()
    result = subprocess.run(['ebpfos', *arguments], text=True, capture_output=True)
    elapsed = time.monotonic_ns() - start
    with Path('/output/commands.jsonl').open('a') as stream:
        stream.write(json.dumps(dict(argv=arguments, rc=result.returncode, stdout=result.stdout,
                                     stderr=result.stderr, elapsed_ns=elapsed))+'\n')
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


request_ids = count(1)


def rpc(method, *, expected_error=None, **params):
    request = dict(jsonrpc='2.0', id=next(request_ids), method=method, params=params)
    start = time.monotonic_ns()
    server.stdin.write(json.dumps(request)+'\n')
    server.stdin.flush()
    reply = json.loads(server.stdout.readline())
    elapsed = time.monotonic_ns() - start
    with Path('/output/commands.jsonl').open('a') as stream:
        stream.write(json.dumps(dict(request=request, reply=reply, elapsed_ns=elapsed))+'\n')
    assert reply['id'] == request['id'], reply
    if expected_error is not None:
        assert reply['error']['code'] == expected_error, reply
        return
    assert 'error' not in reply, reply
    return reply['result']


def invoke(name, **arguments):
    reply = rpc('tools/call', name=name, arguments=arguments)
    content = reply['structuredContent']
    assert json.loads(reply['content'][0]['text']) == content
    assert not reply['isError'] and content['returncode'] == 0, content
    return content['result']


parser = argparse.ArgumentParser(description='Exercise one getpgid change inside a guest cgroup.')
parser.add_argument('--mcp', choices=('safe', 'livepatch'), help='use MCP for publication and any edit build')
parser.add_argument('--edit', type=int, metavar='VALUE', help='rebuild for VALUE and use safe policy by default')
parser.add_argument('--library', help='path to the matching guest component library')
args = parser.parse_args()

server = None
catalog = 'syscall.component'
component = Path(catalog)
results = Path('/output')
if args.edit is not None:
    work = Path(tempfile.mkdtemp(prefix=f'edit-{args.edit}-'))
    results = results/work.name
    component = work/'edited.component'
elif args.mcp:
    results = results/args.mcp
if args.mcp or args.edit is not None:
    results.mkdir(exist_ok=True)
    server = subprocess.Popen(['ebpfos', 'mcp'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    rpc('initialize', protocolVersion='2025-06-18', capabilities={}, clientInfo=dict(name='hello', version='1'))
    server.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')


def listings(publication):
    if server:
        return invoke('list', **publication['rollback'])
    # The original release can only list all links.
    return [row for row in command('list') if row['id'] == publication['id']]

assert os.cpu_count() == 4
group = Path(tempfile.mkdtemp(prefix='hello-', dir='/sys/fs/cgroup'))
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
    if args.edit is not None:
        target = 'syscall.c:__x64_sys_getpgid'
        btf = '/sys/kernel/btf/vmlinux'
        flag = f'-DHELLO_RESULT={args.edit}'
        if args.mcp:
            built = invoke('component_build', target=target, catalog=catalog,
                           btf=btf, cflag=[flag], out=str(component))
        else:
            built = command('component', 'build', target, '--catalog', catalog,
                            '--btf', btf, '--cflag='+flag, '--out', str(component))
        component = Path(built['component'])
    original = sample('original')
    assert original['inside'] >= 0 and original['outside'] >= 0
    if args.mcp:
        library = dict(library=args.library) if args.library else {}
        rpc('tools/list')
        publication = invoke('publish', component=str(component), scope='cgroup',
                             cgroup=str(group), policy=args.mcp, **library)
    else:
        options = ['--safe'] if args.edit is not None else []
        if args.library:
            options.extend(['--library', args.library])
        publication = command('publish', str(component), '--scope', 'cgroup', '--cgroup', str(group), *options)
    publications = 1
    handle = None
    try:
        if server:
            assert publication['rollback'] == dict(publication=publication['id'])
            handle = publication['rollback']
            assert publication['policy'] == (args.mcp or 'safe'), publication
            assert publication['tier'] in ('verified', None), publication
            assert publication['entry_tiers'] == {'__x64_sys_getpgid': publication['tier']}
        if args.mcp and args.edit is None:
            # A missing value in a supplied handle must leave the publication attached.
            rpc('tools/call', name='rollback', arguments=dict(publication=None), expected_error=-32602)
        listing = listings(publication)
        assert len(listing) == 1 and listing[0]['id'] == publication['id']
        assert listing[0]['scope'] == 'cgroup' and listing[0]['cgroup'] == str(group)
        selected = sample('published')
        assert selected['outside'] == original['outside']
        if server:
            assert all(listing[0][key] == value for key, value in publication.items())
    finally:
        if handle is not None:
            rolled = invoke('rollback', **handle)
            assert rolled == dict(rolled_back=publication['id'])
        else:
            command('rollback', publication['id'])
        rollbacks = 1
    restored = sample('rollback')
    assert restored['inside'] == original['inside'] and restored['outside'] == original['outside']
    assert listings(publication) == []
    # Check restoration even when the edit returned the wrong value.
    expected = args.edit if args.edit is not None else 63001
    assert selected['inside'] == expected, f"expected {expected}, got {selected['inside']}"
    summary = dict(cpus=4, observations=observations, publications=publications, rollbacks=rollbacks)
    if args.edit is not None:
        summary.update(policy=publication['policy'], tier=publication['tier'],
                       rolled_back=rolled['rolled_back'], output=results.name)
    print(json.dumps(summary))
finally:
    if server:
        server.stdin.close()
        assert server.wait(timeout=5) == 0
    (results/'scopes.json').write_text(json.dumps(dict(cpus=4,observations=observations,publications=publications,rollbacks=rollbacks))+'\n')
    # A failed load has no receipt. Keep the diagnostics available in that case.
    relative = Path('verifier')
    if publications:
        relative /= publication['id']
    logs = component/relative
    if logs.is_dir():
        shutil.copytree(logs, results/relative, dirs_exist_ok=True)
    worker.stdin.write('quit\n')
    worker.stdin.flush()
    assert worker.wait(timeout=5) == 0
    group.rmdir()
