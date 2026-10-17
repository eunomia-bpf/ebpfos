#!/usr/bin/env python3
"""Instruction accounting from ordinary KVM JIT dumps. No timings."""
from pathlib import Path
import argparse,csv,difflib,functools,gzip,io,json,re,struct,subprocess,hashlib
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
def z(p):return gzip.decompress(p.read_bytes())
def read(p):return list(csv.DictReader(io.StringIO(z(p).decode())))
def write(n,rows):
 assert rows,n
 keys=list(dict.fromkeys(k for x in rows for k in x))
 with (HERE/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=keys,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/n).stat().st_size<=1000000

def parse(text):
 rows=[]
 for line in text.splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)\s*(\S.*)$',line)
  if m and not re.fullmatch(r'(?:[0-9a-f]{2}\s*)+',m[3]):rows.append(dict(address=int(m[1],16),bytes=bytes.fromhex(m[2]).hex(),instruction=m[3]))
 return rows
code={};norm={};bodies=[];allrows=[];admissions=[]
for form in ['baseline','carry','inline','composed']:
 raw=out/form/'dump';functions=read(raw/'functions.csv.gz');data=z(raw/(form+'.jit.gz'));names={int(x['address']):x['function'] for x in functions};admissions+=read(raw/'admission.csv.gz')
 for line in z(raw/'kallsyms.gz').decode().splitlines():
  v=line.split()
  if len(v)>=3:names.setdefault(int(v[0],16),v[2])
 for f in functions:
  start=int(f['address']);body=data[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];binary=out/'work/decode.bin';binary.write_bytes(body)
  text=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(start),str(binary)],text=True);(out/'code').mkdir(exist_ok=True);(out/'code'/(form+'-'+f['function']+'.asm.gz')).write_bytes(gzip.compress(text.encode()));rows=parse(text);code[form,f['function']]=rows;normalized=[]
  for x in rows:
   b=bytes.fromhex(x['bytes']);target=''
   if b[:1]==b'\xe8' and len(b)==5:target=names.get(x['address']+5+struct.unpack('<i',b[1:])[0],'unknown');b=b'\xe8\0\0\0\0'
   normalized.append((b.hex(),target));x['callee']=target;x['offset']=x['address']-start
   if f['function']=='cputime_adjust':
    asm=x['instruction'];role='source integer arithmetic or full-product/divide lowering'
    if x['offset'] in [0,4,9,16]:role='JIT entry and patch slots'
    elif re.search(r'-0x[0-9a-f]+\(%rbp\)',asm):role='spill or reload'
    elif asm.startswith(('push','pop','leave','ret')) or asm=='mov    %rsp,%rbp':role='frame or callee-saved register'
    elif target:role='unchanged source native call'
    elif asm.startswith('div'):role='ordinary word divide'
    elif asm=='ud2':role='retained NULL failure'
    elif asm.startswith('j'):role='source, arithmetic or JIT branch'
    elif asm.startswith(('test','cmp')):role='source, NULL or arithmetic condition'
    allrows.append(dict(form=form,**x,origin=role))
  norm[form,f['function']]=normalized;stack=[x for x in rows if re.search(r'-0x[0-9a-f]+\(%rbp\)',x['instruction'])];slots={int(re.search(r'-0x([0-9a-f]+)\(%rbp\)',x['instruction'])[1],16) for x in stack}
  bodies.append(dict(form=form,function=f['function'],jit_bytes=len(body),instructions=len(rows),stack_operands=len(stack),stack_slots=len(slots),calls=sum(x['instruction'].startswith('call') for x in rows)))
# Preserve the prior instruction-by-instruction source/native correspondence.
prior=[x for x in csv.DictReader((HERE / '../sched-machine-path/scan-classified.csv').open()) if x['function']=='cputime_adjust']
base=[x for x in allrows if x['form']=='baseline'];assert len(base)==len(prior)
for x,y in zip(base,prior):
 assert x['offset']==int(y['offset'])
 if not x['callee']:assert x['bytes']==bytes.fromhex(y['bytes']).hex()
 x['origin']=y['role'];x['native_equivalent']=y['native_equivalent'];x['compiler_action']=y['action']
guarding=False;last_form=None
for x in allrows:
 if x['form']=='baseline':continue
 o=x['offset'];form=x['form'];role=x['origin'];asm=x['instruction']
 if form!=last_form:guarding=False;last_form=form
 if '$0xffffffffff600000,%r10' in asm:guarding=True
 if guarding and re.match(r'mov\s+(?:0x[0-9a-f]+)?\(%rbx\),',asm):guarding=False
 if guarding:
  x['origin']='protected read';x['native_equivalent']='one direct source field load';x['compiler_action']='retain until actual typed input/lifetime proof'
 elif 46<=o<53 or 69<=o<76:
  x['origin']='NULL check';x['native_equivalent']='native has no NULL guard';x['compiler_action']='requires real nonnull producer proof'
 elif (form=='carry' and o==0x14f) or (form=='composed' and o==0x149):
  x['origin']='unchanged source addition of accounting inputs';x['native_equivalent']='same source addition';x['compiler_action']='preserve source arithmetic'
 elif (form=='carry' and 0x10e<=o<0x172) or (form=='composed' and 0x10c<=o<0x170):
  x['origin']='full product carry arithmetic or operand copy';x['native_equivalent']='one native MUL for both product words';x['compiler_action']='new wrapping word formula; ordinary BPF arithmetic'
 elif role=='spill or reload':x['compiler_action']='register pressure remains; no spill-slot gain'
 elif role=='unchanged source native call':x['native_equivalent']='same native lock/unlock call';x['compiler_action']='preserve source context and effects'
write('bodies.csv',bodies);write('selected.csv',[x for x in bodies if x['function']=='cputime_adjust']);write('instructions.csv',allrows);write('admissions.csv',admissions)
origins=[]
for form in ['baseline','carry','inline','composed']:
 group=[x for x in allrows if x['form']==form]
 for origin in sorted({x['origin'] for x in group}):origins.append(dict(form=form,origin=origin,instructions=sum(x['origin']==origin for x in group)))
write('origins.csv',origins)
changes=[]
for before,after in [('baseline','carry'),('inline','composed')]:
 changed=set()
 for old in [x for x in bodies if x['form']==before]:
  new=next(x for x in bodies if x['form']==after and x['function']==old['function']);same=norm[before,old['function']]==norm[after,old['function']]
  if not same:changed.add(old['function'])
  changes.append(dict(before=before,after=after,function=old['function'],same_normalized_code=same,before_bytes=old['jit_bytes'],after_bytes=new['jit_bytes'],before_instructions=old['instructions'],after_instructions=new['instructions'],before_stack_slots=old['stack_slots'],after_stack_slots=new['stack_slots']))
 assert changed=={'cputime_adjust','__wk_load_component'},changed
 # Driver changes must be map-address relocations only.
 old=code[before,'__wk_load_component'];new=code[after,'__wk_load_component'];assert len(old)==len(new)
 for x,y in zip(old,new):
  if x['instruction']!=y['instruction']:assert (x['instruction'].startswith('call') and y['instruction'].startswith('call')) or (x['instruction'].startswith('movabs') and y['instruction'].startswith('movabs'))
write('changes.csv',changes)
# Every machine edit, in order, including same code whose allocated register changed.
edits=[]
for before,after in [('baseline','carry'),('inline','composed')]:
 old=code[before,'cputime_adjust'];new=code[after,'cputime_adjust'];key=lambda r:r['instruction'] if not r['callee'] else 'call '+r['callee']
 matcher=difflib.SequenceMatcher(a=[key(x) for x in old],b=[key(x) for x in new],autojunk=False)
 for tag,i,j,k,l in matcher.get_opcodes():
  for form,rows in [(before,old[i:j]),(after,new[k:l])]:
   for x in rows:edits.append(dict(before=before,after=after,edit=tag,form=form,offset=x['offset'],bytes=x['bytes'],instruction=x['instruction'],callee=x['callee']))
write('machine-edits.csv',edits)
# Native bodies and complete caller functions from the exact borrowed ELF.
for name in ['cputime_adjust','_raw_spin_lock_irqsave','_raw_spin_unlock_irqrestore','add_subprog']:
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(RT/'coherent-substrate-image/vmlinux')]);(out/('native-'+name+'.asm.gz')).write_bytes(gzip.compress(text))
write('native-callees.csv',[dict(function=name,**x) for name in ['_raw_spin_lock_irqsave','_raw_spin_unlock_irqrestore'] for x in parse(z(out/('native-'+name+'.asm.gz')).decode())])
native=parse(z(out/'native-cputime_adjust.asm.gz').decode());code['native','cputime_adjust']=native;write('native-instructions.csv',native)
callers=[x for x in csv.DictReader((HERE / '../sched-machine-path/native-callers.csv').open()) if x['target']=='cputime_adjust'];caller_rows=[]
for name in sorted({x['caller'] for x in callers}):
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(RT/'coherent-substrate-image/vmlinux')],text=True);(out/('caller-'+name+'.asm.gz')).write_bytes(gzip.compress(text.encode()));caller_rows += [dict(caller=name,**x) for x in parse(text)]
for x in callers:assert bytes.fromhex(next(y for y in caller_rows if y['address']==int(x['address']))['bytes'])==bytes.fromhex(x['bytes'])
write('caller-instructions.csv',caller_rows);write('native-callers.csv',callers)
# Longest syntactic returning division path; correlations deliberately ignored.
# Calls count as one; shared native lock/unlock bodies are excluded. The only
# backedge is the exact old 64-round fallback. No measured or time inference.
def bound(rows,old_loop):
 at={x['address']:i for i,x in enumerate(rows)};back=[]
 for i,x in enumerate(rows):
  m=re.match(r'j\w+\s+(?:0x)?([0-9a-f]+)',x['instruction'])
  if m and int(m[1],16) in at and at[int(m[1],16)]<i:back.append((i,at[int(m[1],16)]))
 assert len(back)==(0 if rows is native else 1);loop=back[0][1] if back else -1
 @functools.lru_cache(None)
 def visit(i,rounds,seen,divs):
  if i>=len(rows):return None
  x=rows[i];mn=x['instruction'].split()[0];seen=seen or i==loop;divs=min(2,divs+mn.startswith('div'))
  if mn in ['ud2','int3']:return None
  okay=seen if old_loop else divs>=(1 if rows is native else 2)
  if mn.startswith('ret'):return 1 if okay else None
  m=re.match(r'j\w+\s+(?:0x)?([0-9a-f]+)',x['instruction']);nexts=[i+1]
  if m:
   target=int(m[1],16)
   if target not in at:
    assert rows is native and mn=='jmp';return 1 if okay else None
   nexts=[at[target]] if mn=='jmp' else [i+1,at[target]]
  values=[]
  for nxt in nexts:
   if not old_loop and nxt==loop:continue
   extra=int(nxt==loop and nxt<i)
   if rounds+extra>63:continue
   v=visit(nxt,rounds+extra,seen,divs)
   if v is not None:values.append(v+1)
  return max(values) if values else None
 return visit(0,0,False,0)
import sys
sys.setrecursionlimit(20000)
paths=[dict(form=f,machine_cfg_instruction_upper_bound=bound(code[f,'cputime_adjust'],f in ['baseline','carry']),native_calls_in_body=2,scope='returning division-path syntactic bound; not timing; native callee bodies excluded') for f in ['native','baseline','carry','inline','composed']];assert all(x['machine_cfg_instruction_upper_bound'] for x in paths);write('paths.csv',paths)
write('source-effects.csv',read(out/'product-ir-counts.csv.gz'))
assert z(out/'product-math-native/math/results.csv.gz')==z(out/'product-math-compiled/math/results.csv.gz');write('arithmetic.csv',read(out/'product-math-native/math/summary.csv.gz')+read(out/'product-math-compiled/math/summary.csv.gz'));write('arithmetic-admission.csv',read(out/'product-math-compiled/math/admission.csv.gz'))
if (out/'product-math-transformed/math/results.csv.gz').exists():
 assert z(out/'product-math-native/math/results.csv.gz')==z(out/'product-math-transformed/math/results.csv.gz');write('transformed-arithmetic.csv',read(out/'product-math-transformed/math/summary.csv.gz'));write('transformed-arithmetic-admission.csv',read(out/'product-math-transformed/math/admission.csv.gz'))
control=z(out/'product-controls.log.gz').decode();write('controls.csv',list(csv.DictReader(io.StringIO(control[control.index('case,expected'):]))))
rows=[]
for path in [RT/'closed-component/component-final.bc',RT/'closed-component/fields.tsv',RT/'closed-component/entry-sites.json',RT/'coherent-substrate-image/vmlinux',RT/'coherent-substrate-image/arch/x86/boot/bzImage',*[out/'work'/(f+'.o') for f in ['baseline','carry','inline','composed','product-math','transformed-math']]]:rows.append(dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
write('identities.csv',rows)
limit=next(x for x in parse(z(out/'native-add_subprog.asm.gz').decode()) if re.search(r'cmp\s+\$0x800,%rax',x['instruction']));write('verifier-limit.csv',[dict(subprogram_cap=2048,upstream_parent_cap=256,new_limit_changes=0,upstream_limit_replay=False,**limit)])
print(json.dumps(dict(bodies=[x for x in bodies if x['function']=='cputime_adjust'],paths=paths,admissions=admissions),indent=2))
host=z(out/'product-host.log.gz').decode();write('host-arithmetic.csv',list(csv.DictReader(io.StringIO(host[host.index('cases,mismatches'):]))))
if (out/'final-replay.json.gz').exists():
 replay=json.loads(z(out/'final-replay.json.gz'))
 for x in replay:x['different_sections']=';'.join(x['different_sections'])
 write('final-replay.csv',replay)
# RT's existing controller publishes and rolls back the entire same group.
raw=out/'switch/compiled/compiled'
if (raw/'summary.json.gz').exists():
 switch=json.loads(z(raw/'summary.json.gz'));assert switch['cells']==135 and switch['observers']==0 and switch['errors']==0;write('switch.csv',[switch]);write('journal.csv',read(raw/'journal.csv.gz'))
 exports=read(raw/'exports.csv.gz');entries=read(raw/'entry-code.csv.gz');prefix={};targets={};switch_admit=[]
 for version in ['1','2']:
  data=z(raw/(version+'.jited.gz'));cursor=0
  for f in exports:
   if f['version']!=version:continue
   prefix[version,f['function']]=data[cursor:cursor+16];targets[version,f['function']]=int(f['address']);cursor+=int(f['jit_bytes'])
  assert cursor==len(data)
 checks=[]
 for x in entries:
  b=struct.pack('<QQ',int(x['first']),int(x['second']));want=targets[x['version'],x['function']];actual=int(x['address'])+5+struct.unpack('<i',b[1:5])[0] if x['kind']=='native' and b[0]==0xe9 else int(x['address']);match=actual==want if x['kind']=='native' else b==prefix[x['version'],x['function']];assert x['rc']=='0' and match;checks.append(dict(version=x['version'],function=x['function'],kind=x['kind'],address=x['address'],bytes=b.hex(),target=want,matched=match))
 assert len(checks)==540;write('entry-code.csv',checks)
 path=[]
 for caller in callers:
  b=bytes.fromhex(caller['bytes']);assert int(caller['address'])+5+struct.unpack('<i',b[1:])[0]==native[0]['address']
  for x in checks:
   if x['function']=='cputime_adjust' and x['kind']=='native':
    assert int(x['address'])==native[0]['address']+4
    path.append(dict(caller=caller['caller'],source_instruction=caller['assembly'],version=x['version'],patch_slot=x['address'],jit_target=x['target'],extra_native_entry_instructions=2,per_call_lookup_or_lock=0,argument_adapter=0))
 write('call-path.csv',path)
 counts=[int(x) for x in re.findall(r'field-authority rc=0 functions=143 records=(\d+)',z(raw/'controller.log.gz').decode())];assert len(counts)==2 and sum(counts)==len(z(raw/'field-authority.csv.gz').splitlines())
 for version,label in [('1','first'),('2','second')]:
  result=json.loads(z(raw/(label+'.json.gz')));proof=z(raw/(label+'.verifier.gz')).decode();switch_admit.append(dict(form='switch-'+label,result=result['rc'],writer_rows=counts[int(version)-1],functions=sum(x['version']==version for x in exports),slots=len(z(raw/(version+'.xlated.gz')))//8,verified=int(re.search(r'processed (\d+) insns',proof)[1]),jit_bytes=len(z(raw/(version+'.jited.gz')))))
 write('switch-admissions.csv',switch_admit)
 write('whole-path-bounds.csv',[dict(form=x['form'],source_CALL_or_tail_JMP=1,native_entry_prefix=0 if x['form']=='native' else 2,body_bound=x['machine_cfg_instruction_upper_bound'],from_source_call_bound=x['machine_cfg_instruction_upper_bound']+1+(0 if x['form']=='native' else 2),scope=x['scope']) for x in paths])
