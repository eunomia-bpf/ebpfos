#!/usr/bin/env python3
"""Read exact JIT/native instructions and callers; no execution or timing."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,subprocess,collections,bisect
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--form',default='base');a=p.parse_args();out=a.out.resolve();raw=out/a.form/'dump';code=out/(a.form+'-code');code.mkdir(exist_ok=True);w=out/'work'
def read(n):return list(csv.DictReader(io.StringIO(gzip.decompress((raw/(n+'.gz')).read_bytes()).decode())))
def write(n,rows):
 with (HERE/n).open('w') as f:
  t=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');t.writeheader();t.writerows(rows)
 assert (HERE/n).stat().st_size<=1000000
funcs=read('functions.csv');jit=gzip.decompress((raw/(a.form+'.jit.gz')).read_bytes());symbols={};all_symbols=[]
for line in gzip.decompress((raw/'kallsyms.gz').read_bytes()).decode().splitlines():
 x=line.split()
 if len(x)>=3 and int(x[0],16):symbols[int(x[0],16)]=x[2];all_symbols.append((int(x[0],16),x[2]))
for x in funcs:symbols[int(x['address'])]=x['function']
starts=sorted(symbols)
def target(addr):
 i=bisect.bisect_right(starts,addr)-1
 if i<0:return hex(addr)
 n=starts[i];return symbols[n]+('+'+hex(addr-n) if addr!=n else '')
def parse(text):
 rows=[]
 for line in text.splitlines():
  m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)\s*([^\s].*)$',line)
  if not m:continue
  asm=m[3].strip()
  if re.fullmatch(r'(?:[0-9a-f]{2}\s*)+',asm):continue
  mnemonic=asm.split()[0];rows.append(dict(address=int(m[1],16),bytes=m[2].strip(),mnemonic=mnemonic,assembly=asm))
 return rows
instructions=[];bodies={};calls=[]
for f in funcs:
 name=f['function'];data=jit[int(f['jit_offset']):int(f['jit_offset'])+int(f['jit_bytes'])];binary=w/'decode.bin';binary.write_bytes(data);text=subprocess.check_output(['objdump','--insn-width=16','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(int(f['address'])),binary]).decode();(code/(name+'.asm.gz')).write_bytes(gzip.compress(text.encode()));body=parse(text);bodies[name]=body
 for i,x in enumerate(body):
  m=re.match(r'(?:call|jmp)\s+0x([0-9a-f]+)',x['assembly']);to=target(int(m[1],16)) if m else ''
  role='source/code generation'
  if x['mnemonic'] in ['endbr64','nop','nopl','nopw','int3']:role='entry/alignment'
  if x['mnemonic'] in ['push','pop','leave'] or x['assembly']=='mov    %rsp,%rbp':role='stock JIT call frame'
  if re.search(r'-(?:0x[0-9a-f]+|\d+)\(%rbp\)',x['assembly']):role='stack argument or spill'
  if x['mnemonic']=='call':role='call'
  if '0xffffffffff600000' in x['assembly']:role='checked kernel access'
  instructions.append(dict(form=a.form,function=name,index=i,offset=x['address']-int(f['address']),**x,call_or_jump_target=to,role=role))
  if to:calls.append(dict(form=a.form,caller=name,instruction_offset=x['address']-int(f['address']),opcode=x['mnemonic'],target=to))
# Every original native caller, not just the named callee's disassembly.
cache=out/'native-all.asm.gz'
if not cache.exists():
 proc=subprocess.Popen(['objdump','--insn-width=16','-dw',str(RT/'coherent-substrate-image/vmlinux')],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 with gzip.open(cache,'wb') as dest:
  while True:
   data=proc.stdout.read(1<<20)
   if not data:break
   dest.write(data)
 error=proc.stderr.read();assert proc.wait()==0,error
sizes={}
for line in subprocess.check_output(['nm','-S','--defined-only',str(RT/'coherent-substrate-image/vmlinux')]).decode().splitlines():
 x=line.split()
 if len(x)==4:
  try:sizes[x[3]]=(int(x[0],16),int(x[1],16))
  except ValueError:pass
def native_body(name):
 xs=parse('\n'.join(native[name]));span=sizes.get(name)
 return [x for x in xs if not span or span[0]<=x['address']<span[0]+span[1]]
native={};current=None
for line in gzip.decompress(cache.read_bytes()).decode().splitlines():
 m=re.match(r'^[0-9a-f]+ <(.+)>:$',line)
 if m:current=m[1];native[current]=[]
 elif current:native[current].append(line)
selected={'cputime_adjust','nr_iowait','nr_running','nr_context_switches','balance_push_set','sched_cpu_starting','prio_changed_stop','arch_cpu_idle_prepare','double_rq_lock'}
for name in list(bodies):
 if name.startswith('__ebpfos_scalar_computation.nr_'):selected.add(name)
# Close the selected call paths over every compiled callee, including the
# compiler's forwarding wrappers. Native source bodies are shared boundaries.
changed=True
while changed:
 changed=False
 for edge in calls:
  to=edge['target'].split('+')[0]
  if edge['caller'] in selected and to in bodies and to not in selected:selected.add(to);changed=True
native_calls=[];native_instructions=[]
for name,lines in native.items():
 for x in native_body(name):
  m=re.search(r'\b(call|jmp)\s+[0-9a-f]+ <([^+>]+)(?:\+[^>]+)?>',x['assembly'])
  if m and m[2] in selected and name!=m[2]:native_calls.append(dict(caller=name,target=m[2],**x))
for name in selected:
 if name not in native:continue
 text='\n'.join(native[name]);(code/(name+'-native.asm.gz')).write_bytes(gzip.compress(text.encode()))
 for i,x in enumerate(native_body(name)):native_instructions.append(dict(function=name,index=i,**x))
write(a.form+'-instructions.csv',[x for x in instructions if x['function'] in selected]);write(a.form+'-calls.csv',calls);write('native-callers.csv',native_calls);write('native-instructions.csv',native_instructions)
# Keep full text for caller and directly named native boundary/helper bodies.
needed={x['caller'] for x in native_calls}|{x['target'].split('+')[0] for x in calls}|selected
for name in needed:
 if name in native:(code/(name+'-native.asm.gz')).write_bytes(gzip.compress('\n'.join(native[name]).encode()))
write(a.form+'-code-counts.csv',[dict(function=n,jit_bytes=next(int(x['jit_bytes']) for x in funcs if x['function']==n),instructions=len(bodies[n]),calls=sum(x['mnemonic']=='call' for x in bodies[n]),native_instructions=len(native_body(n)) if n in native else '') for n in sorted(selected) if n in bodies])
print(a.form,'all JIT/native/caller code saved;selected instructions',sum(x['function'] in selected for x in instructions))
