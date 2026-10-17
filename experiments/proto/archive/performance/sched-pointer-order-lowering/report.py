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
for form in ['baseline','ordered','composed']:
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
   if f['function'] in ['double_rq_lock','sched_cpu_starting','update_max_interval','nr_running','nr_iowait','nr_context_switches']:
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
for form in ['ordered','composed']:
 for x in allrows:
  if x['form']!='baseline':continue
  key=(form,x['function']);new=next((y for y in allrows if (y['form'],y['function'])==key),None)
  changes.append(dict(form=form,function=x['function'],before_bytes=x['jit_bytes'],after_bytes=new['jit_bytes'] if new else 0,before_instructions=x['instructions'],after_instructions=new['instructions'] if new else 0,before_stack_operands=x['stack_operands'],after_stack_operands=new['stack_operands'] if new else 0,same_normalized_code=canonical.get(key)==canonical['baseline',x['function']]))
write('changes.csv',changes)
for x in read(out/'context/dump/admissions.csv.gz'):admissions.append(dict(x,form='replacement-'+x['form']))
write('admissions.csv',admissions)
rows=json.loads(zipped(out/'identities.json.gz'));write('identities.csv',rows)
summary=json.loads(zipped(out/'controls2/summary.json.gz'));write('controls.csv',summary['eligibility']);write('effect-controls.csv',[{k:v for k,v in summary.items() if k!='eligibility'}])
# Matching native code and its caller setup are already preserved in the
# preceding readback. Dump the native lock function again for this delta.
text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble=double_rq_lock',str(rt/'coherent-substrate-image/vmlinux')],text=True);(out/'native-double-rq-lock.asm.gz').write_bytes(gzip.compress(text.encode()));write('native-instructions.csv',parse(text))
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
print('isolated changed bodies',[x['function'] for x in changes if x['form']=='ordered' and not x['same_normalized_code']])
for x in allrows:
 if x['function']=='double_rq_lock':print(x)

# Explain every non-call change in the cold driver separately from source bodies.
driver=[]
for form in ['ordered','composed']:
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
