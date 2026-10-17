#!/usr/bin/env python3
"""Compare admitted machine code and source caller paths without timings."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,struct,subprocess,difflib
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();rt=ROOT/'.build/rt-scheduler-frontier-20261015-07';image=rt/'coherent-substrate-image/vmlinux'
def zipped(p):return gzip.decompress(p.read_bytes())
def read(p):return list(csv.DictReader(io.StringIO(zipped(p).decode())))
def write(name,rows):
 assert rows,name
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000

def parse(text):
 rows=[]
 for line in text.splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)\s*(\S.*)$',line)
  if m and not re.fullmatch(r'(?:[0-9a-f]{2}\s*)+',m[3]):rows.append(dict(address=int(m[1],16),bytes=bytes.fromhex(m[2]).hex(),instruction=m[3]))
 return rows
admissions=[];bodies=[];code={};normalized={};selected=[]
for form in ['baseline','binary']:
 raw=out/form/'dump';funcs=read(raw/'functions.csv.gz');data=zipped(raw/(form+'.jit.gz'));names={int(x['address']):x['function'] for x in funcs};admissions+=read(raw/'admission.csv.gz')
 for line in zipped(raw/'kallsyms.gz').decode().splitlines():
  v=line.split()
  if len(v)>=3 and int(v[0],16) not in names:names[int(v[0],16)]=v[2]
 for f in funcs:
  start=int(f['address']);body=data[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];binary=out/'work/decode.bin';binary.write_bytes(body)
  text=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(start),str(binary)],text=True);(out/'code').mkdir(exist_ok=True);(out/'code'/(form+'-'+f['function']+'.asm.gz')).write_bytes(gzip.compress(text.encode()));insns=parse(text);code[form,f['function']]=insns;norm=[]
  for x in insns:
   b=bytes.fromhex(x['bytes']);target=''
   if b[:1]==b'\xe8' and len(b)==5:
    address=x['address']+5+struct.unpack('<i',b[1:])[0];target=names.get(address,hex(address));b=b'\xe8\0\0\0\0'
   norm.append((b.hex(),target))
   if f['function']=='raw_spin_rq_trylock':selected.append(dict(form=form,offset=x['address']-start,**x,callee=target))
  normalized[form,f['function']]=norm;bodies.append(dict(form=form,function=f['function'],jit_bytes=f['jit_bytes'],instructions=len(insns),stack_operands=sum(bool(re.search(r'-0x[0-9a-f]+\(%rbp\)',x['instruction'])) for x in insns),calls=sum(x['instruction'].startswith('call') for x in insns)))
write('bodies.csv',bodies)
changes=[]
for old in [x for x in bodies if x['form']=='baseline']:
 new=next(x for x in bodies if x['form']=='binary' and x['function']==old['function']);changes.append(dict(function=old['function'],before_bytes=old['jit_bytes'],after_bytes=new['jit_bytes'],before_instructions=old['instructions'],after_instructions=new['instructions'],same_normalized_code=normalized['baseline',old['function']]==normalized['binary',old['function']]))
assert {x['function'] for x in changes if not x['same_normalized_code']}=={'raw_spin_rq_trylock','__wk_load_component'}
write('changes.csv',changes)
relocations=[]
old=code['baseline','__wk_load_component'];new=code['binary','__wk_load_component'];assert len(old)==len(new)
for index,(left,right) in enumerate(zip(old,new)):
 if left['instruction']==right['instruction'] or (left['instruction'].startswith('call') and right['instruction'].startswith('call')):continue
 assert left['instruction'].startswith('movabs') and right['instruction'].startswith('movabs')
 relocations.append(dict(index=index,before=left['instruction'],after=right['instruction'],origin='cold driver map address relocation'))
write('driver-relocations.csv',relocations)

# Every instruction in the selected compiled function gets one concrete origin.
for x in selected:
 o=x['offset'];last=x['form']=='binary';instruction=x['instruction']
 if o in [0,4,9,16]:origin='JIT entry ENDBR and patch slots'
 elif o in [12,13] or instruction.startswith(('leave','ret')):origin='frame and return'
 elif instruction.startswith(('push','pop')):origin='callee-saved register save or restore'
 elif o in [23,69]:origin='argument preservation or copy'
 elif o in [26,33,38,48,53,80,87,92,102,107]:origin='per-CPU instruction ABI operand or dummy result'
 elif o in [41,95]:origin='source per-CPU INC or DEC'
 elif o in [58,61,63]:origin='inserted NULL failure path'
 elif o==65:origin='source embedded-lock address'
 elif o in [72,124]:origin='source native call'
 elif o==77:origin='save native call result across preemption check'
 elif o in [112,115,120]:origin='materialize and test per-CPU zero flag'
 elif o==122:origin='source conditional preemption branch'
 elif o>=129:origin='binary return conversion'
 else:raise AssertionError(x)
 x['origin']=origin
write('instructions.csv',selected)
# Dump the real native callee and both native boundary bodies, then find all
# actual callers. The full stream is compressed, never a copy of the image.
native=[]
for name in ['raw_spin_rq_trylock','_raw_spin_trylock','preempt_schedule_thunk','add_subprog']:
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(image)],text=True);(out/(name+'.asm.gz')).write_bytes(gzip.compress(text.encode()));rows=parse(text)
 if name=='raw_spin_rq_trylock':
  native=rows;start=rows[0]['address']
  for x in rows:
   o=x['address']-start
   if o in [0,4]:origin='JIT entry ENDBR and patch slots'
   elif o in [9,10,43,44]:origin='frame and return'
   elif o in [13,29]:origin='source per-CPU INC or DEC'
   elif o==20:origin='source embedded-lock address'
   elif o in [24,45]:origin='source native call'
   elif o in [36,50]:origin='source conditional preemption branch'
   elif o in [38,40]:origin='binary return conversion'
   else:raise AssertionError(x)
   x['offset']=o;x['origin']=origin
  write('native-instructions.csv',rows)
 elif name=='add_subprog':
  limit=next(x for x in rows if re.search(r'cmp\s+\$0x800,%rax',x['instruction']));write('verifier-limit.csv',[dict(image='retained RT image',subprogram_cap=2048,upstream_parent_cap=256,new_limit_changes=0,upstream_limit_replay=False,**limit)])
caller_rows=[];current=[];name='';native_entry=native[0]['address'];sites=[]
process=subprocess.Popen(['objdump','--insn-width=16','-dw',str(image)],stdout=subprocess.PIPE,text=True)
with gzip.open(out/'whole-native-machine-code.asm.gz','wt') as archive:
 def finish():
  if not sites:return
  (out/'code'/('caller-'+name+'.asm.gz')).write_bytes(gzip.compress(''.join(current).encode()))
  for x in parse(''.join(current)):caller_rows.append(dict(caller=name,is_selected_call=x['address'] in sites,**x))
 for line in process.stdout:
  archive.write(line);match=re.match(r'^([0-9a-f]+) <([^>]+)>:',line)
  if match:finish();name=match[2];current=[];sites=[]
  current.append(line)
  if re.search(r'\b(?:call|jmp)\s+[0-9a-f]+ <raw_spin_rq_trylock>',line):
   x=parse(line)[0];sites.append(x['address'])
 finish()
assert process.wait()==0
if caller_rows:write('native-callers.csv',caller_rows)
else:(HERE/'native-callers.csv').write_text('caller,is_selected_call,address,bytes,instruction\n')
write('native-caller-census.csv',[dict(function='raw_spin_rq_trylock',native_direct_or_tail_call_sites=sum(bool(x['is_selected_call']) for x in caller_rows),source_calls_in_other_configurations='not evidence of a caller in this image')])
origins=[]
for role in sorted({x['origin'] for x in selected+native}):
 counts={form:sum(x['origin']==role for x in selected if x['form']==form) for form in ['baseline','binary']};counts['native']=sum(x['origin']==role for x in native);origins.append(dict(origin=role,**counts,extra_before=counts['baseline']-counts['native'],extra_after=counts['binary']-counts['native']))
write('origins.csv',origins)
old=[x for x in selected if x['form']=='baseline'];new=[x for x in selected if x['form']=='binary']
for label,body in [('baseline',old),('binary',new)]:
 assert [x['callee'] for x in body if x['callee']]==['_raw_spin_trylock','preempt_schedule_thunk']
assert len(old)-len(new)==2
# The entire changed return sequence, rather than only the deleted branch.
write('return-conversion.csv',[x for x in selected if x['origin']=='binary return conversion'])
for x in read(out/'context/dump/admissions.csv.gz'):admissions.append(dict(x,form='replacement-'+x['form']))
write('identities.csv',json.loads(zipped(out/'identities.json.gz')))
summary=json.loads(zipped(out/'controls/summary.json.gz'));write('controls.csv',summary['controls']);write('effect-controls.csv',[{k:v for k,v in summary.items() if k!='controls'}])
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
writer_counts=[int(x) for x in re.findall(r'field-authority rc=0 functions=143 records=(\d+)',zipped(raw/'controller.log.gz').decode())];assert len(writer_counts)==2 and sum(writer_counts)==len(zipped(raw/'field-authority.csv.gz').splitlines())
for version,label in [('1','first'),('2','second')]:
 result=json.loads(zipped(raw/(label+'.json.gz')));proof=zipped(raw/(label+'.verifier.gz')).decode();admissions.append(dict(form='switch-'+label,result=result['rc'],writer_rows=writer_counts[int(version)-1],functions=sum(x['version']==version for x in exports),slots=len(zipped(raw/(version+'.xlated.gz')))//8,verified=int(re.search(r'processed (\d+) insns',proof)[1]),jit_bytes=len(zipped(raw/(version+'.jited.gz')))))
write('admissions.csv',admissions)
# The native caller still uses the same CALL or tail JMP. Binding adds the
# existing ENDBR and direct JMP at the old entry, with no argument adapter.
paths=[]
for x in caller_rows:
 if not x['is_selected_call']:continue
 b=bytes.fromhex(x['bytes']);assert b[0] in [0xe8,0xe9] and x['address']+5+struct.unpack('<i',b[1:])[0]==native_entry
 paths.append(dict(caller=x['caller'],**x,native_entry=native_entry,compiled_entry_prefix_instructions=2,per_call_lock_or_lookup=0,adapter=0))
write('call-path.csv',paths if paths else [dict(caller='no direct or tail caller in retained native image',is_selected_call=False,address='',bytes='',instruction='',native_entry=native_entry,compiled_entry_prefix_instructions=2,per_call_lock_or_lookup=0,adapter=0)])
print(json.dumps(dict(admissions=admissions,selected=[x for x in bodies if x['function']=='raw_spin_rq_trylock'],native_instructions=len(native),native_callers=len(paths),entry_checks=len(checks)),indent=2))
