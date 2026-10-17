#!/usr/bin/env python3
"""Host diagnostics for generated view-reference/table preparation and release."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['tool','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work=a.work.resolve();out=a.out.resolve()
    work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False)
    commands=[];controls=[]
    def pack(name,data):(out/(name+'.gz')).write_bytes(gzip.compress(data))
    def run(label,argv,accepted=True):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True)
        commands.append(dict(label=label,argv=argv,rc=r.returncode))
        pack(label+'.log',r.stdout+r.stderr);pack('commands.json',json.dumps(commands,indent=2).encode())
        assert (r.returncode==0)==accepted,(label,r.stderr)
        return r
    for name in ['ops_bindings.cpp','ops_owned_fixture.c','test_ops_bindings.cpp','test_ops_owned.py']:
        data=(HERE/name).read_bytes();pack(name,data);(work/name).write_bytes(data)
    pack('ops-bindings',a.tool.read_bytes())
    run('types-build',['clang++-18','-O2','-I',ROOT/'kernel/tools/lib',work/'test_ops_bindings.cpp',
          '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'types'])
    run('types',[work/'types',work/'types.btf']);pack('types.btf',(work/'types.btf').read_bytes())
    base=[a.tool.resolve(),'--btf',work/'types.btf','--record','diagnostic_ops',
          '--bind','first=first_version','--bind','second=second_version']
    for label,flags,accepted in [('valid',['--owner-type','diagnostic_owner','--owner-table','operations','--owner-view','view'],True),
          ('incomplete',['--owner-type','diagnostic_owner'],False),
          ('same-field',['--owner-type','diagnostic_owner','--owner-table','operations','--owner-view','operations'],False)]:
        header=work/(label+'.h');facts=work/(label+'.json')
        r=run(label,[*base,*flags,'--out',header,'--report',facts],accepted)
        assert header.exists()==facts.exists()==accepted
        if accepted:
            pack(header.name,header.read_bytes());pack(facts.name,facts.read_bytes())
        controls.append(dict(case=label,rc=r.returncode,accepted=int(accepted),diagnostic=r.stderr.decode().strip()))
    facts=json.loads((work/'valid.json').read_text())
    flags=['-DOPS_BINDINGS_HEADER="'+str(work/'valid.h')+'"','-DFIRST_ID='+str(facts[0]['native_btf_id']),
           '-DSECOND_ID='+str(facts[1]['native_btf_id'])]
    for label,macro in [('valid',None),('wrong-view','LEASE_BAD_VIEW'),('wrong-table','LEASE_BAD_TABLE'),('overlap','LEASE_OVERLAP')]:
        r=run(label+'-build',['gcc','-O2','-Wall','-Werror','-Wno-misleading-indentation',*flags,
               *(['-D'+macro]if macro else []),work/'ops_owned_fixture.c','-o',work/label],macro is None)
        if macro:assert b'static assertion failed' in r.stderr
        controls.append(dict(case=label+'-C-owner',rc=r.returncode,accepted=int(macro is None),diagnostic='typed C layout check'))
    r=run('execute',[work/'valid']);pack('valid-executable',(work/'valid').read_bytes())
    (out/'references.csv').write_bytes(r.stdout)
    rows=list(csv.DictReader(r.stdout.decode().splitlines()))
    assert len(rows)==10 and all(row['passed']=='1'for row in rows)
    controls.append(dict(case='10 reference/table transitions',rc=0,accepted=1,diagnostic='host reference accounting only'))
    with (out/'controls.csv').open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(controls[0]),lineterminator='\n');writer.writeheader();writer.writerows(controls)


if __name__=='__main__':main()
