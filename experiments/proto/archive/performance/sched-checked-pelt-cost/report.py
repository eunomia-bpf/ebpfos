#!/usr/bin/env python3
"""Extract window averages, exact results and the actual loaded machine code."""
import argparse,collections,csv,gzip,hashlib,io,json,re,statistics,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
def decoded(path):return gzip.decompress(path.read_bytes()).decode()
def rows(path):return list(csv.DictReader(io.StringIO(decoded(path))))
def table(name,data):
 data=list(data);assert data,name
 with (HERE/(name+'.csv')).open('w') as stream:
  writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for row in data for k in row)),lineterminator='\n');writer.writeheader();writer.writerows(data)
 assert (HERE/(name+'.csv')).stat().st_size<=1_000_000
def quantile(values,fraction):return sorted(values)[int(fraction*(len(values)-1))]
samples=[];loads=[];checks=[];summary=[];pairs=[]
for run in ['native','compiled']:
 folder=raw/'kvm'/run;assert decoded(folder/'control.rc.gz').strip()=='0'
 assert all(decoded(folder/(name+'.gz')).strip()=='tsc' for name in ['clock-before','clock-after'])
 assert not any(word in decoded(folder/'kernel.log.gz') for word in ['Oops:','Kernel panic'])
 rs=rows(folder/'samples.csv.gz');samples.extend(dict(run=run,**r) for r in rs)
 loads.extend(dict(run=run,**r) for r in rows(folder/'loads.csv.gz'))
 checks.extend(dict(run=run,**r) for r in rows(folder/'checks.csv.gz'))
 groups=collections.defaultdict(list);paired=collections.defaultdict(dict)
 for r in rs:
  assert int(r['count'])==1024
  key=(int(r['copy']),int(r['case']),int(r['round']));assert r['arm'] not in paired[key]
  ns=int(r['elapsed_ns'])/1024;paired[key][r['arm']]=ns
  groups[(int(r['copy']),int(r['case']),r['arm'])].append(ns)
 for (copy,case,arm),values in groups.items():
  assert len(values)==63
  summary.append(dict(run=run,copy=copy,case=case,arm=arm,windows=len(values),median_ns=statistics.median(values),p95_ns=quantile(values,.95),p99_ns=quantile(values,.99),max_ns=max(values),scope='1024-call window average, not individual-call tail'))
 if run=='compiled':
  assert len(paired)==3*8*63
  for copy in range(3):
   for case in range(8):
    subset=[v for k,v in paired.items() if k[:2]==(copy,case)]
    assert len(subset)==63 and all('checked' in v and 'native' in v for v in subset)
    comparisons=[(arm,'native') for arm in subset[0] if arm!='native']+[(arm,'checked') for arm in subset[0] if arm not in ['native','checked']]
    for arm,base in comparisons:
     differences=[v[arm]-v[base] for v in subset]
     pairs.append(dict(copy=copy,case=case,arm=arm,reference=base,pairs=len(differences),paired_median_ns=statistics.median(differences),paired_p95_ns=quantile(differences,.95),paired_p99_ns=quantile(differences,.99),scope='paired window averages; timer/context differences retained'))
costs=[]
for case in range(8):
 row=dict(case=case)
 for arm in ['native','checked','cvp','local']:
  values=[int(r['elapsed_ns'])/1024 for r in samples if r['run']=='compiled' and int(r['case'])==case and r['arm']==arm]
  assert len(values)==189
  row[arm+'_median_ns']=statistics.median(values);row[arm+'_p95_ns']=quantile(values,.95);row[arm+'_p99_ns']=quantile(values,.99)
 for arm,base in [('checked','native'),('local','native'),('local','checked'),('cvp','checked')]:
  delta=[float(r['paired_median_ns']) for r in pairs if int(r['case'])==case and r['arm']==arm and r['reference']==base]
  row[arm+'_minus_'+base+'_copy_min_ns']=min(delta);row[arm+'_minus_'+base+'_copy_max_ns']=max(delta)
 costs.append(row)
table('costs',costs)
assert all(r['source_result']==r['result'] for r in checks)
expected={}
for r in checks:
 case=int(r['case']);assert expected.setdefault(case,int(r['source_result']))==int(r['source_result'])
assert len(expected)==8
assert all(int(r['sum'])==1024*expected[int(r['case'])] for r in samples)
for r in loads:
 if not int(r['rc']):assert int(r['functions'])==2 and int(r['verified'])>0
failed=[r for r in loads if int(r['rc'])]
for r in failed:
 log=decoded(raw/'kvm/compiled'/(r['copy']+'-'+r['arm']+'.verifier.gz'))
 assert 'truncated' not in log.lower() and 'limit 1000000' in log
 r['refusal']=next((line for line in log.splitlines() if any(s in line for s in ['invalid access','invalid variable','variable offset','unbounded memory','R1 type=','invalid mem'])),log.splitlines()[-2] if len(log.splitlines())>1 else log)
code=[];instructions=[];compiled=raw/'kvm/compiled';audit=raw/'work/audit';audit.mkdir(exist_ok=True)
for metadata in sorted(compiled.glob('0-*-time_0.csv.gz')):
 label=metadata.name.split('-')[1];functions=rows(metadata);prefix=metadata.name.removesuffix('.csv.gz')
 bytecode=gzip.decompress((compiled/(prefix+'.bpf.gz')).read_bytes());jit=gzip.decompress((compiled/(prefix+'.jit.gz')).read_bytes())
 assert len(functions)==2
 for function in functions:
  name=function['function']
  if name.startswith('__wk_btf_'):function['function']=bytes.fromhex(name.removeprefix('__wk_btf_')).decode()
 assert functions[1]['function']=='__accumulate_pelt_segments'
 for n,function in enumerate(functions):
  start=int(function['bpf_offset']);end=int(functions[n+1]['bpf_offset']) if n+1<len(functions) else len(bytecode)//8
  ops=[struct.unpack_from('<BBhi',bytecode,k*8) for k in range(start,end)]
  body=jit[int(function['jit_offset']):int(function['jit_offset'])+int(function['jit_bytes'])]
  target=audit/(label+'-'+str(n)+'.bin');target.write_bytes(body)
  disassembly=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--insn-width=16',target],text=True)
  (raw/(label+'-'+str(n)+'-jit-disassembly.gz')).write_bytes(gzip.compress(disassembly.encode(),mtime=0))
  native=[]
  for line in disassembly.splitlines():
   match=re.match(r'\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$',line)
   if match:
    offset,encoded,asm=match.groups();native.append(dict(arm=label,function=function['function'],offset=int(offset,16),bytes=''.join(encoded.split()),instruction=asm))
  assert sum(len(i['bytes'])//2 for i in native)==len(body)
  instructions.extend(native)
  call_ops=[op for op in ops if op[0]==0x85]
  code.append(dict(arm=label,function=function['function'],bpf_slots=end-start,jit_bytes=len(body),x86_instructions=len(native),bpf_calls=len(call_ops),bpf_direct_calls=sum((op[1]>>4)==1 for op in call_ops),bpf_stack_stores=sum(op[0] in [0x7b,0x63,0x6b,0x73] and (op[1]&15)==10 for op in ops),x86_calls=sum(i['instruction'].startswith('call') for i in native),x86_kernel_address_guards=sum('movabs $0x800000a00000,' in i['instruction'] for i in native),x86_conditional_branches=sum(i['instruction'].startswith('j') and not i['instruction'].startswith('jmp') for i in native),jit_sha256=hashlib.sha256(body).hexdigest()))
  if n==0:
   # One expected-result call before timing and one call in the loop.
   assert sum((op[1]>>4)==1 for op in call_ops)==2
   assert any(op[0]&7==5 and op[2]<0 for op in ops)
  else:assert not call_ops
native_disassembly=subprocess.check_output(['llvm-objdump-18','-d','--disassemble-symbols=px2_native',raw/'work/control'],text=True)
(raw/'final-native-disassembly.gz').write_bytes(gzip.compress(native_disassembly.encode(),mtime=0))
assert '__fentry__' not in native_disassembly and not re.search(r'\bcallq?\s',native_disassembly)
shapes=[]
for arm in ['proof','checked','cvp','local']:
 text=subprocess.check_output(['llvm-dis-18',raw/'work'/(arm+'.bc'),'-o','-'],text=True)
 body=text.split('define i32 @__accumulate_pelt_segments',1)[1].split('\n}',1)[0]
 symbols=subprocess.check_output(['llvm-readelf-18','-s',raw/'work'/(arm+'.o')],text=True)
 symbol=next(line.split() for line in symbols.splitlines() if line.endswith(' __accumulate_pelt_segments'))
 shapes.append(dict(arm=arm,elf_slots=int(symbol[2])//8,ir_switches=body.count('switch '),ir_loads=sum(' = load ' in line for line in body.splitlines()),ir_pointer_phis=sum('phi ptr ' in line for line in body.splitlines()),integer_error_value_occurrences=body.count('-34')))
table('ir-shape',shapes)
stats=[]
for path in sorted(compiled.glob('*.verifier.gz')):
 text=decoded(path);assert 'truncated' not in text.lower()
 for count,limit in re.findall(r'processed (\d+) insns \(limit (\d+)\)',text):
  assert int(limit)==1_000_000;stats.append(dict(log=path.name,processed=count,limit=limit))
assert stats
table('samples',samples);table('summary',summary);table('paired',pairs);table('loads',loads);table('checks',checks);table('code',code);table('jit-instructions',instructions);table('verifier-stats',stats)
table('counts',list(csv.DictReader((HERE / '../archive/typed-memory/sched-composed-checks/counts.csv').open())))
inputs=re.findall(r'CASE\((\d+),(\w+)ULL,(\w+)U,(\w+)U\)',(HERE/'cases.h').read_text());assert len(inputs)==8
table('cases',[dict(case=int(n),periods=int(periods,0),first=int(first,0),last=int(last,0),source_result=expected[int(n)]) for n,periods,first,last in inputs])
table('attempts',[dict(attempt='host preparation 1',result='wchar_size module-flag conflict',resolution='compile C roots with -fshort-wchar'),dict(attempt='host preparation 2',result='u64 controller typedef collision',resolution='use local U64 alias'),dict(attempt='KVM attempt 1',result='12 EBUSY map ownership refusals before any instruction; native glibc profiling contaminated timing',resolution='explicitly remove native fentry-call attribute; retain excluded results'),dict(attempt='KVM attempt 2',result='4 EBUSY map ownership refusals; per-entry maps still supplied to all entries',resolution='return elapsed ns directly after checking the loop sum; no measurement maps')])
print(json.dumps(dict(timed_calls=sum(int(r['count']) for r in samples),windows=len(samples),successful_program_loads=sum(int(r['rc'])==0 for r in loads),refused_objects=len(failed),result_checks=len(checks),verifier_stats=len(stats),max_processed_final_object_log=max(int(r['processed']) for r in stats),max_verified_program_info=max(int(r['verified']) for r in loads),code=code),indent=2))
