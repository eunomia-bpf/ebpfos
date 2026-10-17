#!/usr/bin/env python3
"""Preserve machine instructions, exact deltas and normal load receipts."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,struct,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();rt=ROOT/'.build/rt-scheduler-frontier-20261015-07'
def zipped(p):return gzip.decompress(p.read_bytes())
def read(p):return list(csv.DictReader(io.StringIO(zipped(p).decode())))
def write(n,rows):
 with (HERE/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/n).stat().st_size<=1000000

def parse(text):
 rows=[]
 for line in text.splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)\s*(\S.*)$',line)
  if m and not re.fullmatch(r'(?:[0-9a-f]{2}\s*)+',m[3]):rows.append(dict(address=int(m[1],16),bytes=bytes.fromhex(m[2]).hex(),instruction=m[3]))
 return rows
allrows=[];admissions=[];code={};canonical={};selected=[]
for form in ['baseline','grouped']:
 raw=out/form/'dump';funcs=read(raw/'functions.csv.gz');data=zipped(raw/(form+'.jit.gz'));names={int(x['address']):x['function'] for x in funcs};admissions+=read(raw/'admission.csv.gz')
 for f in funcs:
  body=data[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];binary=out/'work/decode.bin';binary.write_bytes(body)
  text=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(int(f['address'])),str(binary)],text=True);(out/'code').mkdir(exist_ok=True);(out/'code'/(form+'-'+f['function']+'.asm.gz')).write_bytes(gzip.compress(text.encode()));insns=parse(text);code[form,f['function']]=insns
  # Mask only displacement bytes of direct CALL, retaining its resolved
  # callee identity. Other data/address/instruction differences remain visible.
  normalized=[]
  for x in insns:
   b=bytes.fromhex(x['bytes']);target=''
   if b[:1]==b'\xe8' and len(b)==5:
    dest=x['address']+5+struct.unpack('<i',b[1:])[0];target=names.get(dest,str(dest));b=b'\xe8\0\0\0\0'
   normalized.append((b.hex(),target))
   if f['function'] in ['init_rt_rq','sched_cpu_starting','update_max_interval','nr_running','nr_iowait','nr_context_switches']:
    offset=x['address']-int(f['address']);role='source computation/addressing'
    if offset<=16 or x['instruction'].startswith(('push','pop','leave','ret','sub    $')):role='entry/frame/saved register'
    if re.search(r'-0x[0-9a-f]+\(%rbp\)',x['instruction']):role='spill store/reload'
    if target:role='unchanged source boundary call'
    if x['instruction'].startswith(('test','j','ud2')):role='source/proof branch;full path retained'
    if 'tzcnt' in x['instruction']:role='existing checked bit scan'
    selected.append(dict(form=form,function=f['function'],offset=offset,**x,origin=role,callee=target))
  canonical[form,f['function']]=normalized
  stack=[x for x in insns if re.search(r'-0x[0-9a-f]+\(%rbp\)',x['instruction'])]
  allrows.append(dict(form=form,function=f['function'],jit_bytes=f['jit_bytes'],instructions=len(insns),stack_operands=len(stack),calls=sum(x['instruction'].startswith('call') for x in insns)))
write('bodies.csv',allrows);write('instructions.csv',selected)
changes=[]
for form in ['grouped']:
 for x in allrows:
  if x['form']!='baseline':continue
  key=(form,x['function']);new=next((y for y in allrows if (y['form'],y['function'])==key),None)
  changes.append(dict(form=form,function=x['function'],before_bytes=x['jit_bytes'],after_bytes=new['jit_bytes'] if new else 0,before_instructions=x['instructions'],after_instructions=new['instructions'] if new else 0,before_stack_operands=x['stack_operands'],after_stack_operands=new['stack_operands'] if new else 0,same_normalized_code=canonical.get(key)==canonical['baseline',x['function']]))
write('changes.csv',changes)
for x in read(out/'context/dump/admissions.csv.gz'):admissions.append(dict(x,form='replacement-'+x['form']))
write('admissions.csv',admissions)
rows=json.loads(zipped(out/'identities.json.gz'));write('identities.csv',rows)
summary=json.loads(zipped(out/'controls/summary.json.gz'));write('controls.csv',summary['controls']);write('effect-controls.csv',[{k:v for k,v in summary.items() if k!='controls'}])
# Matching native code and its caller setup are already preserved in the
# preceding readback. Dump the native lock function again for this delta.
text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble=init_rt_rq',str(rt/'coherent-substrate-image/vmlinux')],text=True);(out/'native-init-rt-rq.asm.gz').write_bytes(gzip.compress(text.encode()));write('native-instructions.csv',parse(text))
text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble=add_subprog',str(rt/'coherent-substrate-image/vmlinux')],text=True);(out/'verifier-subprogram-cap.asm.gz').write_bytes(gzip.compress(text.encode()));limit=next(x for x in parse(text) if re.search(r'cmp\s+\$0x800,%rax',x['instruction']));write('verifier-limit.csv',[dict(image='RT retained image',subprogram_cap=2048,upstream_parent_cap=256,**limit,new_limit_changes=0,upstream_limit_replay=False)])
raw=out/'switch/compiled/compiled';switch=json.loads(zipped(raw/'summary.json.gz'));assert switch['cells']==135 and switch['observers']==0 and switch['errors']==0;write('switch.csv',[switch]);write('journal.csv',read(raw/'journal.csv.gz'))
entries=read(raw/'entry-code.csv.gz');exports=read(raw/'exports.csv.gz');prefix={};targets={}
for version in ['1','2']:
 data=zipped(raw/(version+'.jited.gz'));cursor=0
 for f in exports:
  if f['version']!=version:continue
  prefix[version,f['function']]=data[cursor:cursor+16];targets[version,f['function']]=int(f['address']);cursor+=int(f['jit_bytes'])
 assert cursor==len(data)
checks=[]
for x in entries:
 b=struct.pack('<QQ',int(x['first']),int(x['second']));want=targets[x['version'],x['function']];actual=int(x['address'])+5+struct.unpack('<i',b[1:5])[0] if x['kind']=='native' and b[0]==0xe9 else int(x['address']);match=actual==want if x['kind']=='native' else b==prefix[x['version'],x['function']];assert x['rc']=='0' and match;checks.append(dict(version=x['version'],function=x['function'],kind=x['kind'],address=x['address'],bytes=b.hex(),target=want,matched=match))
assert len(checks)==540;write('entry-code.csv',checks)
# No timing values are read or extracted.
print('entry checks',len(checks),'switch',switch)
print('isolated changed bodies',[x['function'] for x in changes if x['form']=='grouped' and not x['same_normalized_code']])
for x in allrows:
 if x['function']=='init_rt_rq':print(x)

# Explain every non-call change in the cold driver separately from source bodies.
driver=[]
for form in ['grouped']:
 before=code['baseline','__wk_load_component'];after=code[form,'__wk_load_component'];assert len(before)==len(after)
 for i,(x,y) in enumerate(zip(before,after)):
  if x['instruction']==y['instruction']:continue
  if x['instruction'].startswith('call') and y['instruction'].startswith('call'):continue
  assert x['instruction'].startswith('movabs') and y['instruction'].startswith('movabs')
  driver.append(dict(form=form,index=i,before=x['instruction'],after=y['instruction'],origin='driver map address relocation;not source-entry call path'))
write('driver-relocations.csv',driver)

writer_counts=[int(x) for x in re.findall(r'field-authority rc=0 functions=143 records=(\d+)',zipped(raw/'controller.log.gz').decode())]
assert len(writer_counts)==2 and sum(writer_counts)==len(zipped(raw/'field-authority.csv.gz').splitlines())
for version,label in [('1','first'),('2','second')]:
 writer_rows=writer_counts[int(version)-1]
 result=json.loads(zipped(raw/(label+'.json.gz')));proof=zipped(raw/(label+'.verifier.gz')).decode();processed=int(re.search(r'processed (\d+) insns',proof)[1])
 admissions.append(dict(form='switch-'+label,result=result['rc'],writer_rows=writer_rows,functions=sum(x['version']==version for x in exports),slots=len(zipped(raw/(version+'.xlated.gz')))//8,verified=processed,jit_bytes=len(zipped(raw/(version+'.jited.gz')))))
write('admissions.csv',admissions);print('complete-object load requests',len(admissions))

# Static instruction paths, derived from the single backedge and exact source
# trip count. These are code counts, not measured instruction events or time.
paths=[];parts=[];origins=[]
for form,iterations in [('baseline',100),('grouped',25)]:
 body=[x for x in selected if x['form']==form and x['function']=='init_rt_rq'];start=int(body[0]['address']);back=[]
 for i,x in enumerate(body):
  jump=re.match(r'j\w+\s+0x([0-9a-f]+)',x['instruction'])
  if jump and int(jump[1],16)<int(x['address']):back.append((i,int(jump[1],16)))
 assert len(back)==1
 end,target=back[0];begin=next(i for i,x in enumerate(body) if int(x['address'])==target)
 assert not any(x['instruction'].startswith('j') for x in body[begin:end])
 prefix=sum(x['instruction']!='ud2' for x in body[:begin]);suffix=len(body)-end-1;per=end-begin+1
 paths.append(dict(form=form,source_iterations=100,groups=iterations,prefix_instructions=prefix,instructions_per_group=per,suffix_instructions=suffix,total_instructions=prefix+per*iterations+suffix,kind='derived non-NULL returning path;not measured'))
 if form=='baseline':
  groups=[('entry and setup',set(range(0,17))),('word address/index',set(range(17,24))|{26,27}),('list stores',{24,25}),('source bit clear',{28}),('instruction ABI results',{29,30,31}),('loop control',{32,33,34,35}),('delimiter and final fields',set(range(36,59)))]
 else:
  groups=[('entry and setup',set(range(0,17))),('list addresses',{17,18,35,36,47,48,59,60}),('list stores',{19,20,37,38,49,50,61,62}),('word address/index',set(range(21,31))|{39,40,41,42,51,52,53,54,64,65,66}),('source bit clear',{31,43,55,67}),('instruction ABI results',{32,33,34,44,45,46,56,57,58,68,69,70}),('loop control',{63,71,72,73}),('delimiter and final fields',set(range(74,97)))]
 assert set.union(*(xs for _,xs in groups))==set(range(len(body)))
 for i,x in enumerate(body):
  category=next(name for name,xs in groups if i in xs)
  if i<17:
   category=next(n for n,indices in [('entry prefix',{0,1,2,5}),('base frame',{3,4}),('saved registers',{6,7,8,9}),('argument copy',{10}),('NULL failure check',{11,12,13}),('loop setup',{14,15,16})] if i in indices)
  tail=i-(36 if form=='baseline' else 74)
  if tail>=0:
   category=next(n for n,indices in [('bitmap word address',{0,1}),('delimiter bit constant',{2}),('source delimiter bit set',{3}),('instruction ABI results',{4,5,6}),('priority constant',{7}),('priority stores',{8,9}),('zero materialization',{10}),('final scalar fields',{11,12}),('list-tail address',{13,14}),('final list links',{15,16}),('restored registers',{17,18,19,20}),('base frame',{21}),('return',{22})] if tail in indices)
  origins.append(dict(form=form,index=i,offset=x['offset'],bytes=x['bytes'],instruction=x['instruction'],origin=category))
write('paths.csv',paths);write('initializer-instructions.csv',origins)
# Native loop4..10 repeats100 times, with4 prefix and10 suffix instructions.
write('remaining.csv',[dict(origin=n,compiled_instructions=c,native_instructions=v,extra=c-v) for n,c,v in [('entry and setup',16,4),('volatile list stores',200,200),('source bit clears',100,100),('word address/index',525,0),('list addresses',200,0),('instruction ABI results',300,0),('loop control',100,400),('delimiter/final stores/return',23,10)]])
assert sum(x['total_instructions'] for x in paths)==1939+1464

# Include the native-entry routing prefix when reading the whole call path.
whole=[dict(form='native',caller_CALL=1,native_entry_prefix_before_JIT=0,body=714,total_from_CALL=715,kind='derived;not timed')]
for x in paths:
 n=x['total_instructions'];whole.append(dict(form=x['form'],caller_CALL=1,native_entry_prefix_before_JIT=2,body=n,total_from_CALL=n+3,kind='derived;not timed'))
write('call-path.csv',whole)
