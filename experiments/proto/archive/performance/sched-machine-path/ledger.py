#!/usr/bin/env python3
"""Classify every dumped instruction and preserve native caller windows."""
from pathlib import Path
import csv,gzip,re,json,hashlib,subprocess,collections,struct,io
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());OUT=ROOT/'results/proto-sched-machine-path-20261016-01'
def read(p):return list(csv.DictReader(p.open()))
def write(n,rows):
 with (HERE/n).open('w') as f:
  t=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');t.writeheader();t.writerows(rows)
 assert (HERE/n).stat().st_size<=1000000
# RT independently reviewed the same original bodies. Reuse its per-instruction
# semantic correspondence only where instruction index, mnemonic and length match.
review=read(ROOT/'experiments/rt-live/machine-code-data/instructions.csv')
reviewed={}
for n in {x['function'] for x in review if x['form']=='jit'}:
 for i,x in enumerate(x for x in review if x['form']=='jit' and x['function']==n):reviewed[n,i]=x
# These are source/code-generation groups, not a claim that equal opcodes
# have equal cost or that every group is redundant.
for form in ['base','scan']:
 rows=read(HERE/(form+'-instructions.csv'))
 for x in rows:
  n=x['function'];o=int(x['offset']);a=x['assembly'];role=x['role'];action='retain source operation / ordinary register allocation'
  if o in [9,16]:role='extra stock JIT entry instruction';action='stock ABI;no JIT/bytecode patch'
  if n.startswith('__ebpfos_scalar_computation.nr_'):role='expanded bit search and its call frame';action='removed from callers by checked TZCNT lowering'
  if n.startswith('__ebpfos_native_member_'):role='typed native forwarding boundary';action='retain until caller can discharge the same typed/context contract directly'
  if n=='cputime_adjust' and 268<=o<403:role='split128-bit multiply';action='native uses MULQ;U wide-arithmetic lowering work;do not substitute native policy'
  if n=='cputime_adjust' and 403<=o<505:role='64-step restoring divide';action='native uses DIVQ;guarded word divide is being integrated by U;nonzero-high path remains'
  if '%rbp)' in a and '-' in a:role='saved value or spill';action='shorten live ranges/share duplicate scalar computation;retain necessary saved arguments'
  if a.startswith('mov') and '$0xffffffff81' in a:role='global address materialization';action='BPF register-address ISA;normal binding;not a per-call symbol lookup'
  if x['mnemonic']=='call':
   t=x['call_or_jump_target'];role='shared source native call' if t.startswith('_raw_spin') or t=='__lock_text_start' else 'typed per-CPU pointer helper' if t=='bpf_per_cpu_ptr' else 'compiled forwarding wrapper' if t.startswith('__ebpfos_native_member_') else 'expanded scalar helper' if t.startswith('__ebpfos_scalar_computation') else 'instruction/function boundary'
   action='removed' if role=='expanded scalar helper' else 'retain current checked contract;exact target included in calls CSV'
  if 'tzcnt'==x['mnemonic']:role='single checked machine instruction';action='existing34-instruction proof;stock admission;no native algorithm fallback'
  equivalent='source/native arithmetic and data flow; full native instructions retained'
  prior=reviewed.get((n,int(x['index'])))
  if prior and prior['instruction'].split()[0]==x['mnemonic'] and len(bytes.fromhex(prior['bytes']))==len(bytes.fromhex(x['bytes'])):
   role=prior['origin'];equivalent=prior['native_equivalent'];action=prior['action']
  if n.startswith('__ebpfos_scalar_computation.nr_'):
   role='outlined bit search frame' if o<20 or x['mnemonic'] in ['ret','leave'] else 'expanded bit search'
   equivalent='one native TZCNT; next result is its index plus one';action='removed with checked TZCNT and shared next result'
  if n in ['nr_iowait','nr_running','nr_context_switches']:
   if role=='source/code generation':equivalent='native bitmap scan / source counter accumulation'
   if x['mnemonic']=='call' and x['call_or_jump_target']=='bpf_per_cpu_ptr':equivalent='native __per_cpu_offset[cpu] load plus address calculation'
   if role=='checked kernel access':equivalent='native direct source field/global load'
  if n=='cputime_adjust' and o in [34,37,40,43]:
   role='saved source argument';equivalent='four native argument copies before source lock';action='preserve arguments across shared native calls'
  x['role']=role;x['native_equivalent']=equivalent;x['action']=action
 write(form+'-classified.csv',rows)
comparisons=[]
before={x['function']:x for x in read(HERE/'base-code-counts.csv')};after={x['function']:x for x in read(HERE/'scan-code-counts.csv')}
for n,x in before.items():
 y=after.get(n);comparisons.append(dict(function=n,native_instructions=x['native_instructions'],base_jit_bytes=x['jit_bytes'],base_instructions=x['instructions'],base_calls=x['calls'],scan_jit_bytes=y['jit_bytes'] if y else 'unreachable',scan_instructions=y['instructions'] if y else 0,scan_calls=y['calls'] if y else 0))
write('comparison.csv',comparisons)
# Actual five-byte entry jumps from the successful observer-free switch.
raw=OUT/'switch2/compiled/compiled'
raw_code=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'entry-code.csv.gz').read_bytes()).decode())))
exports=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'exports.csv.gz').read_bytes()).decode())));targets={};prefixes={}
for version in ['1','2']:
 data=gzip.decompress((raw/(version+'.jited.gz')).read_bytes());offset=0
 for x in exports:
  if x['version']!=version:continue
  targets[version,x['function']]=int(x['address']);prefixes[version,x['function']]=data[offset:offset+16];offset+=int(x['jit_bytes'])
 assert offset==len(data)
r=[]
for x in raw_code:
 assert x['rc']=='0';data=struct.pack('<QQ',int(x['first']),int(x['second']));target=targets[x['version'],x['function']]
 actual=int(x['address'])+5+struct.unpack_from('<i',data,1)[0] if x['kind']=='native' and data[0]==0xe9 else int(x['address'])
 matched=actual==target if x['kind']=='native' else data==prefixes[x['version'],x['function']]
 assert matched,(x,hex(actual),hex(target));r.append(dict(version=x['version'],function=x['function'],kind=x['kind'],address=x['address'],bytes=data.hex(),actual_jit_target=actual,matched=matched))
assert len(r)==540;write('entry-code.csv',r)

journal=list(csv.DictReader(__import__('io').StringIO(gzip.decompress((raw/'journal.csv.gz').read_bytes()).decode())));write('journal.csv',journal)
for x in journal:
 if x['step'] in ['native-to-first','first-to-second','rollback-native','close']:assert x['result']=='0'
summary=json.loads(gzip.decompress((raw/'summary.json.gz').read_bytes()));assert summary['cells']==135 and summary['observers']==0 and summary['errors']==0
admissions=[]
for form in ['base','scan']:
 for x in __import__('io').StringIO(gzip.decompress((OUT/form/'dump/admission.csv.gz').read_bytes()).decode()):pass
 admissions+=list(csv.DictReader(__import__('io').StringIO(gzip.decompress((OUT/form/'dump/admission.csv.gz').read_bytes()).decode())))
for x in csv.DictReader(__import__('io').StringIO(gzip.decompress((OUT/'context/dump/admissions.csv.gz').read_bytes()).decode())):admissions.append(dict(x,form='context-'+x['form']))
write('admissions.csv',admissions)
ident=[]
for p in [OUT/'work'/n for n in ['component-final.bc','base.o','scan.o','fields.tsv','entry-sites.json']]+[ROOT/'.build/rt-scheduler-frontier-20261015-07/coherent-substrate-image/vmlinux']:
 ident.append(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
write('identities.csv',ident)
print('Instructions classified;all540 entry/prefix checks match;135 active with0 observers;no timings extracted')

# Full native image and full caller bodies were dumped in raw; retain small
# caller windows and all directly named boundary bodies beside this analysis.
def parse_native(lines):
 rows=[]
 for line in lines:
  m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)\s*([^\s].*)$',line)
  if m and not re.fullmatch(r'(?:[0-9a-f]{2}\s*)+',m[3]):rows.append(dict(address=int(m[1],16),bytes=m[2].strip(),assembly=m[3].strip()))
 return rows
sections={};name=None
with gzip.open(OUT/'native-all.asm.gz','rt') as f:
 for line in f:
  header=re.match(r'^[0-9a-f]+ <(.+)>:$',line)
  if header:name=header[1];sections[name]=[]
  elif name:sections[name].append(line.rstrip())
windows=[]
for site in read(HERE/'native-callers.csv'):
 body=parse_native(sections[site['caller']]);index=next(i for i,x in enumerate(body) if x['address']==int(site['address']))
 for j in range(max(0,index-10),min(len(body),index+6)):
  windows.append(dict(caller=site['caller'],target=site['target'],call_address=site['address'],relative_instruction=j-index,**body[j]))
write('caller-windows.csv',windows)
boundaries=[]
for name in ['bpf_per_cpu_ptr','native_irq_disable','native_irq_enable','_raw_spin_lock_irqsave','_raw_spin_lock','_raw_spin_unlock','_raw_spin_unlock_irqrestore']:
 # Kallsyms can alias irqsave with __lock_text_start. ELF keeps its source name.
 if name in sections:
  for x in parse_native(sections[name]):boundaries.append(dict(function=name,**x))
write('native-boundaries.csv',boundaries)
