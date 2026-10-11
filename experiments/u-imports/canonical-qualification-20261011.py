#!/usr/bin/env python3
"""Fifteen qualifier controls on real, unmodified canonical-config L1 BTF."""
import csv,gzip,hashlib,importlib.util,io,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-canonical-qualification'
RAW=ROOT/'results/u-canonical-qualification-20261011'
PREFIX=ROOT/'experiments/u-imports/canonical-qualification-20261011'
def packed(name,data):
 p=RAW/(name+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def table(label,rows):
 p=Path(str(PREFIX)+'-'+label+'.csv');old=[]
 if p.exists():
  with p.open() as f:old=[r for r in csv.DictReader(f) if r['arm']!=rows[0]['arm']]
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(old+rows)
def main():
 arm=sys.argv[1];assert arm in ['before','fixed','differential']
 BUILD.mkdir(exist_ok=True);RAW.mkdir(exist_ok=True)
 spec=importlib.util.spec_from_file_location('canonical_qualification_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h);h.BUILD=BUILD;h.RAW=RAW
 pin='ef7172974' if arm=='before' else 'c6e040983'
 kernel=ROOT/('.build/wk-typed-store-'+pin+'/image');image=kernel/'arch/x86/boot/bzImage'
 control=ROOT/'.build/u-qualified-primitives/control'
 if arm!='differential':
  result=h.guest(arm,image,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n/control '+('component' if arm=='fixed' else 'before')+' > cases.txt 2>&1\necho $? > cases.rc',[(control,'control')])
  cases=re.findall(r'QUALIFIED case=(\S+) qualification=(\S+) admitted=(\d+) errno=(\d+)',result.get('cases.txt',b'').decode())
  rows=[]
  for name,qualifier,admitted,error in cases:
   log=result[name+'.verifier'].decode()
   message='; '.join(l for l in log.splitlines() if any(x in l for x in ['processed ','invalid ','access user','access percpu','expected=','Caller passes','only read','safe for any','destination is not writable','incompatible address space','cannot write','R1 type=']))
   rows.append(dict(arm=arm,case=name,qualification=qualifier,admitted=int(admitted),errno=int(error),executed=0,message=message,raw=str(RAW.relative_to(ROOT))+'/'+arm+'-outputs.tar.gz'))
  if rows:table('verdicts',rows)
  packed(arm+'-source.cpp',(ROOT/'tests/typed-kernel-memory/qualified_primitives.cpp').read_bytes());packed(arm+'-control',control.read_bytes());packed(arm+'-configuration',(kernel/'.config').read_bytes())
  table('identities',[dict(arm=arm,path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in [image,kernel/'vmlinux',control,kernel/'.config']])
  print(result.get('cases.txt',b'').decode(),result.get('cases.rc'),flush=True)
  assert len(rows)==15 and result['cases.rc'].strip()==b'0'
  assert all(r['qualification']!='absent' for r in rows if not r['case'].startswith('stack-'))
 else:
  old=ROOT/'.build/u-percpu-core-next';native=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage');outputs=[]
  for label,guest_image in [('native',native),('candidate',image)]:
   files=[(old/('native' if label=='native' else 'bpf'),'execute')]
   if label=='candidate':files.append((old/'new.o','new.o'))
   command='/execute /new.o __acpi_release_global_lock 4 > /output/effects.csv 2> /output/effects.stderr\necho $? > /output/effects.rc'
   result=h.guest('differential-'+label,guest_image,command,files)
   outputs.append(list(csv.DictReader(io.StringIO(result['effects.csv'].decode()))));assert result['effects.rc'].strip()==b'0',result['effects.stderr']
  assert len(outputs[0])==len(outputs[1])==4128 and outputs[0]==outputs[1]
  assert all(r['errors']==r['outside']=='0' for out in outputs for r in out)
  table('differential',[dict(arm=arm,function='__acpi_release_global_lock',sequential_pairs=4096,concurrent_rounds=32,concurrent_calls_per_arm=8192,differences=0,raw=str(RAW.relative_to(ROOT)))])
  paths=[image,native,old/'native',old/'bpf',old/'new.o',old/'retries/1841.bc']
  table('identities',[dict(arm=arm,path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in paths])
  for p in paths[2:]:packed('differential-artifacts/'+p.name,p.read_bytes())
  print('4096 pairs, 32 four-CPU rounds, zero differences',flush=True)
 packed('runner.py',Path(__file__).read_bytes())
if __name__=='__main__':main()
