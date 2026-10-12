#!/usr/bin/env python3
"""Compile actual shared-data imports and check standard typed ELF binding."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--prepare',type=Path,required=True)
    p.add_argument('--linker',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve();work=out/'work/global-controls';work.mkdir()
    source=Path(__file__).with_name('global_import_fixture.c').resolve()
    for path in (source,Path(__file__)):
        with gzip.open(out/(path.name+'.gz'),'wb') as f:f.write(path.read_bytes())
    def command(label,argv):
        argv=[str(x) for x in argv];r=subprocess.run(argv,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        with gzip.open(out/(label+'.log.gz'),'wt') as f:f.write(json.dumps(dict(argv=argv,rc=r.returncode))+'\n'+r.stdout+r.stderr)
        return r
    for name,flags in (('provider',['-DRT_GLOBAL_PROVIDER']),('matching',[]),('reordered',['-DRT_GLOBAL_REORDER'])):
        assert command('global-'+name+'-source',['clang-18','-target','bpf','-O2','-g','-fno-eliminate-unused-debug-types',*flags,'-emit-llvm','-c',source,'-o',work/(name+'.bc')]).returncode==0
        assert command('global-'+name+'-prepare',['opt-18','-load-pass-plugin='+str(args.prepare.resolve()),'-passes=ebpfos-component-elf,verify',work/(name+'.bc'),'-o',work/(name+'-prepared.bc')]).returncode==0
        assert command('global-'+name+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/(name+'-prepared.bc'),'-o',work/(name+'.o')]).returncode==0
    rows=[]
    for name,expected in (('matching',0),('reordered',1)):
        r=command('global-'+name+'-link',[args.linker,work/(name+'-linked.o'),work/'provider.o',work/(name+'.o')])
        assert r.returncode==expected,(name,r.stderr)
        if expected:assert 'incompatible field #0 names' in r.stderr
        rows.append(dict(case=name,rc=r.returncode,message=r.stderr.strip()))
    with gzip.open(out/'global-controls.json.gz','wt') as f:json.dump(rows,f,indent=2)
    print('matching global binds; same-size reordered fields refuse')


if __name__=='__main__':main()
