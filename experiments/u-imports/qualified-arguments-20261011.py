#!/usr/bin/env python3
"""Global argument address-space counterexamples; no whole-image admission run."""
import csv,gzip,hashlib,importlib.util,io,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-qualified-arguments'
RAW=ROOT/'results/u-qualified-arguments-20261011'
PREFIX=ROOT/'experiments/u-imports/qualified-arguments-20261011'
def pack(name,data):
 p=RAW/(name+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def table(label,rows):
 p=Path(str(PREFIX)+'-'+label+'.csv');old=[]
 if p.exists():
  with p.open() as f:old=[r for r in csv.DictReader(f) if r['arm']!=rows[0]['arm']]
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(old+rows)
def main():
 arm=sys.argv[1];assert arm in ['before','before-gcc','before-expanded','fixed','differential']
 kernel=ROOT/('.build/wk-typed-store-c6e040983/image' if arm.startswith('before') and arm!='before-gcc' else '.build/u-percpu-symbols/kernel')
 image=kernel/'arch/x86/boot/bzImage';control=BUILD/'control'
 RAW.mkdir(exist_ok=True)
 spec=importlib.util.spec_from_file_location('qualified_argument_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
 h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h);h.BUILD=BUILD;h.RAW=RAW
 if arm=='differential':
  old=ROOT/'.build/u-percpu-core-next';outputs=[]
  for label,guest_image in [('native',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')),('candidate',image)]:
   files=[(old/('native' if label=='native' else 'bpf'),'execute')]
   if label=='candidate':files.append((old/'new.o','new.o'))
   result=h.guest('differential-'+label,guest_image,'/execute /new.o __acpi_release_global_lock 4 > /output/effects.csv 2> /output/effects.stderr\necho $? > /output/effects.rc',files)
   outputs.append(list(csv.DictReader(io.StringIO(result['effects.csv'].decode()))));assert result['effects.rc'].strip()==b'0',result['effects.stderr']
  assert len(outputs[0])==len(outputs[1])==4128 and outputs[0]==outputs[1]
  assert all(r['errors']==r['outside']=='0' for out in outputs for r in out)
  table('differential',[dict(arm=arm,function='__acpi_release_global_lock',sequential_pairs=4096,concurrent_rounds=32,concurrent_calls_per_arm=8192,differences=0,raw=str(RAW.relative_to(ROOT)))])
  table('identities',[dict(arm=arm,path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in [image,old/'native',old/'bpf',old/'new.o',old/'retries/1841.bc']])
  for p in [old/'native',old/'bpf',old/'new.o',old/'retries/1841.bc']:pack('differential-artifacts/'+p.name,p.read_bytes())
  print('4096 pairs and 32 four-CPU rounds match',flush=True);return
 result=h.guest(arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n/control '+arm+' > cases.txt 2>&1\necho $? > cases.rc',[(control,'control')])
 cases=re.findall(r'ARGUMENT case=(\S+) admitted=(\d+) errno=(\d+)',result.get('cases.txt',b'').decode());rows=[]
 for name,admitted,error in cases:
  log=result[name+'.verifier'].decode()
  message='; '.join(l for l in log.splitlines() if any(x in l for x in ['processed ','invalid ','access user','access percpu','safe for any','incompatible address space','qualified pointer','modeled global lifetime','Caller passes']))
  rows.append(dict(arm=arm,case=name,admitted=int(admitted),errno=int(error),executed=0,message=message,raw=str(RAW.relative_to(ROOT))+'/'+arm+'-outputs.tar.gz'))
 if rows:table('verdicts',rows)
 table('identities',[dict(arm=arm,path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in [image,kernel/'vmlinux',kernel/'.config',control]])
 pack(arm+'-source.cpp',(ROOT/'tests/typed-kernel-memory/qualified_arguments.cpp').read_bytes());pack(arm+'-control',control.read_bytes());pack('runner.py',Path(__file__).read_bytes())
 print(result.get('cases.txt',b'').decode(),result.get('cases.rc'),flush=True)
 assert len(rows)==(32 if arm in ['before','before-gcc'] else 34) and result['cases.rc'].strip()==b'0'
if __name__=='__main__':main()
