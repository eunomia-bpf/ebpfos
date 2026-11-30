#!/usr/bin/env python3
import argparse,gzip,importlib.util,json,re,shutil,subprocess,tempfile
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file());HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('machine_runner',HERE / '../koperation-instructions/run.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--kernel',type=Path,default=ROOT/'.build/kvm-test-kernel-x86_64');a=p.parse_args()
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);commands=[]
 with tempfile.TemporaryDirectory(prefix='build-',dir=out) as tmp:
  w=Path(tmp);module=w/'module';module.mkdir()
  def run(argv):
   commands.append(list(map(str,argv)));r=subprocess.run(commands[-1],capture_output=True)
   with gzip.open(out/'build.log.gz','ab') as f:f.write(r.stdout+r.stderr)
   (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode()
  for source in ('probe.c','Makefile'):shutil.copy2(HERE/source,module/source)
  run(['make','-s','-C',ROOT/'kernel','O='+str(a.kernel.resolve()),'M='+str(module),'-j2','modules'])
  run(['clang-18','-O2','-g','-target','bpf','-mcpu=v3','-I/usr/include/x86_64-linux-gnu','-c',HERE / '../syscall-component/component.c','-o',w/'component.o'])
  run(['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),HERE / 'control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'])
  text=helper.linux_guest(out,a.kernel.resolve()/'arch/x86/boot/bzImage',{'probe.ko':module/'probe.ko','component.o':w/'component.o','control':w/'control'},'/bin/busybox dmesg -n 7\n/bin/busybox insmod /probe.ko && /control')
  match=re.search(r'PX3_INTERRUPT calls=(\d+) mismatches=(\d+) not_hard=(\d+) irq_enabled=(\d+) soft=(\d+) preemptible=(\d+) cpu=(\d+) total_ns=(\d+) max_ns=(\d+)',text)
  if not match:raise RuntimeError('missing interrupt report')
  keys=('calls','mismatches','not_hard','irq_enabled','soft','preemptible','cpu','total_ns','max_ns');result=dict(zip(keys,map(int,match.groups())))
  if result['calls']!=1024 or any(result[k] for k in ('mismatches','not_hard','irq_enabled','preemptible')):raise RuntimeError(str(result))
  result['mean_bracketed_ns']=result['total_ns']/result['calls'];(out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
