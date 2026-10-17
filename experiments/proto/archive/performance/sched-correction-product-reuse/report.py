#!/usr/bin/env python3
"""Adjacent-product reuse: full instruction and KVM functional evidence, no timing."""
from pathlib import Path
import argparse,csv,difflib,functools,gzip,hashlib,io,json,re,struct,subprocess,sys,bisect
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();sys.setrecursionlimit(20000)
def z(p):return gzip.decompress(p.read_bytes())
def read(p):return list(csv.DictReader(io.StringIO(z(p).decode())))
def write(name,rows):
 assert rows,name
 with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for x in rows for k in x)),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000

def parse(text):
 rows=[]
 for line in text.splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)\s*(\S.*)$',line)
  if m and not re.fullmatch(r'(?:[0-9a-f]{2}\s*)+',m[3]):rows.append(dict(address=int(m[1],16),bytes=bytes.fromhex(m[2]).hex(),instruction=m[3]))
 return rows
code={};norm={};bodies=[];selected=[];admissions=[];debug=[]
for form in ['shared','reuse']:
 raw=out/form/'dump';functions=read(raw/'functions.csv.gz');data=z(raw/(form+'.jit.gz'));names={int(x['address']):x['function'] for x in functions};admissions+=read(raw/'admission.csv.gz');lines=read(raw/'lines.csv.gz');lineAt={int(x['address']):x for x in lines};addresses=sorted(lineAt)
 for line in z(raw/'kallsyms.gz').decode().splitlines():
  v=line.split()
  if len(v)>=3:names.setdefault(int(v[0],16),v[2])
 for f in functions:
  start=int(f['address']);body=data[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];binary=out/'work/decode.bin';binary.write_bytes(body)
  text=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(start),str(binary)],text=True);(out/'code').mkdir(exist_ok=True);(out/'code'/(form+'-'+f['function']+'.asm.gz')).write_bytes(gzip.compress(text.encode()));rows=parse(text);code[form,f['function']]=rows;normalized=[];guard=False
  for x in rows:
   b=bytes.fromhex(x['bytes']);callee=''
   if b[:1]==b'\xe8' and len(b)==5:callee=names.get(x['address']+5+struct.unpack('<i',b[1:])[0],'unknown');b=b'\xe8\0\0\0\0'
   x['callee']=callee;x['offset']=x['address']-start;normalized.append((b.hex(),callee))
   if f['function']!='cputime_adjust':continue
   asm=x['instruction'];role='source or product/division integer arithmetic and operand copies';idx=bisect.bisect_right(addresses,x['address'])-1;line=lineAt[addresses[idx]] if idx>=0 and addresses[idx]>=start else {}
   if x['offset'] in [0,4,9,16]:role='JIT entry and patch slots'
   elif re.search(r'-0x[0-9a-f]+\(%rbp\)',asm):role='spill or reload'
   elif asm.startswith(('push','pop','leave','ret')) or asm=='mov    %rsp,%rbp':role='frame, register save or fixed-register DIV save/restore'
   elif callee:role='unchanged source native lock/unlock call'
   elif asm.startswith('div'):role='ordinary word DIV'
   elif asm=='ud2':role='retained NULL failure'
   elif asm.startswith('j'):role='source/arithmetic/JIT branch'
   elif asm.startswith(('test','cmp')):role='source, access or arithmetic condition'
   if '$0xffffffffff600000,%r10' in asm:guard=True
   if guard and re.match(r'mov\s+(?:0x[0-9a-f]+)?\(%rbx\),',asm):guard=False
   if guard:role='retained protected read'
   if 46<=x['offset']<53 or 69<=x['offset']<76:role='retained NULL check'
   row=dict(form=form,**x,origin=role,debug_file=line.get('file',''),debug_line=line.get('line',''));selected.append(row)
   if line:debug.append(dict(form=form,offset=x['offset'],instruction=asm,source_file=line['file'],source_line=line['line']))
  norm[form,f['function']]=normalized;stack=[x for x in rows if re.search(r'-0x[0-9a-f]+\(%rbp\)',x['instruction'])];slots={int(re.search(r'-0x([0-9a-f]+)\(%rbp\)',x['instruction'])[1],16) for x in stack}
  bodies.append(dict(form=form,function=f['function'],jit_bytes=len(body),instructions=len(rows),stack_operands=len(stack),stack_slots=len(slots),calls=sum(x['instruction'].startswith('call') for x in rows),word_divides=sum(x['instruction'].startswith('div') for x in rows)))
write('bodies.csv',bodies);write('selected.csv',[x for x in bodies if x['function']=='cputime_adjust']);write('instructions.csv',selected);write('source-lines.csv',debug);write('admissions.csv',admissions)
changes=[];changed=set()
for old in [x for x in bodies if x['form']=='shared']:
 new=next(x for x in bodies if x['form']=='reuse' and x['function']==old['function']);same=norm['shared',old['function']]==norm['reuse',old['function']]
 if not same:changed.add(old['function'])
 changes.append(dict(function=old['function'],same_normalized_code=same,before_instructions=old['instructions'],after_instructions=new['instructions'],before_bytes=old['jit_bytes'],after_bytes=new['jit_bytes']))
assert changed=={'cputime_adjust','__wk_load_component'},changed;write('changes.csv',changes)
old=code['shared','__wk_load_component'];new=code['reuse','__wk_load_component'];assert len(old)==len(new)
for x,y in zip(old,new):
 if x['instruction']!=y['instruction']:assert (x['instruction'].startswith('call') and y['instruction'].startswith('call')) or (x['instruction'].startswith('movabs') and y['instruction'].startswith('movabs'))
edits=[];old=code['shared','cputime_adjust'];new=code['reuse','cputime_adjust'];key=lambda x:'call '+x['callee'] if x['callee'] else x['instruction'];matcher=difflib.SequenceMatcher(a=[key(x) for x in old],b=[key(x) for x in new],autojunk=False)
for tag,i,j,k,l in matcher.get_opcodes():
 for form,rows in [('shared',old[i:j]),('reuse',new[k:l])]:
  for x in rows:edits.append(dict(edit=tag,form=form,offset=x['offset'],bytes=x['bytes'],instruction=x['instruction'],callee=x['callee']))
write('machine-edits.csv',edits)
# These mnemonic counts are complete, independently of debug attribution.
write('code-shapes.csv',[dict(form=form,movabs=sum(x['instruction'].startswith('movabs') for x in code[form,'cputime_adjust']),comparisons=sum(x['instruction'].startswith('cmp') for x in code[form,'cputime_adjust']),branches=sum(x['instruction'].startswith('j') for x in code[form,'cputime_adjust'])) for form in ['shared','reuse']])

origins=[]
for form in ['shared','reuse']:
 group=[x for x in selected if x['form']==form]
 for role in sorted({x['origin'] for x in group}):origins.append(dict(form=form,origin=role,instructions=sum(x['origin']==role for x in group)))
write('origins.csv',origins)
for name in ['cputime_adjust','_raw_spin_lock_irqsave','_raw_spin_unlock_irqrestore','add_subprog']:
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(RT/'coherent-substrate-image/vmlinux')]);(out/('native-'+name+'.asm.gz')).write_bytes(gzip.compress(text))
native=parse(z(out/'native-cputime_adjust.asm.gz').decode());write('native-instructions.csv',native);write('native-callees.csv',[dict(function=name,**x) for name in ['_raw_spin_lock_irqsave','_raw_spin_unlock_irqrestore'] for x in parse(z(out/('native-'+name+'.asm.gz')).decode())])
# Connect compiler arithmetic regions to the actual source machine operations.
product_ops=[x for x in native if x['instruction'].startswith('mul')]
division_ops=[x for x in native if x['instruction'].startswith('div')]
assert len(product_ops)==1 and len(division_ops)==1
for x in selected:
 file=Path(x['debug_file']).name;line=int(x['debug_line'] or 0)
 if file=='div64.h' and line==110:
  x['arithmetic_region']='complete unsigned product';x['native_operation']=product_ops[0]['instruction'];x['native_address']=product_ops[0]['address']
 elif file in ['digits.h','normalize.h'] or (file=='div64.h' and line==116):
  if file=='normalize.h' and 7<=line<=14:x['arithmetic_region']='normalization decision/value/count'
  elif file=='digits.h':x['arithmetic_region']='quotient estimate and up to two corrections'
  elif file=='div64.h':x['arithmetic_region']='retained64-round fallback'
  else:x['arithmetic_region']='dividend/divisor normalization, digit extraction or reconstruction'
  x['native_operation']=division_ops[0]['instruction'];x['native_address']=division_ops[0]['address']
 else:x['arithmetic_region']='source fields/control, access checks, ABI or register allocation'
 if x['origin'] in ['retained protected read','retained NULL check']:x['remaining_obligation']='actual typed/nonnull producer and lifetime proof; checks retained'
 elif x['origin']=='spill or reload':x['remaining_obligation']='shorten live ranges/register pressure; inspect measured spill slots'
 elif x['callee']:x['remaining_obligation']='same source native operation; no added dispatcher'
write('instructions.csv',selected)
callers=list(csv.DictReader((HERE / '../sched-wide-product-carries/native-callers.csv').open()));caller_rows=[]
for name in sorted({x['caller'] for x in callers}):
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(RT/'coherent-substrate-image/vmlinux')],text=True);(out/('caller-'+name+'.asm.gz')).write_bytes(gzip.compress(text.encode()));caller_rows += [dict(caller=name,**x) for x in parse(text)]
for x in callers:assert bytes.fromhex(next(y for y in caller_rows if y['address']==int(x['address']))['bytes'])==bytes.fromhex(x['bytes'])
write('native-callers.csv',callers);write('caller-instructions.csv',caller_rows)
# Syntactic maximum for a returning route with two word DIVs. Ignore scalar
# correlations and exclude the old fallback backedge and UD2; no timing claim.
def bound(rows):
 at={x['address']:i for i,x in enumerate(rows)};back=[]
 for i,x in enumerate(rows):
  m=re.match(r'j\w+\s+(?:0x)?([0-9a-f]+)',x['instruction'])
  if m and int(m[1],16) in at and at[int(m[1],16)]<i:back.append((i,at[int(m[1],16)]))
 assert len(back)==1,back;loop=back[0][1]
 @functools.lru_cache(None)
 def visit(i,divs):
  if i>=len(rows):return None
  x=rows[i];mn=x['instruction'].split()[0];divs=min(2,divs+mn.startswith('div'))
  if mn in ['ud2','int3']:return None
  if mn.startswith('ret'):return 1 if divs>=2 else None
  m=re.match(r'j\w+\s+(?:0x)?([0-9a-f]+)',x['instruction']);nexts=[i+1]
  if m:
   target=int(m[1],16);assert target in at;nexts=[at[target]] if mn=='jmp' else [i+1,at[target]]
  values=[]
  for nxt in nexts:
   if nxt==loop:continue
   v=visit(nxt,divs)
   if v is not None:values.append(v+1)
  return max(values) if values else None
 return visit(0,0)
write('paths.csv',[dict(form=form,returning_two_divide_route_upper_bound=bound(code[form,'cputime_adjust']),scope='syntactic instruction bound; no scalar correlations; no native callee bodies; not timed') for form in ['shared','reuse']])
effects=read(out/'reuse-effects.csv.gz');assert len({tuple(x[k] for k in ['loads','stores','volatile_loads','atomic','inline_assembly','native_calls']) for x in effects})==1;write('source-effects.csv',effects)
math=[];math_admissions=[]
for form in ['native','base','reuse']:
 path=out/('reuse-math-'+form)/'math'
 assert (path/'summary.csv.gz').exists(), 'wait for every arithmetic guest before reporting'
 math += [dict(arm=form,**x) for x in read(path/'summary.csv.gz')]
 if form!='native':math_admissions += [dict(arm=form,**x) for x in read(path/'admission.csv.gz')];assert z(path/'results.csv.gz')==z(out/'reuse-math-native/math/results.csv.gz')
 if form=='reuse':
  histogram=read(path/'normalization.csv.gz');assert all(int(x['cases'])>0 for x in histogram);write('normalization-cases.csv',histogram)
if math:write('arithmetic.csv',math)
if math_admissions:write('arithmetic-admissions.csv',math_admissions)
identities=[]
for path in [RT/'closed-component/component-final.bc',RT/'closed-component/fields.tsv',RT/'closed-component/entry-sites.json',RT/'coherent-substrate-image/vmlinux',RT/'coherent-substrate-image/arch/x86/boot/bzImage',*[out/'work'/(f+'.o') for f in ['shared','reuse','math-shared','math-reuse']]]:identities.append(dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
write('identities.csv',identities)
limit=next(x for x in parse(z(out/'native-add_subprog.asm.gz').decode()) if re.search(r'cmp\s+\$0x800,%rax',x['instruction']));write('verifier-limit.csv',[dict(subprogram_cap=2048,upstream_parent_cap=256,new_limit_changes=0,upstream_limit_replay=False,**limit)])
print(json.dumps(dict(selected=[x for x in bodies if x['function']=='cputime_adjust'],admissions=admissions,arithmetic=math),indent=2))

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

controls=z(out/'reuse-controls.log.gz').decode();write('controls.csv',list(csv.DictReader(io.StringIO(controls[controls.index('case,expected_reuses'):]))))
for name in ['reuse-shape','reuse-math-shape']:
 text=z(out/(name+'.log.gz')).decode();write(name+'.csv',list(csv.DictReader(io.StringIO(text[text.index('function,product_reuses'):]))))

# Static stack traffic, including fixed-register DIV saves.
spill_rows=[];frame_rows=[]
for form in ['shared','reuse']:
 rows=code[form,'cputime_adjust'];slots=[]
 for x in rows:
  m=re.search(r'-0x([0-9a-f]+)\(%rbp\)',x['instruction'])
  if m:
   slot=int(m[1],16);slots.append(slot);spill_rows.append(dict(form=form,offset=x['offset'],bytes=x['bytes'],instruction=x['instruction'],frame_offset=-slot))
 frame_rows.append(dict(form=form,frame_bytes=max(slots),rbp_spill_accesses=len(slots),push_instructions=sum(x['instruction'].startswith('push') for x in rows),pop_instructions=sum(x['instruction'].startswith('pop') for x in rows),static_word_divides=sum(x['instruction'].startswith('div') for x in rows),static_multiplies=sum(x['instruction'].startswith('imul') for x in rows),scope='static instruction sites, not executed counts'))
write('spill-accesses.csv',spill_rows);write('frame.csv',frame_rows)
regions=[]
for form in ['shared','reuse']:
 rows=[x for x in selected if x['form']==form]
 for region in sorted({x['arithmetic_region'] for x in rows}):regions.append(dict(form=form,source_attribution=region,instructions=sum(x['arithmetic_region']==region for x in rows),scope='debug location with ordinary scheduling; not strict causal or executed count'))
write('regions.csv',regions)

write('undef-control.csv',json.loads(z(out/'undef-control.json.gz')))

# The first source-input dump predates the semantic freeze repair. Retain it
# explicitly as withdrawn generic compiler evidence, not a final admission.
prior=out/'reuse-before-freeze/dump'
if prior.exists():
 fs=read(prior/'functions.csv.gz');f=next(x for x in fs if x['function']=='cputime_adjust');data=z(prior/'reuse.jit.gz');body=data[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];binary=out/'work/freeze-audit.bin';binary.write_bytes(body)
 asm=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(int(f['address'])),str(binary)],text=True);before=parse(asm);symbols={int(x['address']):x['function'] for x in fs}
 for line in z(prior/'kallsyms.gz').decode().splitlines():
  v=line.split()
  if len(v)>=3:symbols.setdefault(int(v[0],16),v[2])
 normalized=[]
 for x in before:
  b=bytes.fromhex(x['bytes']);callee=''
  if b[:1]==b'\xe8' and len(b)==5:callee=symbols.get(x['address']+5+struct.unpack('<i',b[1:])[0],'unknown');b=b'\xe8\0\0\0\0'
  normalized.append((b.hex(),callee))
 same=normalized==norm['reuse','cputime_adjust']
 write('freeze-code.csv',[dict(function='cputime_adjust',before_freeze_instructions=len(before),final_instructions=len(code['reuse','cputime_adjust']),before_freeze_jit_bytes=len(body),final_jit_bytes=next(x['jit_bytes'] for x in bodies if x['form']=='reuse' and x['function']=='cputime_adjust'),same_normalized_machine_code=same,initial_status='withdrawn generic transform; missing shared freeze',final_status='shared frozen factor; x used once; semantic control passes')])
 write('withdrawn-admission.csv',[dict(status='withdrawn before-freeze generic compiler form; source-input dump only',**x) for x in read(prior/'admission.csv.gz')])

# The conservative two-input freeze variant is correct but costs more code.
prior=out/'reuse-both-inputs-frozen/dump'
if prior.exists():
 fs=read(prior/'functions.csv.gz');f=next(x for x in fs if x['function']=='cputime_adjust');data=z(prior/'reuse.jit.gz');body=data[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];binary=out/'work/both-frozen-audit.bin';binary.write_bytes(body);asm=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64',str(binary)],text=True);rows=parse(asm);stack=[x for x in rows if re.search(r'-0x[0-9a-f]+\(%rbp\)',x['instruction'])]
 write('freeze-placement.csv',[dict(form='both-inputs-frozen',status='correct conservative variant',instructions=len(rows),jit_bytes=len(body),rbp_spill_accesses=len(stack),stack_slots=len({int(re.search(r'-0x([0-9a-f]+)\(%rbp\)',x['instruction'])[1],16) for x in stack})),dict(form='factor-only-freeze',status='final; unchanged x has no duplicated use',instructions=len(code['reuse','cputime_adjust']),jit_bytes=next(x['jit_bytes'] for x in bodies if x['form']=='reuse' and x['function']=='cputime_adjust'),rbp_spill_accesses=next(x['stack_operands'] for x in bodies if x['form']=='reuse' and x['function']=='cputime_adjust'),stack_slots=next(x['stack_slots'] for x in bodies if x['form']=='reuse' and x['function']=='cputime_adjust'))])
