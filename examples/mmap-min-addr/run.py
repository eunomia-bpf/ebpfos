"""Exercise the case-1 low mapping policy in one unprivileged process tree."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys

libc=ctypes.CDLL(None,use_errno=True)
libc.mmap.restype=ctypes.c_void_p
libc.mmap.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_long]
libc.munmap.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
if sys.argv[1:]==['worker']:
    os.setgid(65534);os.setuid(65534)
    for line in sys.stdin:
        if line.strip()=='quit':break
        ctypes.set_errno(0)
        value=libc.mmap(None,4096,3,0x22|0x100000,-1,0)
        okay=value!=ctypes.c_void_p(-1).value
        error=0 if okay else ctypes.get_errno()
        if okay:assert libc.munmap(value,4096)==0
        print(json.dumps(dict(mapped=int(okay),errno=error)),flush=True)
    raise SystemExit(0)

def command(*args):
    result=subprocess.run(['ebpfos',*args],text=True,capture_output=True)
    with Path('/output/commands.jsonl').open('a') as out:
        out.write(json.dumps(dict(argv=args,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))+'\n')
    assert result.returncode==0,result.stderr
    return json.loads(result.stdout)

Path('/proc/sys/vm/mmap_min_addr').write_text('4096')
workers=[subprocess.Popen([sys.executable,__file__,'worker'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) for _ in range(2)]
rows=[];publication=None;rollbacks=0

def sample(phase):
    values=[]
    for worker in workers:
        worker.stdin.write('map\n');worker.stdin.flush()
        values.append(json.loads(worker.stdout.readline()))
    row=dict(phase=phase,selected=values[0],peer=values[1])
    rows.append(row)
    return row

try:
    before=sample('original')
    assert before['selected']==before['peer']==dict(mapped=0,errno=1)
    publication=command('publish','component','--scope','pid','--pid',str(workers[0].pid))
    active=sample('published')
    assert active['selected']==dict(mapped=1,errno=0)
    assert active['peer']==before['peer']
    assert Path('/proc/sys/vm/mmap_min_addr').read_text().strip()=='4096'
    command('rollback',publication['id']);rollbacks=1
    after=sample('rollback')
    assert after['selected']==after['peer']==before['peer']
    print(json.dumps(dict(observations=rows,machine_value=4096,publications=1,rollbacks=1)))
finally:
    Path('/output/result.json').write_text(json.dumps(dict(observations=rows,machine_value=4096,publications=int(publication is not None),rollbacks=rollbacks))+'\n')
    for worker in workers:
        worker.stdin.write('quit\n');worker.stdin.flush()
        assert worker.wait(timeout=5)==0