#!/usr/bin/env python3
"""Exact source-global contracts retain instructions and reject unsafe shapes."""
import argparse
import csv
import resource
import subprocess
import tempfile
from pathlib import Path


def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    args=parser.parse_args()
    reference='struct state { unsigned long a,b[2]; }; struct state storage;\n'
    cases={
        'scalar':('storage.a=x;',None),
        'array':('storage.b[1]=x;',None),
        'volatile':('*(volatile unsigned long *)&storage.a=x;',None),
        'atomic':('__atomic_fetch_add(&storage.a,x,__ATOMIC_SEQ_CST);',None),
        'compare':('__atomic_compare_exchange_n(&storage.a,&x,7,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);',None),
        'partial':('*(unsigned int *)&storage.a=x;','global write is not an exact scalar BTF field'),
        'dynamic':('storage.b[x]=x;','global write has no exact source storage contract'),
        'external':('storage.a=x;','global write has no exact source storage contract'),
        'missing':('unknown=x;','global write has no exact source storage contract'),
        'shape':('storage.a=x;','global write has no exact source storage contract'),
        'tls':('storage.a=x;','write has no exact argument/extent contract'),
    }
    with tempfile.TemporaryDirectory(prefix='global-write-contract-') as directory:
        build=Path(directory)
        (build/'reference.c').write_text(reference+'void write(unsigned long x){storage.a=x;}\n')
        subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',build/'reference.c',
                        '-o',build/'reference.o'],check=True)
        for name,(body,failure) in cases.items():
            prefix=reference
            if name=='external': prefix=reference.replace('struct state storage;','extern struct state storage;')
            if name=='missing': prefix+='unsigned long unknown;\n'
            if name=='shape': prefix='struct state {unsigned int a,b,c,d,e,f;}; struct state storage;\n'
            if name=='tls': prefix=reference.replace('struct state storage;','_Thread_local struct state storage;')
            (build/'source.c').write_text(prefix+'void write(unsigned long x){'+body+'}\n')
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',build/'source.c',
                            '-o',build/'source.bc'],check=True)
            result=subprocess.run([args.tool.resolve(),'--input',build/'source.bc','--out',build/'out.bc',
                '--report',build/'fields.tsv','--btf',build/'reference.o'],capture_output=True,text=True)
            if failure:
                assert result.returncode and failure in result.stderr,(name,result.stderr)
            else:
                assert result.returncode==0,(name,result.stderr)
                with (build/'fields.tsv').open() as stream: rows=list(csv.DictReader(stream,delimiter='\t'))
                globals=[r for r in rows if r['type']=='global']
                assert len(globals)==1 and globals[0]['field']==('storage.b[1]' if name=='array' else 'storage.a')
                assert globals[0]['argument']=='-1' and globals[0]['bytes']=='8'
                assert globals[0]['atomic']==str(int(name in ('atomic','compare')))
                assert globals[0]['volatile']==str(int(name=='volatile'))
                before=subprocess.check_output(['llvm-dis-18',build/'source.bc','-o','-'],text=True)
                after=subprocess.check_output(['llvm-dis-18',build/'out.bc','-o','-'],text=True)
                operations=lambda text:[line.strip().split(', !dbg')[0] for line in text.splitlines()
                    if any(word in line for word in ('store ','atomicrmw','cmpxchg'))]
                assert operations(before)==operations(after),(name,operations(before),operations(after))
                assert '!ebpfos.source.write.globals' in after
            print(name,'PASS',flush=True)
    print('GLOBAL_WRITE_CONTRACT_HOST_PASS controls=11')


if __name__=='__main__': main()
