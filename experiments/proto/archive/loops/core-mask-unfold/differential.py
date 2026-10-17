#!/usr/bin/env python3
"""Second KVM guest: native/BPF value and write comparison, no timing study."""
import argparse,csv,gzip,json,shlex,tarfile
from pathlib import Path
from run import HERE,ROOT,CANONICAL,invoke,packed,guest

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--label',default='differential');p.add_argument('--image',type=Path);a=p.parse_args();out=a.out.resolve();w=out/'work';n=w/a.label;n.mkdir()
 with tarfile.open(ROOT/'results/u-bit-iteration-20261010.tar.gz','r:gz') as t:
  b=t.extractfile('u-bit-iteration-20261010/payload/source.bc').read()
 packed(out/'native-source.bc.gz',b);(n/'source.bc').write_bytes(b)
 for name in ['oracle.cpp','execute.cpp','differential.py']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 flags=shlex.split(__import__('subprocess').check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],text=True))
 invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'oracle.cpp','-o',n/'oracle'],'oracle-build')
 layout=invoke(out,[n/'oracle',n/'source.bc',n/'oracle.bc'],'oracle')
 values={r['field']:int(r['offset_or_size']) for r in csv.DictReader(layout.decode().splitlines())}
 (n/'layout.h').write_text('\n'.join('constexpr unsigned '+('clock_offset' if k=='offset' else k)+' = '+str(v)+';' for k,v in values.items())+'\n')
 packed(out/'layout.h.gz',(n/'layout.h').read_bytes())
 invoke(out,['llc-18','-filetype=obj',n/'oracle.bc','-o',n/'oracle.o'],'oracle-codegen')
 invoke(out,['clang++-18','-O2','-static','-I',n,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'execute.cpp',n/'oracle.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',n/'execute'],'execute-build')
 # Use the same ordinary object loader transport, with only native comparisons.
 members=guest(out,n,ids=(1,2),execute=n/'execute',objects=w,label=a.label,image=a.image.resolve() if a.image else None)
 for name,b in members.items():packed(out/a.label/(name+'.gz'),b)
 with tarfile.open(out/(a.label+'-work.tar.gz'),'w:gz') as t:t.add(n,arcname='native')
 print('Native/BPF KVM comparison complete',flush=True)
if __name__=='__main__':main()
