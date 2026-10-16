#!/usr/bin/env python3
"""Structural controls on the real tracepoint unit; no execution claims."""
import argparse,gzip,json,os,pathlib,re,subprocess
p=argparse.ArgumentParser();p.add_argument('--raw',type=pathlib.Path,required=True);a=p.parse_args();raw=a.raw.resolve();identity=json.load(gzip.open(raw/'identity.json.gz'));work=raw/'work/host';work.mkdir(exist_ok=True)
source=gzip.decompress((pathlib.Path(identity['parent'])/'units/4291.bc.gz').read_bytes());original=subprocess.check_output(['llvm-dis-18','-o','-'],input=source).decode();env=dict(os.environ,EBPFOS_TYPE_BTF=identity['image']+'/vmlinux')
rmw=[line for line in original.splitlines() if '!ebpfos.koperation.percpu-rmw' in line and 'call ' in line];assert len(rmw)==2
# This test is tied to this inspected source unit, unlike the compiler rule.
operand=re.search(r'\(ptr (%[-\w.]+), i64',rmw[0]).group(1);assert all('(ptr '+operand+', i64' in x for x in rmw)
variants={'real-unit':original,'without-operand-contract':re.sub(r', !ebpfos.koperation.percpu-rmw !\d+','',original),'constant-null-not-a-loaded-address':original.replace('(ptr '+operand+', i64','(ptr null, i64')}
results=[]
for label,text in variants.items():
 before=work/(label+'.ll');after=work/(label+'.bc');before.write_text(text)
 r=subprocess.run(['opt-18','-load-pass-plugin='+str(raw/'work/checks.so'),'-passes=proto-percpu-operand-check,verify',str(before),'-o',str(after)],env=env,capture_output=True);assert r.returncode==0,r.stderr.decode();stats=json.loads(r.stdout);expected=1 if label=='real-unit' else 0;assert stats['operand_checks']==expected,stats
 transformed=subprocess.check_output(['llvm-dis-18',str(after),'-o','-'],text=True)
 assert transformed.count('!ebpfos.koperation.percpu-rmw')==text.count('!ebpfos.koperation.percpu-rmw')
 if expected:
  assert len(re.findall(r'icmp eq ptr '+re.escape(operand)+', null',transformed))==1
  assert transformed.index('icmp eq ptr '+operand+', null')<transformed.index(next(x for x in transformed.splitlines() if '!ebpfos.koperation.percpu-rmw' in x and 'call ' in x))
  assert transformed.count('load volatile ptr, ptr @tracepoint_srcu')==original.count('load volatile ptr, ptr @tracepoint_srcu')
 results.append(dict(control=label,checks=stats['operand_checks'],expected=expected,result='pass'))
(raw/'host-controls.json.gz').write_bytes(gzip.compress(json.dumps(results).encode()));print(results)
