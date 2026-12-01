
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

def command(*arguments):
    result = subprocess.run(['ebpfos', *arguments], text=True, capture_output=True)
    with Path('/output/commands.jsonl').open('a') as stream:
        stream.write(json.dumps(dict(argv=arguments,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))+'\n')
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)

assert os.cpu_count() == 4
assert command('list') == []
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
    (group/'cgroup.procs').write_text(str(worker.pid))
    original = sample('original')
    assert original['inside'] >= 0 and original['outside'] >= 0
    publication = command('publish','syscall.component','--scope','cgroup','--cgroup',str(group))
    publications = 1
    listing = command('list')
    assert len(listing) == 1 and listing[0]['id'] == publication['id']
    assert listing[0]['scope'] == 'cgroup' and listing[0]['cgroup'] == str(group)
    selected = sample('published')
    assert selected['inside'] == 63001
    assert selected['outside'] == original['outside']
    command('rollback',publication['id'])
    rollbacks = 1
    restored = sample('rollback')
    assert restored['inside'] == original['inside'] and restored['outside'] == original['outside']
    assert command('list') == []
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
