#!/usr/bin/env python3
import argparse,gzip,importlib.util,json,re,shutil,subprocess,tempfile
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file());HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('machine_runner',HERE / '../koperation-instructions/run.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--kernel',type=Path,default=ROOT/'.build/kvm-test-kernel-x86_64');a=p.parse_args()
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
 with tempfile.TemporaryDirectory(prefix='build-',dir=out) as tmp:
  module=Path(tmp)
  for source in ('probe.c','Makefile'):shutil.copy2(HERE/source,module/source)
  argv=list(map(str,['make','-s','-C',ROOT/'kernel','O='+str(a.kernel.resolve()),'M='+str(module),'-j2','modules']))
  r=subprocess.run(argv,capture_output=True);(out/'build.log.gz').write_bytes(gzip.compress(r.stdout+r.stderr));(out/'commands.json').write_text(json.dumps([argv],indent=2)+'\n');r.check_returncode()
  text=helper.linux_guest(out,a.kernel.resolve()/'arch/x86/boot/bzImage',{'probe.ko':module/'probe.ko'},'/bin/busybox dmesg -n 7\n/bin/busybox insmod /probe.ko')
  m=re.search(r'PX3_MSR_DONE cases=(\d+) mismatches=(\d+)',text)
  if not m or int(m[1])!=8 or int(m[2]):raise RuntimeError('incomplete MSR comparison')
  cost=[{'cpu':int(cpu),'invalid':int(invalid),'ns_per_call':int(ns)/1000,'status':int(status)} for cpu,invalid,ns,status in re.findall(r'PX3_MSR_COST cpu=(\d+) invalid=(\d) calls=1000 ns=(\d+) last_status=(-?\d+)',text)]
  result={'cases':8,'mismatches':0,'cost':cost};(out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
