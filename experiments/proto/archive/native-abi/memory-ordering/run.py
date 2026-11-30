#!/usr/bin/env python3
import argparse,gzip,importlib.util,json,re,shutil,subprocess,tempfile
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file());HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('machine_runner',HERE / '../koperation-instructions/run.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--kernel',type=Path,default=ROOT/'.build/kvm-test-kernel-x86_64');a=p.parse_args()
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);commands=[];summaries=[]
 with tempfile.TemporaryDirectory(prefix='build-',dir=out) as tmp:
  w=Path(tmp);module=w/'module';module.mkdir()
  def run(argv,check=True):
   commands.append(list(map(str,argv)));r=subprocess.run(commands[-1],capture_output=True)
   with gzip.open(out/'build.log.gz','ab') as f:f.write(r.stdout+r.stderr)
   (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
   if check:r.check_returncode()
   return r
  for source in ('probe.c','Makefile'):shutil.copy2(HERE/source,module/source)
  run(['make','-s','-C',ROOT/'kernel','O='+str(a.kernel.resolve()),'M='+str(module),'-j2','modules'])
  run(['clang-18','-O2','-g','-target','bpf','-mcpu=v3','-I/usr/include/x86_64-linux-gnu','-c',HERE / 'component.c','-o',w/'component.o'])
  dump=run(['llvm-objdump-18','-d',w/'component.o']).stdout;(out/'bpf-disassembly.log.gz').write_bytes(gzip.compress(dump))
  fence=run(['clang-18','-O2','-target','bpf','-mcpu=v3','-c',HERE / 'fence-control.c','-o',w/'fence.o'],check=False)
  (out/'fence-compiler.log.gz').write_bytes(gzip.compress(fence.stdout+fence.stderr))
  run(['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE / 'control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'])
  for name in ('native','bpf'):
   guest=out/name;guest.mkdir()
   text=helper.linux_guest(guest,a.kernel.resolve()/'arch/x86/boot/bzImage',{'probe.ko':module/'probe.ko','component.o':w/'component.o','control':w/'control'},'/bin/busybox dmesg -n 7\n/bin/busybox insmod /probe.ko && /control '+name)
   counters=[dict(zip(('compiled','atomic','actual','ns'),map(int,m))) for m in re.findall(r'PX3_COUNTER compiled=(\d) atomic=(\d) cpus=4 expected=200000 actual=(\d+) ns=(\d+)',text)]
   litmus=[dict(zip(('compiled','barrier','zero_zero','ns'),map(int,m))) for m in re.findall(r'PX3_STORE_BUFFER compiled=(\d) barrier=(\d) cpus=4 iterations=10000 zero_zero=(\d+) ns=(\d+)',text)]
   if len(counters)!=2 or len(litmus)!=2 or 'PX3_ORDER_DONE' not in text:raise RuntimeError('incomplete ordering run')
   summaries.append({'guest':name,'counters':counters,'litmus':litmus})
  result={'runs':summaries,'plain_fence_compile_returncode':fence.returncode,'scope':'finite x86 KVM observations; no memory-model proof'}
  (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
