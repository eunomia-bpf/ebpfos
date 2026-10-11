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
 arm=sys.argv[1];assert arm in ['before','before-gcc','before-expanded','fixed','differential','production','production-primitives','production-differential','lifetime-before','lifetime-parent-before','lifetime-wakee-before','lifetime-reference-before','lifetime-expanded-before','lifetime-final','lifetime-borrow-before','lifetime-borrow-fixed','lifetime-fixed','lifetime-matrix','lifetime-differential','landed-lifetimes','landed-matrix','landed-primitives','landed-differential']
 kernel=ROOT/('.build/wk-typed-store-abcf8e9b6/image' if arm.startswith('landed-') else '.build/wk-typed-store-9613b4be0/image' if arm.startswith('production') or arm in ['lifetime-before','lifetime-parent-before','lifetime-wakee-before','lifetime-reference-before','lifetime-expanded-before','lifetime-borrow-before'] else '.build/wk-typed-store-c6e040983/image' if arm.startswith('before') and arm!='before-gcc' else '.build/u-percpu-symbols/kernel')
 lifetime=arm=='landed-lifetimes' or (arm.startswith('lifetime-') and arm not in ['lifetime-matrix','lifetime-differential'])
 primitive=arm in ['production-primitives','landed-primitives']
 image=kernel/'arch/x86/boot/bzImage';control=BUILD/'lifetimes' if lifetime else ROOT/'.build/u-qualified-primitives/control' if primitive else BUILD/'control'
 RAW.mkdir(exist_ok=True)
 spec=importlib.util.spec_from_file_location('qualified_argument_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
 h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h);h.BUILD=BUILD;h.RAW=RAW
 if arm in ['differential','production-differential','lifetime-differential','landed-differential']:
  old=ROOT/'.build/u-percpu-core-next';outputs=[]
  for label,guest_image in [('native',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')),('candidate',image)]:
   files=[(old/('native' if label=='native' else 'bpf'),'execute')]
   if label=='candidate':files.append((old/'new.o','new.o'))
   result=h.guest(arm+'-'+label,guest_image,'/execute /new.o __acpi_release_global_lock 4 > /output/effects.csv 2> /output/effects.stderr\necho $? > /output/effects.rc',files)
   outputs.append(list(csv.DictReader(io.StringIO(result['effects.csv'].decode()))));assert result['effects.rc'].strip()==b'0',result['effects.stderr']
  assert len(outputs[0])==len(outputs[1])==4128 and outputs[0]==outputs[1]
  assert all(r['errors']==r['outside']=='0' for out in outputs for r in out)
  table('differential',[dict(arm=arm,function='__acpi_release_global_lock',sequential_pairs=4096,concurrent_rounds=32,concurrent_calls_per_arm=8192,differences=0,raw=str(RAW.relative_to(ROOT)))])
  table('identities',[dict(arm=arm,path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in [image,Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage'),old/'native',old/'bpf',old/'new.o',old/'retries/1841.bc']])
  for p in [old/'native',old/'bpf',old/'new.o',old/'retries/1841.bc']:pack('differential-artifacts/'+p.name,p.read_bytes())
  pack('runner.py',Path(__file__).read_bytes());print('4096 pairs and 32 four-CPU rounds match',flush=True);return
 mode='component' if primitive else 'fixed' if arm in ['production','lifetime-matrix','landed-matrix'] else arm
 result=h.guest(arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n/control '+mode+' > cases.txt 2>&1\necho $? > cases.rc',[(control,'control')])
 output=result.get('cases.txt',b'').decode()
 cases=re.findall(r'(?:ARGUMENT|QUALIFIED) case=(\S+)(?: qualification=\S+)? admitted=(\d+) errno=(\d+)',output);rows=[]
 for name,admitted,error in cases:
  log=result[name+'.verifier'].decode()
  message='; '.join(l for l in log.splitlines() if any(x in l for x in ['processed ','invalid ','access user','access percpu','safe for any','incompatible address space','qualified pointer','modeled global lifetime','modeled lifetime cannot','Caller passes','pointer store:','type=rcu','R2 type=','not registered','field authority','cannot write','prohibited','expected to be','not a BTF pointer']))
  rows.append(dict(arm=arm,case=name,admitted=int(admitted),errno=int(error),executed=0,message=message,raw=str(RAW.relative_to(ROOT))+'/'+arm+'-outputs.tar.gz'))
 if rows:table('verdicts',rows)
 table('identities',[dict(arm=arm,path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in [image,kernel/'vmlinux',kernel/'.config',control]])
 source='global_lifetimes.cpp' if lifetime else 'qualified_primitives.cpp' if primitive else 'qualified_arguments.cpp'
 pack(arm+'-source.cpp',(ROOT/'tests/typed-kernel-memory'/source).read_bytes());pack(arm+'-control',control.read_bytes());pack(arm+'-configuration',(kernel/'.config').read_bytes());pack('runner.py',Path(__file__).read_bytes())
 print(result.get('cases.txt',b'').decode(),result.get('cases.rc'),flush=True)
 assert len(rows)==(6 if arm in ['lifetime-expanded-before','lifetime-final','lifetime-borrow-before','lifetime-borrow-fixed','landed-lifetimes'] else 4 if arm in ['lifetime-reference-before','lifetime-fixed'] else 2 if lifetime else 15 if primitive else 32 if arm in ['before','before-gcc'] else 34) and result['cases.rc'].strip()==b'0'
 if arm=='lifetime-fixed':assert all(not r['admitted'] for r in rows)
 if arm in ['lifetime-final','lifetime-borrow-fixed','landed-lifetimes']:assert all(bool(r['admitted'])==r['case'].endswith('untrusted-read') for r in rows)
if __name__=='__main__':main()
