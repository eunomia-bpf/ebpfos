"""A read-only fixed GET using the existing receive callback and witness."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from tools.eval.workloads import tcp_receive_guest as redis

out=Path('/output')

def peer_gets():
    original=redis.connect
    def connect():
        connection=socket.create_connection(('127.0.0.1',6380))
        return connection,connection.makefile('rb')
    redis.connect=connect
    try:
        before=redis.calls()
        for _ in range(2):assert redis.command(b'GET',redis.BINARY)[1]==redis.BINARY_VALUE
        return redis.calls()-before
    finally:redis.connect=original

if sys.argv[1:]==['selected']:
    reply,value=redis.command(b'GET',redis.BINARY)
    assert value==redis.BINARY_VALUE and len(reply)==264
    fd=redis.map_open('uc1_redis_cache')
    try:redis.map_update(fd,redis.BINARY,reply)
    finally:os.close(fd)
    result=redis.witness(True)
    result['peer_get_calls']=peer_gets()
    assert result['peer_get_calls']==2
    (out/'published.json').write_text(json.dumps(result)+'\n')
    raise SystemExit(0)

subprocess.run(['/bin/busybox','ip','link','set','lo','up'],check=True)
group=Path('/sys/fs/cgroup/redis');group.mkdir()
servers=[]
def start(port,selected):
    directory=Path('/tmp/redis-'+str(port));directory.mkdir()
    def move():
        if selected:(group/'cgroup.procs').write_text('0')
    log=(out/('server-'+str(port)+'.log')).open('w')
    server=subprocess.Popen(['/usr/local/bin/redis-server','--bind','127.0.0.1','--port',str(port),'--save','','--appendonly','no','--daemonize','no','--dir',str(directory)],preexec_fn=move,stdout=log,stderr=subprocess.STDOUT)
    servers.append(server)
    for _ in range(100):
        try:
            with socket.create_connection(('127.0.0.1',port),timeout=.1) as connection:
                stream=connection.makefile('rb');connection.sendall(redis.request(b'SET',redis.BINARY,redis.BINARY_VALUE));assert redis.response(stream)[1]==b'OK';stream.close()
            return server
        except OSError:time.sleep(.05)
    raise RuntimeError('Redis did not start')

rows=[]
try:
    selected=start(6379,True);start(6380,False)
    (out/'redis-server-pids').write_text(str(selected.pid)+'\n')
    (out/'server-cgroup').write_text(Path('/proc/'+str(selected.pid)+'/cgroup').read_text())
    before=redis.witness(False);assert before['first_two_get_redis_calls']==2
    rows.append(dict(phase='original',**before))
    result=subprocess.run(['/usr/local/bin/image-link','--result','/output/publication.json','--jit-metadata','--cgroup',str(group),'/usr/share/ebpfos/examples/redis-get/package/image.tsv','--',sys.executable,__file__,'selected'],stdout=(out/'publication.stdout').open('w'),stderr=(out/'publication.stderr').open('w'))
    assert result.returncode==0,(out/'publication.stderr').read_text()
    active=json.loads((out/'published.json').read_text());rows.append(dict(phase='published',**active))
    after=redis.witness(False);assert after['first_two_get_redis_calls']==2;rows.append(dict(phase='rollback',**after))
    publication=json.loads((out/'publication.json').read_text())
    assert publication['returncode']==publication['publication_error']==publication['restoration_error']==0
    assert publication['linked_entries']==publication['restored_entries']==2
    result=dict(observations=rows,publication=publication,isolation_is_verification=False)
    (out/'result.json').write_text(json.dumps(result)+'\n');print(json.dumps(result))
finally:
    if not (out/'result.json').exists():(out/'result.json').write_text(json.dumps(dict(observations=rows))+'\n')
    for server in servers:server.terminate()
    for server in servers:server.wait(timeout=10)
    group.rmdir()