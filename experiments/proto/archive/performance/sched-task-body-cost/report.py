#!/usr/bin/env python3
"""Report native/compiled body costs without treating unmeasured rows as zero."""
from pathlib import Path
import argparse,collections,csv,gzip,hashlib,io,json,math,re,statistics,struct,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
NAMES={'4709':'task_prio','4421':'task_can_attach','4358':'sched_task_on_rq','4740':'select_task_rq_idle','4927':'select_task_rq_stop'}
def unpack(p):return gzip.decompress(p.read_bytes())
def rows(p):return list(csv.DictReader(io.StringIO(unpack(p).decode())))
def write(name,rs):
 rs=list(rs);assert rs
 with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n');w.writeheader();w.writerows(rs)
 assert (HERE/name).stat().st_size<=1000000

def elf_section(path,wanted):
 with (io.BytesIO(unpack(path)) if path.suffix=='.gz' else path.open('rb')) as f:
  header=f.read(64);assert header[:6]==b'\x7fELF\x02\x01';h=struct.unpack('<16sHHIQQQIHHHHHH',header);f.seek(h[6]);sections=[struct.unpack('<IIQQQQIIQQ',f.read(h[11])) for _ in range(h[12])];names=sections[h[13]];f.seek(names[4]);names=f.read(names[5])
  for section in sections:
   if names[section[0]:].split(b'\0',1)[0].decode()==wanted:f.seek(section[4]);return f.read(section[5])
 raise ValueError(wanted)

def native_bodies(path):
 with path.open('rb') as f:
  h=struct.unpack('<16sHHIQQQIHHHHHH',f.read(64));f.seek(h[6]);sections=[struct.unpack('<IIQQQQIIQQ',f.read(h[11])) for _ in range(h[12])];symbols=next(x for x in sections if x[1]==2);strings=sections[symbols[6]];f.seek(strings[4]);names=f.read(strings[5]);f.seek(symbols[4]);table=f.read(symbols[5]);result={}
  for pos in range(0,len(table),symbols[9]):
   name,info,other,section,value,size=struct.unpack_from('<IBBHQQ',table,pos);name=names[name:].split(b'\0',1)[0].decode()
   if name in NAMES.values() and info&15==2:
    assert name not in result and size>0;data=sections[section];f.seek(data[4]+value-data[3]);result[name]=f.read(size)
 return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--native',default='15-direct-native');p.add_argument('--compiled',default='16-direct-compiled');a=p.parse_args();out=a.out;all_samples=[];latency=[];groups={};freqs={};body_shapes=[]
 for arm,label in [('native',a.native),('compiled',a.compiled)]:
  assert unpack(out/label/'control.rc.gz').strip()==b'0'
  for clock in ['clock-before','clock-after']:assert unpack(out/label/(clock+'.gz')).strip()==b'tsc'
  bindings=rows(out/label/'bindings.csv.gz');frequencies={int(r['tsc_khz']) for r in bindings};assert len(frequencies)==1;frequency=frequencies.pop();freqs[arm]=frequency
  samples=rows(out/label/'samples.csv.gz');all_samples.extend((arm,r) for r in samples)
  grouped=collections.defaultdict(list)
  for r in samples:
   assert r['input_before']==r['input_after'];key=(arm,r['id'],r['mode'],r['copy'],r['nice'],r['direct_native'],r['repetitions']);grouped[key].append(r)
  for key,rs in grouped.items():
   _,uid,mode,copy,nice,direct,reps=key;values=sorted(int(r['tsc_ticks'])/int(reps) for r in rs);groups[key]=values
   quantile=lambda q:values[max(0,math.ceil(len(values)*q)-1)]
   latency.append(dict(arm=arm,function=NAMES[uid],id=uid,mode=mode,copy=copy,nice=nice,direct_native=direct,repetitions=reps,windows=len(rs),p50_ticks=statistics.median(values),p90_ticks=quantile(.90),p99_ticks=quantile(.99),max_ticks=max(values),p50_ns=statistics.median(values)*1e6/frequency,p99_ns=quantile(.99)*1e6/frequency))
  loads=rows(out/label/'admission.csv.gz');assert not loads if arm=='native' else len(loads)==45 and all(r['rc']=='0' for r in loads)
  if arm=='compiled':
   write('admission.csv',loads)
   for r in loads:
    log=unpack(out/label/(r['id']+'-short-'+r['mode']+'-'+r['copy']+'.verifier.gz')).decode();assert 'is safe for any args that match its prototype' in log;assert re.search(r'processed \d+ insns \(limit 1000000\)',log)
   negatives=rows(out/label/'negative.csv.gz');assert len(negatives)==5 and all(r['load_rc']=='-22' for r in negatives)
   for r in negatives:
    log=unpack(out/label/(r['id']+'-null.verifier.gz')).decode();assert 'Caller passes invalid args into func#1' in log and '(b7) r1 = 0' in log
   write('negative.csv',negatives);assert len(bindings)==45 and all(r['root_refused']=='1' for r in bindings)
 write('latency.csv',latency)
 assert len(all_samples)==75840
 # Compare the actual source field and return on every timed window, including the separate oracle.
 references={}
 for arm,r in all_samples:
  key=(r['id'],r['nice']);value=(int(r['input_before']),int(r['result'])//int(r['repetitions']));assert int(r['result'])%int(r['repetitions'])==0
  if key in references:assert references[key]==value
  references[key]=value
 write('inputs.csv',(dict(id=uid,function=NAMES[uid],nice=nice,input_word=value[0],result=value[1]) for (uid,nice),value in references.items()))
 differences=[];summary=[]
 for uid in NAMES:
  for nice in ['-10','0','10','19']:
   for mode in ['base','trusted-guard','trusted']:
    contrasts=[];values=[];controls=[];oracle=[]
    for copy in ['0','1','2']:
     median=lambda arm,m,d:statistics.median(groups[(arm,uid,m,copy,nice,d,'1024')])*1e6/freqs[arm]
     observed=median('compiled',mode,'0');control=median('compiled',mode,'1');original=median('native','native','0');delta=observed-control;contrasts.append(delta);values.append(observed);controls.append(control);oracle.append(original)
     differences.append(dict(function=NAMES[uid],id=uid,nice=nice,mode=mode,copy=copy,compiled_ns=observed,same_guest_native_ns=control,separate_native_ns=original,compiled_minus_native_ns=delta))
    summary.append(dict(function=NAMES[uid],id=uid,nice=nice,mode=mode,compiled_ns=statistics.median(values),same_guest_native_ns=statistics.median(controls),separate_native_ns=statistics.median(oracle),paired_delta_ns=statistics.median(contrasts),min_copy_delta_ns=min(contrasts),max_copy_delta_ns=max(contrasts)))
 write('differences.csv',differences);write('summary.csv',summary)
 # Compare normalized JIT bodies: all three identical-prototype checked variants use the same instructions.
 for uid in NAMES:
  for mode in ['base','trusted-guard','trusted']:
   bodies=[]
   for copy in ['0','1','2']:
    body=unpack(out/a.compiled/(uid+'-short-'+mode+'-'+copy+'.body.gz'));bodies.append(body);temporary=out/'body-audit.bin';temporary.write_bytes(body);text=subprocess.check_output(['objdump','-D','-w','-b','binary','-m','i386:x86-64',temporary]).decode();(out/(uid+'-'+mode+'-'+copy+'-body.asm.gz')).write_bytes(gzip.compress(text.encode()));instructions=[]
    for line in text.splitlines():
     fields=line.split('\t')
     if len(fields)>=3 and fields[0].strip().endswith(':') and fields[2].strip():instructions.append(fields[2].strip())
    body_shapes.append(dict(function=NAMES[uid],id=uid,mode=mode,copy=copy,bytes=len(body),instructions=len(instructions),conditional_branches=sum(x.split()[0].startswith('j') and not x.startswith('jmp') for x in instructions),trap_instructions=sum(x.startswith('ud2') for x in instructions),explicit_stack_memory=sum(bool(re.search(r'\(%r(?:bp|sp)',x)) for x in instructions),sha256=hashlib.sha256(body).hexdigest()))
   if mode=='trusted-guard':guard=bodies
   if mode=='trusted':assert bodies==guard
 temporary.unlink();write('jit-shapes.csv',body_shapes)
 # Whole-cohort source/frame inventory and honest coverage, with earlier timings kept historical.
 inventory=rows(out/('latest-inventory.csv.gz' if (out/'latest-inventory.csv.gz').exists() else 'inventory.csv.gz'));frames={r['function']:r for r in csv.DictReader((HERE/'machine-frames.csv').open())};old={r['function'] for r in csv.DictReader((HERE / '../sched-body-cost/coverage.csv').open()) if r['status']=='measured'};assert len(inventory)==190;historical_not_admitted=old-{r['function'] for r in inventory};old&={r['function'] for r in inventory};assert historical_not_admitted=={'__accumulate_pelt_segments'}
 coverage=[]
 for r in inventory:
  current=r['function'] in NAMES.values();historical=r['function'] in old;coverage.append(dict(**r,**{k:v for k,v in frames[r['function']].items() if k not in ['id','function']},timing='current task fixture' if current else 'historical scalar fixture' if historical else 'unmeasured'))
 write('inventory.csv',coverage)
 counts=dict(admitted_cohort=190,current_timed_functions=5,historical_timed_functions=len(old),untimed_functions=190-len(old)-5,historical_no_longer_admitted=len(historical_not_admitted),timing_windows=len(all_samples),timed_source_calls=sum(int(r['repetitions']) for arm,r in all_samples),admitted_forms=45,null_caller_refusals=5,context_root_binding_refusals=45,maximum_processed=13,llvm_spill_functions=sum(int(r['spill_slots'])>0 for r in frames.values()),llvm_spill_slots=sum(int(r['spill_slots']) for r in frames.values()),llvm_spill_bytes=sum(int(r['spill_bytes']) for r in frames.values()),source_null_sites=sum(int(r['inserted_null_checks']) for r in inventory),source_null_functions=sum(int(r['inserted_null_checks'])>0 for r in inventory),native_call_sites=sum(int(r['native_boundary_calls']) for r in inventory),native_call_functions=sum(int(r['native_boundary_calls'])>0 for r in inventory),loop_functions=sum(int(r['loops'])>0 for r in inventory))
 write('counts.csv',(dict(item=k,count=v) for k,v in counts.items()));print(json.dumps(counts,indent=2))
 # Existing native function bodies are read in place, never copied as an image.
 image=Path(json.loads(unpack(out/'measurement-image.json.gz'))['image'])
 if (out/'native-audit.json.gz').exists():
  audit=json.loads(unpack(out/'native-audit.json.gz'));before={name:bytes.fromhex(r['old']) for name,r in audit.items()};after={name:bytes.fromhex(r['new']) for name,r in audit.items()}
 else:
  before=native_bodies(ROOT/'.build/u-scheduler-image-storage-20261015/image/vmlinux');after=native_bodies(image/'vmlinux');(out/'native-audit.json.gz').write_bytes(gzip.compress(json.dumps({name:dict(old=before[name].hex(),new=after[name].hex()) for name in before}).encode()))
 assert set(before)==set(after)==set(NAMES.values());assert before==after
 write('native-code.csv',(dict(function=name,bytes=len(body),unchanged=1,sha256=hashlib.sha256(body).hexdigest()) for name,body in after.items()))
 for name,body in after.items():
  temporary=out/'native-audit.bin';temporary.write_bytes(body);text=subprocess.check_output(['objdump','-D','-w','-b','binary','-m','i386:x86-64',temporary]);(out/(name+'-native.asm.gz')).write_bytes(gzip.compress(text))
 temporary.unlink()
 bytecode=[]
 for uid in NAMES:
  baseline=elf_section(out/(uid+'-short-base.o.gz'),'.text');checked=elf_section(out/(uid+'-short-trusted-guard.o.gz'),'.text');assert baseline==checked;bytecode.append(dict(function=NAMES[uid],base_equals_checked=1,bytes=len(baseline),sha256=hashlib.sha256(baseline).hexdigest()))
 write('bytecode.csv',bytecode)
 identity=json.loads(unpack(out/'identities.json.gz')) if (out/'identities.json.gz').exists() else dict(image=str(image),image_sha256=hashlib.sha256((image/'arch/x86/boot/bzImage').read_bytes()).hexdigest(),frequencies_khz=freqs,compiler='LLVM18.1.3',native_machine=str(ROOT/'.build/u-scheduler-image-storage-20261015/image/vmlinux.o'))
 (out/'identities.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
if __name__=='__main__':main()
