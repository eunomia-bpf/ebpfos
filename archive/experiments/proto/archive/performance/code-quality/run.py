#!/usr/bin/env python3
"""One admitted real function timing control; twenty-function WK availability."""
import argparse, csv, gzip, json, re, shutil, subprocess, sys, tarfile
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file())
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
import run as wk
NAMES='strlen strnlen memcmp bcmp memchr memchr_inv strcmp strncmp strcpy strncpy strcat strncat strsep strspn strcspn skip_spaces strim hex_to_bin bin2hex hex2bin'.split()
def main():
 p=argparse.ArgumentParser();p.add_argument('--compiler',type=Path,required=True)
 p.add_argument('--inventory',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);work=a.out/'work';work.mkdir(exist_ok=True)
 prior=ROOT/'results/wk-20261009T212020Z/per-function.jsonl.gz'
 with gzip.open(prior,'rt') as f: rows=[json.loads(l) for l in f if json.loads(l)['function'] in NAMES]
 wk.packed(a.out/'availability.json.gz',json.dumps(rows,indent=2).encode())
 with gzip.open(a.inventory,'rt') as f:
  root=next(r for r in csv.DictReader(f,delimiter='\t') if r['function']=='hex_to_bin')
 def invoke(cmd,name):
  rc,msg=wk.invoke(cmd,a.out/(name+'.gz'))
  if rc: raise RuntimeError(msg)
 source=work/(root['id']+'.bc')
 if not source.exists() and (a.out/'source.bc.gz').exists():
  source.write_bytes(gzip.decompress((a.out/'source.bc.gz').read_bytes()))
 if not source.exists():
  invoke([a.compiler/'units','--input',a.compiler/'prepared/linked.bc','--out',work,'--select',root['id']],'extract')
 # Verify the observed numbering trap, using the published diagnostic.
 actual=subprocess.check_output([ROOT/'.build/proto-core-verifier-size/boundaries',source],text=True)
 if list(csv.DictReader(actual.splitlines(),delimiter='\t'))[0]['function']!='hex_to_bin':raise RuntimeError(actual)
 invoke(['llc-18','-mtriple=x86_64-pc-linux-gnu','-filetype=obj',source,'-o',work/'native.o'],'native')
 folder=work/'lower';folder.mkdir(exist_ok=True);stage,msg,obj=wk.lower(a.compiler,source,folder,a.out/'lower')
 if not obj: raise RuntimeError(stage+msg)
 invoke(['clang-18','-target','bpf','-fshort-wchar','-O2','-g','-emit-llvm','-c',Path(__file__).with_name('bench.bpf.c'),'-o',work/'bench.bc'],'wrapper')
 invoke(['llvm-link-18',folder/'types.bc',work/'bench.bc','-o',work/'combined.bc'],'link')
 invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'combined.bc','-o',work/'bench.o'],'bpf')
 invoke(['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',
         Path(__file__).with_name('bench.cpp'),work/'native.o',wk.CANONICAL/'libbpf-current-cc0b.a',
         '-lelf','-lz','-lzstd','-o',work/'loader'],'harness')
 # WK's existing transport keeps raw KVM serial and compresses guest outputs.
 wk.packed(a.out/'load-objects/0.o.gz',(work/'bench.o').read_bytes())
 (a.out/'kvm').mkdir(exist_ok=True)
 # The harness writes the verifier stream and reports timings to libbpf output;
 # transport completeness is checked independently of WK's load-record format.
 wk.guest(work,a.out,[0],'timing',1)
 with tarfile.open(a.out/'kvm/timing.tar.gz','r:gz') as f:
  raw=f.extractfile('./0.libbpf').read().decode(errors='replace')
 if 'tsc_ticks_per_function' not in raw:
  raise RuntimeError('no executed timing result; raw guest output retained: '+raw[-1000:])
 sums=re.search(r'native_sum=(-?\d+) bpf_sum=(-?\d+)',raw)
 if not sums or sums[1]!=sums[2]: raise RuntimeError('native/BPF result mismatch: '+raw)
 wk.packed(a.out/'timing-summary.txt.gz',raw.encode())
 wk.packed(a.out/'native.o.gz',(work/'native.o').read_bytes())
 wk.packed(a.out/'source.bc.gz',source.read_bytes())
 shutil.rmtree(work)
 print(str(a.out/'kvm/timing.tar.gz'))
if __name__=='__main__':main()
