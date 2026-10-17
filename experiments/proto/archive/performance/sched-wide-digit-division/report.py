#!/usr/bin/env python3
"""Read emitted code and KVM results; never collect a timing value."""
from pathlib import Path
import argparse,csv,functools,gzip,io,json,re,struct,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();rt=ROOT/'.build/rt-scheduler-frontier-20261015-07';sys.setrecursionlimit(20000)
def z(p):return gzip.decompress(p.read_bytes())
def read(p):return list(csv.DictReader(io.StringIO(z(p).decode())))
def write(n,rows):
 assert rows,n
 with (HERE/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/n).stat().st_size<=1000000

def parse(text):
 rows=[]
 for line in text.splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)\s*(\S.*)$',line)
  if m and not re.fullmatch(r'(?:[0-9a-f]{2}\s*)+',m[3]):rows.append(dict(address=int(m[1],16),bytes=bytes.fromhex(m[2]).hex(),instruction=m[3]))
 return rows
code={};normalized={};bodies=[];selected=[];admissions=[]
for form in ['baseline','digits','inline']:
 raw=out/form/'dump';funcs=read(raw/'functions.csv.gz');data=z(raw/(form+'.jit.gz'));names={int(x['address']):x['function'] for x in funcs};admissions+=read(raw/'admission.csv.gz')
 for line in z(raw/'kallsyms.gz').decode().splitlines():
  v=line.split()
  if len(v)>=3 and int(v[0],16) not in names:names[int(v[0],16)]=v[2]
 for f in funcs:
  start=int(f['address']);body=data[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];binary=out/'work/decode.bin';binary.write_bytes(body)
  text=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(start),str(binary)],text=True);(out/'code').mkdir(exist_ok=True);(out/'code'/(form+'-'+f['function']+'.asm.gz')).write_bytes(gzip.compress(text.encode()));insns=parse(text);code[form,f['function']]=insns;norm=[]
  for x in insns:
   b=bytes.fromhex(x['bytes']);target=''
   if b[:1]==b'\xe8' and len(b)==5:
    address=x['address']+5+struct.unpack('<i',b[1:])[0];target=names.get(address,hex(address));b=b'\xe8\0\0\0\0'
   norm.append((b.hex(),target));x['callee']=target
   if f['function'] in ['cputime_adjust','digit_quotient']:
    o=x['address']-start;asm=x['instruction'];role='source or word-arithmetic lowering'
    if o in [0,4,9,16]:role='JIT entry and patch slots'
    elif re.search(r'-0x[0-9a-f]+\(%rbp\)',asm):role='stack argument or spill'
    elif asm.startswith(('push','pop','leave','ret')) or asm=='mov    %rsp,%rbp':role='frame or register save/restore'
    elif target:role='outlined arithmetic call' if target=='digit_quotient' else 'unchanged Linux source native call'
    elif asm.startswith('div'):role='ordinary BPF word divide'
    elif asm.startswith('j'):role='source/arithmetic/normal JIT branch'
    elif asm=='ud2':role='retained NULL failure path'
    selected.append(dict(form=form,function=f['function'],offset=o,**x,origin=role))
  normalized[form,f['function']]=norm;stack=[x for x in insns if re.search(r'-0x[0-9a-f]+\(%rbp\)',x['instruction'])];slots=sorted({int(re.search(r'-0x([0-9a-f]+)\(%rbp\)',x['instruction'])[1],16) for x in stack})
  bodies.append(dict(form=form,function=f['function'],jit_bytes=f['jit_bytes'],instructions=len(insns),stack_operands=len(stack),stack_slots=len(slots),calls=sum(x['instruction'].startswith('call') for x in insns),word_divides=sum(x['instruction'].startswith('div') for x in insns)))
# Reconcile the unchanged baseline against the earlier full instruction ledger.
prior=[x for x in csv.DictReader((ROOT/'experiments/proto/archive/performance/sched-machine-path/scan-classified.csv').open()) if x['function']=='cputime_adjust']
base=[x for x in selected if x['form']=='baseline'];assert len(prior)==len(base)
for x,y in zip(base,prior):
 assert x['offset']==int(y['offset'])
 if not x['instruction'].startswith('call'):assert x['bytes']==bytes.fromhex(y['bytes']).hex()
 x['origin']=y['role'];x['native_equivalent']=y['native_equivalent'];x['compiler_action']=y['action']
for x in selected:
 if x['function']!='digit_quotient' or x['origin']!='source or word-arithmetic lowering':continue
 mnemonic=x['instruction'].split()[0]
 if mnemonic.startswith('mov'):x['origin']='word operand/result transfer or constant'
 elif mnemonic.startswith(('shl','shr')):x['origin']='digit extraction, normalization or reconstruction'
 elif mnemonic in ['and','or','xor']:x['origin']='digit masking/assembly or register zeroing'
 elif mnemonic.startswith('imul'):x['origin']='quotient estimate/reconstruction product'
 elif mnemonic in ['add','sub']:x['origin']='digit correction/reconstruction arithmetic'
 elif mnemonic in ['test','cmp']:x['origin']='normalization/correction or word-divide condition'
write('bodies.csv',bodies);write('instructions.csv',selected)
origins=[]
for form in ['baseline','digits','inline']:
 for name in ['cputime_adjust','digit_quotient']:
  group=[x for x in selected if x['form']==form and x['function']==name]
  for origin in sorted({x['origin'] for x in group}):origins.append(dict(form=form,function=name,origin=origin,instructions=sum(x['origin']==origin for x in group)))
write('origins.csv',origins)
changes=[];relocs=[]
for form in ['digits','inline']:
 for old in [x for x in bodies if x['form']=='baseline']:
  new=next(x for x in bodies if x['form']==form and x['function']==old['function']);changes.append(dict(form=form,function=old['function'],before_bytes=old['jit_bytes'],after_bytes=new['jit_bytes'],before_instructions=old['instructions'],after_instructions=new['instructions'],same_normalized_code=normalized['baseline',old['function']]==normalized[form,old['function']]))
 assert {x['function'] for x in changes if x['form']==form and not x['same_normalized_code']}=={'cputime_adjust','__wk_load_component'}
 old=code['baseline','__wk_load_component'];new=code[form,'__wk_load_component'];assert len(old)==len(new)
 for index,(left,right) in enumerate(zip(old,new)):
  if left['instruction']==right['instruction'] or (left['instruction'].startswith('call') and right['instruction'].startswith('call')):continue
  assert left['instruction'].startswith('movabs') and right['instruction'].startswith('movabs');relocs.append(dict(form=form,index=index,before=left['instruction'],after=right['instruction']))
write('changes.csv',changes);write('driver-relocations.csv',relocs)
# Dump all native instructions/callees and full actual caller functions from
# this same ELF. The already-published census identifies the selected callers.
for name in ['cputime_adjust','_raw_spin_lock_irqsave','_raw_spin_unlock_irqrestore','add_subprog']:
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(rt/'coherent-substrate-image/vmlinux')]);(out/('native-'+name+'.asm.gz')).write_bytes(gzip.compress(text))
native=parse(z(out/'native-cputime_adjust.asm.gz').decode());code['native','cputime_adjust']=native;write('native-instructions.csv',native)
callers=[x for x in csv.DictReader((ROOT/'experiments/proto/archive/performance/sched-machine-path/native-callers.csv').open()) if x['target']=='cputime_adjust'];assert callers;caller_code=[]
for name in sorted({x['caller'] for x in callers}):
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(rt/'coherent-substrate-image/vmlinux')],text=True);(out/('caller-'+name+'.asm.gz')).write_bytes(gzip.compress(text.encode()));caller_code += [dict(caller=name,**x) for x in parse(text)]
for x in callers:
 actual=next(y for y in caller_code if y['address']==int(x['address']));assert bytes.fromhex(actual['bytes'])==bytes.fromhex(x['bytes'])
write('native-callers.csv',callers);write('caller-instructions.csv',caller_code)
# Machine CFG upper bounds: count instructions, not time or sampled retired
# instructions. Ignore scalar branch correlations; exclude UD2/traps. Each
# native call costs one CALL here because its unchanged body is shared.
def longest(insns,mode,callee_cost=0):
 at={x['address']:i for i,x in enumerate(insns)};back=[]
 for i,x in enumerate(insns):
  jump=re.match(r'j\w+\s+(?:0x)?([0-9a-f]+)',x['instruction'])
  if jump and int(jump[1],16) in at and at[int(jump[1],16)]<i:back.append((i,at[int(jump[1],16)]))
 if mode in ['baseline','outlined-root','inline-root']:assert len(back)==1,(mode,back)
 else:assert not back,(mode,back)
 loop_target=back[0][1] if back else -1
 @functools.lru_cache(None)
 def visit(i,used,seen,divs):
  if i>=len(insns):return None
  x=insns[i];asm=x['instruction'];mn=asm.split()[0];seen=seen or (mode=='baseline' and i==loop_target) or x.get('callee')=='digit_quotient';divs=min(2,divs+mn.startswith('div'))
  if mn in ['ud2','int3']:return None
  cost=1+(callee_cost if x.get('callee')=='digit_quotient' else 0)
  if mn.startswith('ret'):
   okay=seen if mode in ['baseline','outlined-root'] else divs>=2 if mode in ['helper','inline-root'] else divs>=1
   return cost if okay else None
  jump=re.match(r'j\w+\s+(?:0x)?([0-9a-f]+)',asm);nexts=[i+1]
  if jump:
   target=int(jump[1],16)
   if target not in at:
    assert mn=='jmp' and mode=='native',x
    return cost if divs>=1 else None # original unlock tail call
   nexts=[at[target]] if mn=='jmp' else [i+1,at[target]]
  values=[]
  for nxt in nexts:
   extra=int(nxt==loop_target and nxt<i)
   if loop_target>=0 and mode!='baseline' and nxt==loop_target:continue
   if used+extra>63:continue
   value=visit(nxt,used+extra,seen,divs)
   if value is not None:values.append(value+cost)
  return max(values) if values else None
 return visit(0,0,False,0)
helper_bound=longest(code['digits','digit_quotient'],'helper');paths=[]
for form,mode,cost in [('native','native',0),('baseline','baseline',0),('digits','outlined-root',helper_bound),('inline','inline-root',0)]:
 bound=longest(code[form,'cputime_adjust'],mode,cost);assert bound;paths.append(dict(form=form,machine_cfg_instruction_upper_bound=bound,helper_bound_included=helper_bound if form=='digits' else 0,division_rounds=64 if form=='baseline' else 0,word_divides_on_wide_path=1 if form=='native' else 0 if form=='baseline' else 2,scope='syntactic returning division-path bound;scalar branch correlations ignored;not timed'))
write('paths.csv',paths)
# Primary arithmetic results are compared word for word, not by checksum.
math=[]
for form in ['native','compiled-05']:math+=read(out/('arithmetic-'+form)/'math/summary.csv.gz')
assert z(out/'arithmetic-native/math/results.csv.gz')==z(out/'arithmetic-compiled-05/math/results.csv.gz');write('arithmetic.csv',math);write('math-admission.csv',read(out/'arithmetic-compiled-05/math/admission.csv.gz'))
write('controls.csv',json.loads(z(out/'controls.json.gz')))
write('model.csv',list(csv.DictReader((out/'model.csv').open())))
# Exact final generated objects, not the earlier failed map/metadata versions.
identities=json.loads(z(out/'identities.json.gz'))
import hashlib
for f in ['baseline','digits','inline','math']:
 path=out/'work'/(f+'.o');row=dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest());identities=[x for x in identities if x['path']!=row['path']]+[row]
write('identities.csv',identities)
effects=read(out/'ir-counts.csv.gz');assert len(effects)==3
assert len({tuple(x[k] for k in ['loads','stores','volatile_loads','atomic','inline_assembly','native_calls']) for x in effects})==1
write('source-effects.csv',effects)
host=z(out/'host-check.log.gz').decode();header=host.index('cases,zero_high');write('host-arithmetic.csv',list(csv.DictReader(io.StringIO(host[header:]))))
for label in ['context','context-all']:
 if not (out/label/'dump/admissions.csv.gz').exists():continue
 for x in read(out/label/'dump/admissions.csv.gz'):admissions.append(dict(x,form=label+'-'+x['form']))
raw=out/'switch/compiled/compiled';switch=json.loads(z(raw/'summary.json.gz'));assert switch['cells']==135 and switch['observers']==0 and switch['errors']==0;write('switch.csv',[switch]);write('journal.csv',read(raw/'journal.csv.gz'));entries=read(raw/'entry-code.csv.gz');exports=read(raw/'exports.csv.gz');prefix={};targets={}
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
whole_paths=[]
for caller in callers:
 b=bytes.fromhex(caller['bytes']);assert int(caller['address'])+5+struct.unpack('<i',b[1:])[0]==native[0]['address']
 for x in checks:
  if x['function']!='cputime_adjust' or x['kind']!='native':continue
  assert int(x['address'])==native[0]['address']+4
  whole_paths.append(dict(caller=caller['caller'],source_instruction=caller['assembly'],version=x['version'],patch_slot=x['address'],JIT_target=x['target'],extra_native_entry_instructions=2,per_call_lookup_or_lock=0,argument_adapter=0))
write('call-path.csv',whole_paths)
write('whole-path-bounds.csv',[dict(form=x['form'],source_CALL_or_tail_JMP=1,native_entry_prefix=0 if x['form']=='native' else 2,body_bound=x['machine_cfg_instruction_upper_bound'],from_source_call_bound=x['machine_cfg_instruction_upper_bound']+1+(0 if x['form']=='native' else 2),scope=x['scope']) for x in paths])
counts=[int(x) for x in re.findall(r'field-authority rc=0 functions=143 records=(\d+)',z(raw/'controller.log.gz').decode())];assert len(counts)==2 and sum(counts)==len(z(raw/'field-authority.csv.gz').splitlines())
for version,label in [('1','first'),('2','second')]:
 result=json.loads(z(raw/(label+'.json.gz')));proof=z(raw/(label+'.verifier.gz')).decode();admissions.append(dict(form='switch-'+label,result=result['rc'],writer_rows=counts[int(version)-1],functions=sum(x['version']==version for x in exports),slots=len(z(raw/(version+'.xlated.gz')))//8,verified=int(re.search(r'processed (\d+) insns',proof)[1]),jit_bytes=len(z(raw/(version+'.jited.gz')))))
write('admissions.csv',admissions)
limit=next(x for x in parse(z(out/'native-add_subprog.asm.gz').decode()) if re.search(r'cmp\s+\$0x800,%rax',x['instruction']));write('verifier-limit.csv',[dict(image='retained RT image',subprogram_cap=2048,upstream_parent_cap=256,new_limit_changes=0,upstream_limit_replay=False,**limit)])
print(json.dumps(dict(paths=paths,selected=[x for x in bodies if x['function'] in ['cputime_adjust','digit_quotient']],admissions=admissions,matching_arithmetic_rows=65536),indent=2))
