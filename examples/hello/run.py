
import ctypes
from itertools import count
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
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
    result = subprocess.run(['ebpfos', *arguments], text=True, capture_output=True)
    with Path('/output/commands.jsonl').open('a') as stream:
        stream.write(json.dumps(dict(argv=arguments,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))+'\n')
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


server = None
component = Path('syscall.component')
results = Path('/output')
if sys.argv[1:2] == ['--mcp']:
    policy = sys.argv[2]
    if policy not in ('safe', 'livepatch'):
        raise SystemExit('expected --mcp safe or --mcp livepatch')
    results = results/policy
    results.mkdir(exist_ok=True)
    server = subprocess.Popen(['ebpfos', 'mcp'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    rpc('initialize', protocolVersion='2025-06-18', capabilities={}, clientInfo=dict(name='hello', version='1'))
    server.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')


def listings():
    return invoke('list') if server else command('list')

assert os.cpu_count() == 4
assert listings() == []
group = Path('/sys/fs/cgroup/hello')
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
    if server and not component.exists():
        built = invoke('component_build', target='syscall.c:__x64_sys_getpgid',
                       catalog='catalog.json', out=str(component))
        component = Path(built['component'])
        assert built['id'] == 'function:__x64_sys_getpgid'
    (group/'cgroup.procs').write_text(str(worker.pid))
    original = sample('original')
    assert original['inside'] >= 0 and original['outside'] >= 0
    if server:
        publication = invoke('publish', component=str(component), scope='cgroup',
                             cgroup=str(group), policy=policy)
        assert publication['policy'] == policy and publication['tier'] == 'verified', publication
        assert publication['entry_tiers'] == {'__x64_sys_getpgid': 'verified'}
        assert publication['rollback'] == dict(publication=publication['id'])
    else:
        publication = command('publish','syscall.component','--scope','cgroup','--cgroup',str(group))
    publications = 1
    if server:
        # A missing value in a supplied handle must leave the publication attached.
        rpc('tools/call', name='rollback', arguments=dict(publication=None), expected_error=-32602)
    listing = listings()
    assert len(listing) == 1 and listing[0]['id'] == publication['id']
    assert listing[0]['scope'] == 'cgroup' and listing[0]['cgroup'] == str(group)
    selected = sample('published')
    assert selected['inside'] == 63001
    assert selected['outside'] == original['outside']
    if server:
        assert all(listing[0][key] == value for key, value in publication.items())
        rolled = invoke('rollback', **publication['rollback'])
        assert rolled == dict(rolled_back=publication['id'])
    else:
        command('rollback',publication['id'])
    rollbacks = 1
    restored = sample('rollback')
    assert restored['inside'] == original['inside'] and restored['outside'] == original['outside']
    assert listings() == []
    print(json.dumps(dict(cpus=4,observations=observations,publications=1,rollbacks=1)))
finally:
    if server:
        server.stdin.close()
        assert server.wait(timeout=5) == 0
    (results/'scopes.json').write_text(json.dumps(dict(cpus=4,observations=observations,publications=publications,rollbacks=rollbacks))+'\n')
    logs = component/'verifier'
    if logs.is_dir():
        shutil.copytree(logs, results/'verifier', dirs_exist_ok=True)
    worker.stdin.write('quit\n')
    worker.stdin.flush()
    assert worker.wait(timeout=5) == 0
    group.rmdir()
