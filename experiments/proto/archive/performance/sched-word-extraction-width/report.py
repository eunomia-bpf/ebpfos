#!/usr/bin/env python3
"""Instruction census and full scalar comparisons; no timing inference."""
from pathlib import Path
import argparse,csv,io,gzip,json,re,struct,subprocess,hashlib,difflib,bisect
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-whole-scheduler-20261016-01/ondemand'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();inputs=json.loads(gzip.decompress((out/'selected-inputs.json.gz').read_bytes()));names=[x['function'] for x in inputs]
def z(p):return gzip.decompress(p.read_bytes())
def read(p):return list(csv.DictReader(io.StringIO(z(p).decode())))
def write(name,rows):
 s=io.StringIO();w=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1000000,name;(HERE/name).write_bytes(data)
def parse(text):
 rows=[]
 for line in text.splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)\s*(\S.*)$',line)
  if m and not re.fullmatch(r'(?:[0-9a-f]{2}\s*)+',m[3]):rows.append(dict(address=int(m[1],16),bytes=bytes.fromhex(m[2]).hex(),instruction=m[3]))
 return rows
def decode(blob,start,label):
 path=out/'work/decode.bin';path.write_bytes(blob);text=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(start),str(path)],text=True);(out/(label+'.asm.gz')).write_bytes(gzip.compress(text.encode()));return parse(text)
def executable(path):
 d=path.read_bytes();off=struct.unpack_from('<Q',d,40)[0];size,n,si=struct.unpack_from('<HHH',d,58);h=[struct.unpack_from('<IIQQQQIIQQ',d,off+i*size) for i in range(n)];s=h[si];s=d[s[4]:s[4]+s[5]];return {s[x[0]:].split(b'\0',1)[0].decode():d[x[4]:x[4]+x[5]] for x in h if x[2]&4}
code={};normalized={};bodies=[];instructions=[];admissions=[];calls=[];native=[];controls=[];machine=[];effects=[];boundary_names=set();identities=[]
for entry in inputs:
 name=entry['function'];native_rows=parse(z(out/('native-'+name+'.asm.gz')).decode());assert native_rows;native += [dict(function=name,**x) for x in native_rows]
 for form in ['base','move']:
  label=name+'-'+form;raw=out/'dump/dump'/label;admissions += [dict(function=name,arm=form,**x) for x in read(raw/'admission.csv.gz')];functions=read(raw/'functions.csv.gz');jit=z(raw/(label+'.jit.gz'));symbols={int(f['address']):f['function'] for f in functions};lines=read(raw/'lines.csv.gz');line_at={int(x['address']):x for x in lines};addresses=sorted(line_at)
  for line in z(raw/'kallsyms.gz').decode().splitlines():
   v=line.split()
   if len(v)>=3:symbols.setdefault(int(v[0],16),v[2])
  for f in functions:
   start=int(f['address']);blob=jit[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];rows=decode(blob,start,label+'-'+f['function']);norm=[]
   for x in rows:
    b=bytes.fromhex(x['bytes']);callee=''
    if b[:1]==b'\xe8' and len(b)==5:callee=symbols.get(x['address']+5+struct.unpack('<i',b[1:])[0],'unknown');b=b'\xe8\0\0\0\0'
    # Only load-only driver map addresses are masked. Real source globals stay visible.
    if f['function']=='__wk_load_component' and len(b)==10 and b[0] in [0x48,0x49] and 0xb8<=b[1]<=0xbf:b=b[:2]+bytes(8)
    x['callee']=callee;x['offset']=x['address']-start;norm.append((b.hex(),callee));asm=x['instruction'];role='source integer work or register copies'
    if re.search(r'-0x[0-9a-f]+\(%rbp\)',asm):role='spill or reload'
    elif x['offset'] in [0,4,9,16] and asm.startswith(('endbr','nop')):role='ordinary JIT entry/patch slots'
    elif asm.startswith(('push','pop','leave','ret')) or asm=='mov    %rsp,%rbp' or (asm.startswith('sub') and '%rsp' in asm):role='frame/register save/return'
    elif callee:role='call boundary'
    elif re.match(r'(?:shl|shr)\s+\$0x20,',asm):role='word extraction or source shift'
    elif re.match(r'mov\s+%(?:e\w+|r\d+d),%(?:e\w+|r\d+d)$',asm):role='32-bit register move with zero extension'
    elif asm.startswith(('cmp','test')):role='source or safety condition'
    elif asm.startswith('j'):role='source or safety branch'
    elif asm=='ud2':role='source trap or retained NULL failure; not automatically removable'
    idx=bisect.bisect_right(addresses,x['address'])-1;line=line_at[addresses[idx]] if idx>=0 and addresses[idx]>=start else {}
    instructions.append(dict(function=name,form=form,jit_function=f['function'],**x,origin=role,debug_file=line.get('file',''),debug_line=line.get('line','')))
    if callee and f['function']==name:calls.append(dict(function=name,form=form,offset=x['offset'],callee=callee,instruction=asm));boundary_names.add(callee)
   code[name,form,f['function']]=rows;normalized[name,form,f['function']]=norm;stack=[x for x in rows if re.search(r'-0x[0-9a-f]+\(%rbp\)',x['instruction'])];slots={int(re.search(r'-0x([0-9a-f]+)\(%rbp\)',x['instruction'])[1],16) for x in stack}
   bodies.append(dict(function=name,form=form,jit_function=f['function'],instructions=len(rows),jit_bytes=len(blob),stack_operands=len(stack),spill_slots=len(slots),frame_extent=max(slots,default=0),calls=sum(x['instruction'].startswith('call') for x in rows),native_instructions=len(native_rows),native_bytes=sum(len(bytes.fromhex(x['bytes'])) for x in native_rows)))
 direct=executable(out/'work'/(name+'-direct.o'));base=executable(out/'work'/(name+'-base.o'));provided=executable(Path(entry['object']));assert direct==base
 controls.append(dict(function=name,direct_equals_unmodified_mir_executable=True,retained_rt_equals_direct_executable=provided==direct))
 # The pass changes no LLVM IR or branch/call/memory opcode at its insertion point.
 before=(out/'work'/(name+'-base.mir')).read_text();after=(out/'work'/(name+'-move.mir')).read_text();selection=z(out/(name+'-select.log.gz')).decode();rewrites=sum(int(m[1]) for m in re.finditer(r'^'+re.escape(name)+r',(\d+)$',selection,re.M))
 def ir(text):return '\n'.join(x for x in text.split('\n...\n',1)[0].splitlines() if 'ModuleID =' not in x)
 def opcodes(text):
  counts={}
  for line in text.splitlines():
   if not line.startswith('    '):continue
   m=re.match(r'    (?:[^=]+ = )?([A-Z][A-Za-z0-9_]*)\b',line)
   if m:counts[m[1]]=counts.get(m[1],0)+1
  return counts
 same_ir=ir(before)==ir(after);old,new=opcodes(before),opcodes(after);allowed={'COPY','SLL_ri','SRL_ri','MOV_rr_32','MOV_32_64'};same_other=all(old.get(k,0)==new.get(k,0) for k in old.keys()|new.keys() if k not in allowed);assert same_ir and same_other,name
 assert old.get('SLL_ri',0)-new.get('SLL_ri',0)==rewrites and old.get('SRL_ri',0)-new.get('SRL_ri',0)==rewrites
 effects.append(dict(function=name,rewrites=rewrites,same_embedded_source_ir=same_ir,same_other_machine_opcodes=same_other,before_left_shifts=old.get('SLL_ri',0),after_left_shifts=new.get('SLL_ri',0),before_right_shifts=old.get('SRL_ri',0),after_right_shifts=new.get('SRL_ri',0)))
 oldrows=code[name,'base',name];newrows=code[name,'move',name];key=lambda x:'call '+x['callee'] if x['callee'] else re.sub(r'(j\w+\s+)0x[0-9a-f]+',r'\1target',x['instruction']);matcher=difflib.SequenceMatcher(a=[key(x) for x in oldrows],b=[key(x) for x in newrows],autojunk=False)
 for tag,i,j,k,l in matcher.get_opcodes():
  for form,group in [('base',oldrows[i:j]),('move',newrows[k:l])]:
   for x in group:machine.append(dict(function=name,form=form,edit=tag,**x))
write('bodies.csv',bodies);write('selected.csv',[x for x in bodies if x['jit_function']==x['function']]);write('instructions.csv',instructions);write('admissions.csv',admissions);write('calls.csv',calls);write('native-instructions.csv',native);write('roundtrip.csv',controls);write('source-effects.csv',effects);write('machine-edits.csv',machine)
origins=[]
for name in names:
 for form in ['base','move']:
  group=[x for x in instructions if x['function']==name and x['form']==form and x['jit_function']==name]
  for role in sorted({x['origin'] for x in group}):origins.append(dict(function=name,form=form,origin=role,instructions=sum(x['origin']==role for x in group)))
write('origins.csv',origins);write('controls.csv',read(out/'controls.csv.gz'));write('btf-repair.csv',json.loads(z(out/'btf-repair-code.json.gz')))
boundaries=[]
for name in sorted(boundary_names):
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(RT/'image/vmlinux')]);(out/('boundary-'+name+'.asm.gz')).write_bytes(gzip.compress(text));boundaries += [dict(function=name,**x) for x in parse(text.decode())]
write('native-boundaries.csv',boundaries)
edges=read(out/'native-callers.csv.gz');write('native-callers.csv',edges);caller_rows=[]
for name in sorted({x['caller'] for x in edges}):caller_rows += [dict(caller=name,**x) for x in parse(z(out/('caller-'+name+'.asm.gz')).decode())]
for x in edges:assert next(y['bytes'] for y in caller_rows if y['address']==int(x['address']))==x['bytes']
for i in range(0,len(caller_rows),2500):write('caller-instructions-'+str(i//2500+1).zfill(2)+'.csv',caller_rows[i:i+2500])
math=[];math_admit=[];expected=z(out/'math-native/math/results.csv.gz')
for arm in ['native','base','move']:
 path=out/('math-'+arm)/'math';assert z(path/'results.csv.gz')==expected;math += read(path/'summary.csv.gz')
 if arm!='native':
  rows=read(path/'admission.csv.gz');assert int(rows[0]['btf_id'])>0;math_admit += [dict(form=arm,**x) for x in rows];rows=decode(z(path/'values.jit.gz'),0,'values-'+arm);write('values-'+arm+'-instructions.csv',rows)
write('values.csv',math);write('values-admissions.csv',math_admit)
switch=out/'readback/readback';summary=json.loads(z(switch/'summary.json.gz'));assert summary['linked_in_place']==4 and summary['errors']==0 and summary['workload_ok'];write('switch.csv',[summary]);write('journal.csv',read(switch/'journal.csv.gz'));linked=read(switch/'linked.csv.gz');write('linked.csv',linked);entries=read(switch/'entry-bytes.csv.gz');assert len(entries)==12
for x in entries:
 b=struct.pack('<QQ',int(x['word0']),int(x['word1']));assert x['matched']=='1'
 if x['version']!='0':assert b[0]==0xe9 and int(x['trace_address'])+5+struct.unpack('<i',b[1:5])[0]==int(x['target'])
write('entry-bytes.csv',entries);paths=[]
for edge in edges:
 for link in linked:
  if edge['function']!=link['function']:continue
  for version in [1,2]:paths.append(dict(function=edge['function'],caller=edge['caller'],caller_address=edge['address'],caller_bytes=edge['bytes'],native_entry=edge['target'],patch_address=link['trace_address'],compiled_target=link['first_target' if version==1 else 'second_target'],version=version,binding_jump_instructions=1,per_call_framework_lookup_or_lock=0,scope='unchanged native call/tail-jump then one bound entry JMP; not a timing'))
write('call-path.csv',paths)
for entry in inputs:
 for path in [Path(entry['object']),Path(entry['fields']),Path(entry['object']).parent/'component-final.bc']:
  identities.append(dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
for path in [RT/'image/vmlinux',RT/'image/arch/x86/boot/bzImage',RT/'controller',RT/'manager.o',*[out/'work'/(name+'-'+form+'.o') for name in names+['values'] for form in ['base','move']],out/'work/move.so',out/'work/entry-readback']:
 identities.append(dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
write('identities.csv',identities)
text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble=add_subprog',str(RT/'image/vmlinux')],text=True);(out/'native-add_subprog.asm.gz').write_bytes(gzip.compress(text.encode()));limit=next(x for x in parse(text) if re.search(r'cmp\s+\$0x800,%rax',x['instruction']));write('verifier-limit.csv',[dict(subprogram_cap=2048,upstream_parent_cap=256,new_limit_changes=0,upstream_cap_replay=False,**limit)])
excluded=json.loads(z(out/'excluded-input.json.gz'));write('excluded.csv',[excluded]);print(json.dumps(dict(selected=[x for x in bodies if x['jit_function']==x['function']],values=math,switch=summary),indent=2))

latest=list(csv.DictReader((ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/functions-01.csv').open()));cohort=[]
for name in names:
 x=next(x for x in latest if x['function']==name);assert x['own_body_admitted']=='True';cohort.append(dict(function=name,latest_compiled=x['compiled'],latest_own_admitted=x['own_body_admitted'],latest_closure_complete=x['closure_complete'],latest_table='wk-sched-compiler-refresh-20261016T032528Z',rt_source_cohort='retained205136Z independently prepared by RT'))
write('cohort.csv',cohort)
