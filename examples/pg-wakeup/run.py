"""Run the existing PostgreSQL component window through the public lifecycle."""
import json
from pathlib import Path
import re
import subprocess

out=Path('/output')

def command(*args):
    result=subprocess.run(['ebpfos',*args],text=True,capture_output=True)
    with (out/'commands.jsonl').open('a') as stream:
        stream.write(json.dumps(dict(argv=args,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))+'\n')
    assert result.returncode==0,result.stderr
    return json.loads(result.stdout)

publication=None;rollbacks=0;status=None
try:
    publication=command('publish','component','--scope','cgroup','--cgroup','/sys/fs/cgroup/postgres-point-read')
    status=subprocess.run(['/bin/sh','/workspace/component.sh']).returncode
finally:
    if publication:
        command('rollback',publication['id']);rollbacks=1
    rows=[]
    for phase in ['native','component']:
        text=(out/phase/'database.txt').read_text() if (out/phase/'database.txt').exists() else ''
        def number(pattern):
            values=re.findall(pattern,text,re.M)
            return float(values[-1]) if values else None
        rows.append(dict(phase=phase,tps=number(r'^tps = ([\d.]+)'),transactions=number(r'number of transactions actually processed:\s*(\d+)'),failed=number(r'number of failed transactions:\s*(\d+)')))
    result=dict(observations=rows,publications=int(publication is not None),rollbacks=rollbacks,component_rc=status)
    (out/'result.json').write_text(json.dumps(result)+'\n');print(json.dumps(result))
assert status==0 and rollbacks==1
assert all(row['transactions'] and row['failed']==0 for row in rows)
assert '/postgres-point-read' in (out/'postgres-server-cgroups').read_text()