#!/usr/bin/env python3
"""Separated word projections: actual code, fixed allocation and KVM scalar equality."""
from pathlib import Path
import argparse,bisect,csv,difflib,functools,gzip,hashlib,io,json,re,struct,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-whole-scheduler-20261016-01/ondemand';PRIOR=HERE / '../sched-word-extraction-width'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--code-only',action='store_true');parsed=p.parse_args();out=parsed.out.resolve();sys.setrecursionlimit(20000)
def z(p):return gzip.decompress(p.read_bytes())
def read(p):return list(csv.DictReader(io.StringIO(z(p).decode())))
def write(name,rows):
 assert rows,name;s=io.StringIO();w=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1000000,name;(HERE/name).write_bytes(data)
def parse(text):
 rows=[]
 for line in text.splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)\s*(\S.*)$',line)
  if m and not re.fullmatch(r'(?:[0-9a-f]{2}\s*)+',m[3]):rows.append(dict(address=int(m[1],16),bytes=bytes.fromhex(m[2]).hex(),instruction=m[3]))
 return rows
def disassemble(data,start,label):
 binary=out/'work/decode.bin';binary.write_bytes(data);text=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(start),str(binary)],text=True);(out/(label+'.asm.gz')).write_bytes(gzip.compress(text.encode()));return parse(text)
def native(name):
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(RT/'image/vmlinux')],text=True);(out/('native-'+name+'.asm.gz')).write_bytes(gzip.compress(text.encode()));return parse(text)
def executable(path):
 d=path.read_bytes();off=struct.unpack_from('<Q',d,40)[0];size,n,si=struct.unpack_from('<HHH',d,58);h=[struct.unpack_from('<IIQQQQIIQQ',d,off+i*size) for i in range(n)];s=h[si];s=d[s[4]:s[4]+s[5]];return {s[x[0]:].split(b'\0',1)[0].decode():d[x[4]:x[4]+x[5]] for x in h if x[2]&4}
inputs=json.loads(z(out/'selected-inputs.json.gz'));names=[x['function'] for x in inputs];bodies=[];instructions=[];admissions=[];calls=[];code={};normalized={};native_rows=[];restarts=[];effects=[];shapes=[];identities=[]
for entry in inputs:
 name=entry['function'];n=native(name);native_rows += [dict(function=name,**x) for x in n]
 for form in ['allocated','adjacent','scan']:
  label=name+'-'+form;raw=out/'dump/dump'/label;assert z(raw/'control.rc.gz').strip()==b'0',label;admissions += [dict(x,function=name,arm=form) for x in read(raw/'admission.csv.gz')];functions=read(raw/'functions.csv.gz');blob=z(raw/(label+'.jit.gz'));symbols={int(x['address']):x['function'] for x in functions};lines=read(raw/'lines.csv.gz');line_at={int(x['address']):x for x in lines};addresses=sorted(line_at)
  for line in z(raw/'kallsyms.gz').decode().splitlines():
   v=line.split()
   if len(v)>=3:symbols.setdefault(int(v[0],16),v[2])
  for f in functions:
   start=int(f['address']);data=blob[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];rows=disassemble(data,start,label+'-'+f['function']);norm=[]
   for x in rows:
    b=bytes.fromhex(x['bytes']);callee=''
    if b[:1]==b'\xe8' and len(b)==5:callee=symbols.get(x['address']+5+struct.unpack('<i',b[1:])[0],'unknown');b=b'\xe8\0\0\0\0'
    if f['function']=='__wk_load_component' and len(b)==10 and b[0] in [0x48,0x49] and 0xb8<=b[1]<=0xbf:b=b[:2]+bytes(8)
    asm=x['instruction'];role='integer arithmetic or register copy'
    if re.search(r'-0x[0-9a-f]+\(%rbp\)',asm):role='spill or reload'
    elif x['address']-start in [0,4,9,16] and asm.startswith(('endbr','nop')):role='ordinary JIT entry/patch slots'
    elif asm.startswith(('push','pop','leave','ret')) or asm=='mov    %rsp,%rbp' or (asm.startswith('sub') and '%rsp' in asm):role='frame/register save/return'
    elif callee:role='call boundary'
    elif asm.startswith('div'):role='ordinary word divide'
    elif asm.startswith(('cmp','test')):role='source or arithmetic or safety condition'
    elif asm.startswith('j'):role='source or arithmetic or safety branch'
    elif asm=='ud2':role='retained failure'
    elif re.match(r'(?:shl|shr)\s+\$0x20,',asm):role='word extraction or source shift'
    elif re.match(r'mov\s+%(?:e\w+|r\d+d),%(?:e\w+|r\d+d)$',asm):role='32-bit move with zero extension'
    norm.append((b.hex(),callee));x['callee']=callee;x['offset']=x['address']-start;idx=bisect.bisect_right(addresses,x['address'])-1;line=line_at[addresses[idx]] if idx>=0 and addresses[idx]>=start else {}
    instructions.append(dict(function=name,form=form,jit_function=f['function'],**x,origin=role,debug_file=line.get('file',''),debug_line=line.get('line','')))
    if callee and f['function']==name:calls.append(dict(function=name,form=form,callee=callee,offset=x['offset'],instruction=asm))
   code[name,form,f['function']]=rows;normalized[name,form,f['function']]=norm;stack=[x for x in rows if re.search(r'-0x[0-9a-f]+\(%rbp\)',x['instruction'])];slots={int(re.search(r'-0x([0-9a-f]+)\(%rbp\)',x['instruction'])[1],16) for x in stack}
   bodies.append(dict(function=name,form=form,jit_function=f['function'],instructions=len(rows),jit_bytes=len(data),stack_accesses=len(stack),spill_slots=len(slots),frame_extent=max(slots,default=0),calls=sum(x['instruction'].startswith('call') for x in rows),word_divides=sum(x['instruction'].startswith('div') for x in rows),native_instructions=len(n),native_bytes=sum(len(bytes.fromhex(x['bytes'])) for x in n)))
 for stem in [name+'-composed']:
  same=executable(out/'work'/(stem+'.o'))==executable(out/'work'/(stem+'-restart.o'));assert same;restarts.append(dict(function=name,normal_equals_unmodified_restart=same,rt_object_equals_base=executable(Path(entry['object']))==executable(out/'work'/(name+'-base.o'))))
for name in names+['math']:
 stem=name+'-composed';left=executable(out/'work'/(stem+'.o'));right=executable(out/'work'/(stem+'-allocated.o'));same=left==right;assert left.keys()==right.keys();mapping=[]
 for section,data in left.items():
  other=right[section];assert len(data)==len(other);forward={};reverse={}
  for i in range(0,len(data),8):
   a,b=bytearray(data[i:i+8]),bytearray(other[i:i+8])
   if a==b:continue
   assert a[:2]==b[:2] and a[4:]==b[4:],(name,section,i)
   op,regs=a[:2];assert ((op&7)==1 and regs>>4==10) or ((op&7) in [2,3] and regs&15==10),(name,section,i)
   assert op&0x18==0x18,(name,section,i)
   x,y=struct.unpack_from('<h',a,2)[0],struct.unpack_from('<h',b,2)[0];assert x<0 and y<0 and x%8==y%8==0
   assert forward.setdefault(x,y)==y and reverse.setdefault(y,x)==x,(name,section,i)
  mapping += [dict(section=section,before=x,after=y) for x,y in forward.items()]
 restarts.append(dict(function=name,normal_equals_unmodified_allocated_restart=same,only_bijective_8byte_spill_offset_permutation=True,permuted_slots=len(mapping)))
 (out/(name+'-stack-permutation.json.gz')).write_bytes(gzip.compress(json.dumps(mapping).encode()))
separations=[];barriers=[]
for name in names+['math']:
 old=(out/'work'/(name+'-composed-allocated.mir')).read_text()
 def source_ir(s):return '\n'.join(re.sub(r'; preds =.*','',x).rstrip() for x in s.split('\n...\n',1)[0].splitlines() if 'ModuleID =' not in x)
 def opcodes(text):
  counts={}
  for line in text.splitlines():
   if not line.startswith('    '):continue
   m=re.match(r'    (?:[^=]+ = )?([A-Z][A-Za-z0-9_]*)\b',line)
   if m:counts[m[1]]=counts.get(m[1],0)+1
  return counts
 for form in ['adjacent','scan']:
  new=(out/'work'/(name+'-composed-'+form+'.mir')).read_text();assert source_ir(old)==source_ir(new)
  before,after=opcodes(old),opcodes(new);log=z(out/(name+'-composed-'+form+'-select.log.gz')).decode();target='arithmetic' if name=='math' else name;n=sum(int(x[1]) for x in re.finditer(r'^'+re.escape(target)+r',(\d+)$',log,re.M));assert before.get('SLL_ri',0)-after.get('SLL_ri',0)==before.get('SRL_ri',0)-after.get('SRL_ri',0)==n
  assert all(before.get(k,0)==after.get(k,0) for k in before.keys()|after.keys() if k not in {'SLL_ri','SRL_ri','MOV_rr_32'})
  def other_instructions(text):
   result=[]
   for line in text.split('body:             |',1)[1].splitlines():
    if not line.startswith('    '):continue
    m=re.match(r'    (?:[^=]+ = )?([A-Z][A-Za-z0-9_]*)\b',line)
    if m and m[1] not in {'SLL_ri','SRL_ri','MOV_rr_32'}:result.append(line)
   return result
  assert other_instructions(old)==other_instructions(new),(name,form)
  effects.append(dict(function=name,form=form,mov32_selections=n,same_embedded_ir_ignoring_predecessor_comments=True,same_other_machine_opcodes=True,same_other_machine_instructions_in_order=True))
  for m in re.finditer(r'^separation,([^,]+),(\d+),(\d+)$',log,re.M):separations.append(dict(function=name,llvm_physical_register_id=m[2],crossed_instructions=m[3]))
  for m in re.finditer(r'^barrier,([^,]+),([^,]+),(\d+),(\d+)$',log,re.M):barriers.append(dict(function=name,opcode=m[2],reads_projected_alias=m[3],unmodeled_side_effects=m[4]))
write('separations.csv',separations);write('barriers.csv',barriers)
windows=[]
for name,reg in [('cputime_adjust','r7'),('math','r2')]:
 before=(out/'work'/(name+'-composed-allocated.mir')).read_text().split('body:             |',1)[1].split('---',1)[0].splitlines()
 for i,line in enumerate(before):
  if re.match(r'    \$'+reg+r' = SRL_ri.*\$'+reg+r', 32(?:,|$)',line) and i>=2 and re.match(r'    \$'+reg+r' = SLL_ri.*\$'+reg+r', 32(?:,|$)',before[i-2]):
   for role,row in zip(['left','independent','right'],before[i-2:i+1]):windows.append(dict(function=name,role=role,instruction=row.strip()))
write('crossed-window.csv',windows)
# The remaining low-word pair spans machine blocks; no cross-CFG rule is tried.
text=(out/'work/cputime_adjust-composed-scan.mir').read_text().split('body:             |',1)[1].split('---',1)[0].splitlines();start=next(i for i,x in enumerate(text) if '$r7 = SLL_ri' in x and ', 32' in x);end=next(i for i in range(start+1,len(text)) if '$r7 = SRL_ri' in text[i] and ', 32' in text[i]);write('remaining-window.csv',[dict(function='cputime_adjust',machine_line=i,instruction=text[i].strip()) for i in range(start,end+1) if text[i].strip()])
block=None;at={};successors={}
for i,line in enumerate(text):
 m=re.match(r'\s*(bb\.\d+)(?:\s|:)',line)
 if m:block=m[1]
 at[i]=block
 if 'successors:' in line:successors[block]=set(re.findall(r'%(bb\.\d+)',line))
join=at[end];write('remaining-shape.csv',[dict(function='cputime_adjust',register='r7',left_block=at[start],right_block=join,join_predecessors=sum(join in dest for dest in successors.values()),rule_scope='one machine block only; cross-CFG reaching definition and non-interference not proved here')])


write('bodies.csv',bodies);selected=[x for x in bodies if x['jit_function']==x['function']];write('selected.csv',selected);write('instructions.csv',instructions);write('admissions.csv',admissions);write('calls.csv',calls);write('native-instructions.csv',native_rows);write('roundtrip.csv',restarts);write('machine-effects.csv',effects)
origins=[]
for name in names:
 for form in ['allocated','adjacent','scan']:
  rows=[x for x in instructions if x['function']==name and x['form']==form and x['jit_function']==name]
  for role in sorted({x['origin'] for x in rows}):origins.append(dict(function=name,form=form,origin=role,instructions=sum(x['origin']==role for x in rows)))
assert normalized['vruntime_eligible','adjacent','vruntime_eligible']==normalized['vruntime_eligible','scan','vruntime_eligible']
write('origins.csv',origins);write('controls.csv',read(out/'controls.csv.gz'));edits=[]
for name in names:
 for old,new in [('allocated','adjacent'),('adjacent','scan')]:
  left=code[name,old,name];right=code[name,new,name];key=lambda x:'call '+x['callee'] if x['callee'] else re.sub(r'(j\w+\s+)0x[0-9a-f]+',r'\1target',x['instruction']);m=difflib.SequenceMatcher(a=[key(x) for x in left],b=[key(x) for x in right],autojunk=False)
  for tag,i,j,k,l in m.get_opcodes():
   for form,group in [(old,left[i:j]),(new,right[k:l])]:
    for x in group:edits.append(dict(function=name,pair=old+'->'+new,form=form,edit=tag,**x))
write('machine-edits.csv',edits)
source=read(out/'source-effects.csv.gz')
for name in names:
 rows=[x for x in source if x['function']==name];assert len(rows)==2
 for field in ['loads','stores','volatile_loads','atomics','inline_assembly','native_calls','helper_calls','loops']:assert rows[0][field]==rows[1][field],(name,field,rows)
write('source-effects.csv',source)
# Remove actual machine cycles (the retained old fallback), not all backwards
# address edges: code layout can put ordinary joins before their predecessors.
def routes(rows):
 at={x['address']:i for i,x in enumerate(rows)};edges=[]
 for i,x in enumerate(rows):
  op=x['instruction'].split()[0];m=re.match(r'j\w+\s+(?:0x)?([0-9a-f]+)',x['instruction'])
  if op.startswith('ret') or op in ['ud2','int3']:nexts=[]
  elif m:
   target=int(m[1],16);assert target in at,(op,target);nexts=[at[target]] if op=='jmp' else [i+1,at[target]]
  else:nexts=[i+1] if i+1<len(rows) else []
  edges.append(nexts)
 index={};low={};stack=[];active=set();cyclic=set();groups=[]
 def strong(v):
  index[v]=low[v]=len(index);stack.append(v);active.add(v)
  for nxt in edges[v]:
   if nxt not in index:strong(nxt);low[v]=min(low[v],low[nxt])
   elif nxt in active:low[v]=min(low[v],index[nxt])
  if low[v]==index[v]:
   group=[]
   while True:
    nxt=stack.pop();active.remove(nxt);group.append(nxt)
    if nxt==v:break
   if len(group)>1 or v in edges[v]:cyclic.update(group);groups.append(group)
 for i in range(len(rows)):
  if i not in index:strong(i)
 @functools.lru_cache(None)
 def visit(i,divides):
  if i in cyclic:return None
  op=rows[i]['instruction'].split()[0];divides=min(2,divides+op.startswith('div'))
  if op.startswith('ret'):return (1,1) if divides==2 else None
  values=[x for nxt in edges[i] if (x:=visit(nxt,divides)) is not None]
  return (1+min(x[0] for x in values),1+max(x[1] for x in values)) if values else None
 result=visit(0,0);return dict(machine_cycle_count=len(groups),cyclic_instructions=len(cyclic),two_divide_return_min=result[0] if result else '',two_divide_return_max=result[1] if result else '',scope='syntactic path counts excluding retained fallback cycles, includes both sides of uncorrelated conditions; native callee bodies excluded; not timing')
write('paths.csv',[dict(function='cputime_adjust',form=f,**routes(code['cputime_adjust',f,'cputime_adjust'])) for f in ['allocated','adjacent','scan']])
if parsed.code_only:
 print(json.dumps(dict(selected=selected),indent=2));raise SystemExit
math=[];math_admissions=[];expected=z(out/'math-native/math/results.csv.gz')
for form in ['native','allocated','adjacent','scan']:
 raw=out/('math-'+form)/'math';assert z(raw/'control.rc.gz').strip()==b'0' and z(raw/'results.csv.gz')==expected;math += [dict(arm=form,**x) for x in read(raw/'summary.csv.gz')]
 if form!='native':
  rows=read(raw/'admission.csv.gz');assert int(rows[0]['btf_id'])>0;math_admissions += [dict(arm=form,**x) for x in rows];write('math-'+form+'-instructions.csv',disassemble(z(raw/'math.jit.gz'),0,'math-'+form));hist=read(raw/'normalization.csv.gz');assert all(int(x['cases'])>0 for x in hist);write('normalization.csv',hist)
write('arithmetic.csv',math);write('arithmetic-admissions.csv',math_admissions)
# Matching native caller bytes are the same RT image as the previous audit.
callers=[x for x in csv.DictReader((PRIOR/'native-callers.csv').open()) if x['function'] in names];caller_rows=[]
for name in sorted({x['caller'] for x in callers}):caller_rows += [dict(caller=name,**x) for x in native(name)]
for x in callers:assert next(r['bytes'] for r in caller_rows if r['address']==int(x['address']))==x['bytes']
write('native-callers.csv',callers)
for i in range(0,len(caller_rows),2500):write('caller-instructions-'+str(i//2500+1).zfill(2)+'.csv',caller_rows[i:i+2500])
write('native-callees.csv',[dict(function=name,**x) for name in sorted({x['callee'] for x in calls}) for x in native(name)])
limit=next(x for x in native('add_subprog') if re.search(r'cmp\s+\$0x800,%rax',x['instruction']));write('verifier-limit.csv',[dict(subprogram_cap=2048,upstream_parent_cap=256,new_limit_changes=0,upstream_cap_replay=False,**limit)])
cohort=list(csv.DictReader((ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/functions-01.csv').open()));write('cohort.csv',[dict(table='wk-sched-compiler-refresh-20261016T032528Z',**next(x for x in cohort if x['function']==name)) for name in names])
raw=out/'switch/switch'
if (raw/'summary.json.gz').exists():
 summary=json.loads(z(raw/'summary.json.gz'));assert z(raw/'controller.rc.gz').strip()==b'0' and summary['linked_in_place']==2 and summary['errors']==0 and summary['workload_ok'];write('switch.csv',[summary]);write('journal.csv',read(raw/'journal.csv.gz'));write('linked.csv',read(raw/'linked.csv.gz'));write('switch-functions.csv',read(raw/'functions.csv.gz'));entries=read(raw/'entry-bytes.csv.gz');assert len(entries)==6
 for x in entries:
  b=struct.pack('<QQ',int(x['word0']),int(x['word1']));assert x['matched']=='1'
  if x['version']!='0':assert b[0]==0xe9 and int(x['trace_address'])+5+struct.unpack('<i',b[1:5])[0]==int(x['target'])
 write('entry-bytes.csv',entries);paths=[]
 for edge in callers:
  for x in entries:
   if x['function']==edge['function'] and x['version']!='0':paths.append(dict(function=x['function'],version=x['version'],caller=edge['caller'],caller_address=edge['address'],caller_bytes=edge['bytes'],native_entry=edge['target'],patch_address=x['trace_address'],compiled_target=x['target'],extra_binding_jumps=1,per_call_framework_lookup_or_lock=0,scope='unchanged native call or tail jump, native entry, one bound JMP; not timed'))
 write('call-path.csv',paths)
for entry in inputs:
 for path in [Path(entry['object']),Path(entry['fields']),Path(entry['object']).parent/'component-final.bc']:identities.append(dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
for path in [RT/'image/vmlinux',RT/'image/arch/x86/boot/bzImage',RT/'controller',RT/'manager.o',*sorted((out/'work').glob('*.o'))]:identities.append(dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
write('identities.csv',identities);print(json.dumps(dict(selected=selected,math=math),indent=2))
