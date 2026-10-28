from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Constructor selection and typed-publication diagnostics, with host behavior."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['tool','projection-tool','previous-tool','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work=a.work.resolve();out=a.out.resolve()
    work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False)
    commands=[];rows=[]
    def pack(name,data):(out/(name+'.gz')).write_bytes(gzip.compress(data))
    def run(label,argv,accepted=True):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True)
        commands.append(dict(label=label,argv=argv,rc=r.returncode))
        pack(label+'.log',r.stdout+r.stderr);pack('commands.json',json.dumps(commands,indent=2).encode())
        assert (r.returncode==0)==accepted,(label,r.stderr)
        return r
    for name in ['ops_constructor.cpp','ops_projection.cpp','ops_owner_path.h','ops_publication.h','publication_source_fixture.c','constructor_fixture.h',
                 'constructor_lens_fixture.c','constructor_execute_fixture.c','test_ops_publication.py']:
        data=(HERE/name).read_bytes();pack(name,data);(work/name).write_bytes(data)
    for name,tool in [('ops-constructor',a.tool),('ops-projection',a.projection_tool),('previous-tool',a.previous_tool)]:pack(name,tool.read_bytes())
    run('lens',['clang-18','-O2','-g','-emit-llvm','-c',work/'constructor_lens_fixture.c','-o',work/'lens.bc'])
    run('types',['clang-18','-O2','-g','-c',work/'constructor_execute_fixture.c','-o',work/'types.o'])
    run('btf',['pahole','--btf_encode_detached='+str(work/'types.btf'),work/'types.o'])
    pack('types.btf',(work/'types.btf').read_bytes())
    for label,flag in [('valid',None),('scalar','SCALAR'),('wrong-record','WRONG_RECORD'),('dynamic','DYNAMIC'),
                       ('interior','INTERIOR'),('two-tables','TWO_TABLES'),('two-functions','TWO_FUNCTIONS')]:
        source=work/(label+'.bc')
        run(label+'-compile',['clang-18','-O2','-g','-emit-llvm','-c',work/'publication_source_fixture.c',
                             *(['-DPUBLICATION_'+flag] if flag else []),'-o',source])
        pack(source.name,source.read_bytes())
        for version,tool,explicit,accepted in [('inferred',a.tool,False,label=='valid')]+(
                [('explicit',a.tool,True,label=='valid')] if label not in ['two-tables','two-functions'] else [])+(
                [('previous',a.previous_tool,True,True)] if label in ['scalar','wrong-record','dynamic','interior'] else []):
            case=label+'-'+version;dest=work/(case+'.bc');facts=work/(case+'.json')
            r=run(case,[tool.resolve(),'--input',source,'--projection',work/'lens.bc',
                        *(['--function','original_constructor','--table','original_operations'] if explicit else []),
                        '--lens','owner_operations','--name','bound_constructor','--out',dest,'--report',facts],accepted)
            assert dest.exists()==accepted
            if accepted:
                pack(dest.name,dest.read_bytes());pack(facts.name,facts.read_bytes())
            rows.append(dict(case=case,rc=r.returncode,accepted=int(accepted),diagnostic=r.stderr.decode().strip()))
        dest=work/(label+'-projection.bc');facts=work/(label+'-projection.json');accepted=label=='valid'
        r=run(label+'-projection',[a.projection_tool.resolve(),'--input',source,'--btf',work/'types.btf',
              '--owner-btf',work/'types.btf','--path','owner','--owner','constructor_owner','--member','operations',
              '--name','owner_operations','--out',dest,'--report',facts],accepted)
        assert dest.exists()==accepted
        if accepted:
            pack(dest.name,dest.read_bytes());pack(facts.name,facts.read_bytes())
        rows.append(dict(case=label+'-projection',rc=r.returncode,accepted=int(accepted),diagnostic=r.stderr.decode().strip()))
    assert assert_same_ir(work/'valid-inferred.bc', work/'valid-explicit.bc') is None
    facts=json.loads((work/'valid-inferred.json').read_text())
    assert facts['inferred_constructor'] and facts['inferred_table']
    assert facts['publication']==[dict(argument=0,record='constructor_desc',member='operations',byte_offset=8)]
    rows.append(dict(case='inferred/explicit bitcode equality',rc=0,accepted=1,diagnostic='byte identical'))
    run('host-build',['clang-18','-O2',work/'valid.bc',work/'valid-inferred.bc',work/'constructor_execute_fixture.c','-o',work/'host'])
    run('host-execute',[work/'host'])
    rows.append(dict(case='64 source behavior comparisons',rc=0,accepted=1,diagnostic='host diagnostic only'))
    for name in ['lens.bc','host']:pack(name,(work/name).read_bytes())
    with (out/'controls.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
