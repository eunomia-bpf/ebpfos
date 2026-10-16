#!/usr/bin/env python3
"""Inspect actual-source positive and deliberate structural nonmatches."""
import argparse,csv,gzip,json,os,re,subprocess,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve();d=json.load(gzip.open(raw/'identity.json.gz'));w=raw/'work/host';w.mkdir(exist_ok=True);env=dict(os.environ,EBPFOS_TYPE_BTF=d['image']+'/vmlinux')
with zipfile.ZipFile(Path(d['baseline'])/'module-sources.zip') as z:source=gzip.decompress(z.read('units/4302.bc.gz'))
s=subprocess.check_output(['llvm-dis-18','-o','-'],input=source).decode();line=next(l for l in s.splitlines() if 'call i64 asm' in l and '!ebpfos.koperation.memory' in l);footprint=re.search(r'!ebpfos.koperation.memory !(\d+)',line).group(1);gep=next(l for l in s.splitlines() if '%bit.word = getelementptr' in l)
variants={
 'original-lowered-atomic':(s,1),
 'private-object':(s.replace('section ".ksyms", ',''),0),
 'larger-real-global':(s.replace('external global { [1 x %struct.cpumask] }','external global { [2 x %struct.cpumask] }'),0),
 'constant-index':(s.replace(gep,gep.replace('i64 %3','i64 0')),0),
 'nonzero-base-offset':(s.replace('ptr @sd_sysctl_cpus, i64 %3','ptr getelementptr (i8, ptr @sd_sysctl_cpus, i64 8), i64 %3'),0),
 'escaping-address':(s.replace(gep,gep+'\n  %escaped = ptrtoint ptr %bit.word to i64'),0),
 'read-only-footprint':(s.replace('!'+footprint+' = !{i32 0, i32 8, i1 true}','!'+footprint+' = !{i32 0, i32 8, i1 false}'),0),
 'llvm-atomic-ordering':(s.replace(line,'  %5 = atomicrmw xor ptr %bit.word, i64 1 syncscope("system") seq_cst, align 8'),1),
}
records=[];positive=None
for name,(text,expected) in variants.items():
 before=w/(name+'.ll');after=w/(name+'.bc');before.write_text(text)
 r=subprocess.run(['opt-18','-load-pass-plugin='+str(raw/'work/checks.so'),'-passes=proto-atomic-word-check,verify',before,'-o',after],env=env,capture_output=True);assert not r.returncode,r.stderr.decode();stats=json.loads(r.stdout);assert stats['checks']==expected,(name,stats)
 new=subprocess.check_output(['llvm-dis-18',after,'-o','-'],text=True)
 if name=='original-lowered-atomic':
  positive=new;operation=re.search(r'asm sideeffect (".*?", ".*?")\(',line).group(1);assert operation in new
  assert new.index('atomic.word.outside = icmp ne')<new.index(operation)
  assert '%bit.word =' not in new and 'atomic.word.address = getelementptr i64, ptr @sd_sysctl_cpus, i64 0' in new
 if name=='llvm-atomic-ordering':assert 'atomicrmw xor ptr %atomic.word.address, i64 1 syncscope("system") seq_cst, align 8' in new
 records.append(dict(control=name,checks=stats['checks'],expected=expected,result='pass'))
p=w/'repeat.ll';p.write_text(positive);r=subprocess.run(['opt-18','-load-pass-plugin='+str(raw/'work/checks.so'),'-passes=proto-atomic-word-check,verify',p,'-disable-output'],env=env,capture_output=True);assert not r.returncode and json.loads(r.stdout)['checks']==0
records.append(dict(control='repeat-pass',checks=0,expected=0,result='pass'));(raw/'host-controls.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()));print(records)
