from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Source allocation/publication diagnostics; generated constructors execute on host."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['tool','constructor','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work=a.work.resolve();out=a.out.resolve()
    work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False)
    commands=[];rows=[]
    def pack(name,data):(out/(name+'.gz')).write_bytes(gzip.compress(data))
    def run(label,argv,accepted=True):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True)
        commands.append(dict(label=label,argv=argv,rc=r.returncode));pack(label+'.log',r.stdout+r.stderr)
        pack('commands.json',json.dumps(commands,indent=2).encode())
        assert (r.returncode==0)==accepted,(label,r.stderr)
        return r
    for name in ['constructor_fixture.h','constructor_source_fixture.c','constructor_execute_fixture.c',
                 'owner_publication_fixture.c','ops_projection.cpp','ops_owner_path.h','ops_publication.h','test_ops_owner.py']:
        data=(HERE/name).read_bytes()
        if name=='constructor_fixture.h':
            data=data.replace(b'struct constructor_owner *owner;',b'void *owner;')
        (work/name).write_bytes(data);pack(name,data)
    for name,tool in [('ops-projection',a.tool),('ops-constructor',a.constructor)]:pack(name,tool.read_bytes())
    run('source',['clang-18','-O2','-g','-emit-llvm','-c',work/'constructor_source_fixture.c','-o',work/'source.bc'])
    run('types',['clang-18','-O2','-g','-c',work/'constructor_execute_fixture.c','-o',work/'types.o'])
    run('source-btf',['pahole','--btf_encode_detached='+str(work/'source.btf'),work/'types.o'])
    cases=[('valid',None,True),('wrong-size','OWNER_WRONG_SIZE',False),('unknown-size','OWNER_UNKNOWN_SIZE',False),
           ('no-allocation-contract','OWNER_NO_ATTRIBUTES',False),('global','OWNER_GLOBAL',False),
           ('offset','OWNER_OFFSET',False),('volatile','OWNER_VOLATILE',False),
           ('two-tables','OWNER_TWO_TABLES',False),('other-container','OWNER_OTHER_CONTAINER',False),
           ('missing-factory',None,False)]
    for label,flag,accepted in cases:
        flags=['-D'+flag] if flag else []
        for suffix,extra in [('bc',['-emit-llvm']),('o',[])]:
            run(label+'-'+suffix,['clang-18','-O2','-g',*flags,*extra,'-c',work/'owner_publication_fixture.c','-o',work/(label+'.'+suffix)])
        run(label+'-btf',['pahole','--btf_encode_detached='+str(work/(label+'.btf')),work/(label+'.o')])
        r=run(label,[a.tool.resolve(),'--input',work/'source.bc','--function','original_constructor',
              '--table','original_operations','--btf',work/'source.btf','--owner-btf',work/(label+'.btf'),
              '--owner-source',work/(label+'.bc'),'--factory','absent' if label=='missing-factory' else 'owner_factory',
              '--name','owner_operations','--out',work/(label+'-projection.bc'),'--report',work/(label+'.json')],accepted)
        assert (work/(label+'-projection.bc')).exists()==accepted
        if accepted:
            for name in [label+'-projection.bc',label+'.json']:pack(name,(work/name).read_bytes())
        rows.append(dict(case=label,rc=r.returncode,accepted=int(accepted),diagnostic=r.stderr.decode().strip()))
        for suffix in ['bc','btf']:pack(label+'.'+suffix,(work/(label+'.'+suffix)).read_bytes())
    run('explicit',[a.tool.resolve(),'--input',work/'source.bc','--function','original_constructor','--table','original_operations',
          '--btf',work/'source.btf','--owner-btf',work/'valid.btf','--path','owner','--owner','constructor_owner',
          '--member','operations','--name','owner_operations','--out',work/'explicit.bc','--report',work/'explicit.json'])
    evidence=json.loads((work/'valid.json').read_text())['discovery']
    assert evidence['allocation_function']=='owner_allocate' and evidence['publication_function']=='owner_factory'
    assert evidence['allocation_bytes']==24 and evidence['publication_member']=='owner' and not evidence['lifetime_proof']
    for name in ['explicit.bc','explicit.json']:pack(name,(work/name).read_bytes())
    run('parity',['llvm-diff-18',work/'explicit.bc',work/'valid-projection.bc'])
    rows.append(dict(case='discovered and explicit projection IR matches',rc=0,accepted=1,diagnostic='llvm-diff'))
    assert assert_same_ir(work/'explicit.bc', work/'valid-projection.bc') is None
    rows.append(dict(case='allocation-source metadata does not alter projection bitcode',rc=0,accepted=1,diagnostic='separate LLVMContext; exact bytes match'))
    for name in ['explicit','valid-projection']:
        run(name+'-bcanalyzer',['llvm-bcanalyzer-18','-dump',work/(name+'.bc')])
    run('lower',[a.constructor.resolve(),'--input',work/'source.bc','--projection',work/'valid-projection.bc',
          '--function','original_constructor','--table','original_operations','--lens','owner_operations',
          '--name','bound_constructor','--out',work/'bound.bc','--report',work/'lowering.json'])
    run('host-build',['clang-18','-O2',work/'source.bc',work/'bound.bc',work/'constructor_execute_fixture.c','-o',work/'host'])
    run('host-execute',[work/'host'])
    rows.append(dict(case='64 source-effect and refused-NULL-owner comparisons',rc=0,accepted=1,diagnostic='host execution only'))
    for name in ['source.bc','source.btf','valid-projection.bc','valid.json','explicit.bc','explicit.json','bound.bc','lowering.json','host']:
        pack(name,(work/name).read_bytes())
    with (out/'controls.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
