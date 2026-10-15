#!/usr/bin/env python3
"""Count frames and executed JIT shapes in RT's published119-original object."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,re,subprocess
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('report',HERE/'report.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();base=out/'current-119';w=base/'work';names=[x['function'] for x in json.loads((w/'native-abi.json').read_text())['functions']];assert len(names)==119
(w/'all-names.txt').write_text(''.join(str(i)+' '+n+'\n' for i,n in enumerate(names)))
args=list(map(str,[out/'work/census',w/'component-final.bc',w/'all-names.txt']));q=subprocess.run(args,capture_output=True);(base/'census.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();(HERE/'current-119-ir.csv').write_bytes(q.stdout)
cache=base/'frames.mir.gz'
if cache.exists():mir=gzip.decompress(cache.read_bytes()).decode()
else:
 args=['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',str(w/'component-final.bc'),'-o','-'];proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);parts=[];part=[];name=None
 for line in proc.stdout:
  if line.startswith('---'):
   if name in names:parts.extend(part)
   part=[];name=None
  if line.startswith('name:'):name=line.split(':',1)[1].strip()
  if name in names:part.append(line)
 if name in names:parts.extend(part)
 error=proc.stderr.read();rc=proc.wait();(base/'frames-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=rc,stderr=error)).encode()));assert rc==0,error;mir=''.join(parts);cache.write_bytes(gzip.compress(mir.encode()))
rows=[]
for name in names:
 start=re.search(r'^name:\s+'+re.escape(name)+r'\s*$',mir,re.M);assert start,name;t=mir[start.start():mir.find('\n...',start.end())];slots=re.findall(r'type: spill-slot[^}]*',t);rows.append(dict(function=name,stack_bytes=int(re.search(r'stackSize:\s+(\d+)',t).group(1)),spill_slots=len(slots),spill_bytes=sum(int(re.search(r'size:\s+(\d+)',x).group(1)) for x in slots)))
r.write('current-119-frames.csv',rows);path=r.latest(base,'compiled');code=[]
for line in (out/'work/names.txt').read_text().splitlines():
 name=line.split()[1];data=gzip.decompress((path/('copy0-'+name+'.body.gz')).read_bytes());binary=w/(name+'.bin');binary.write_bytes(data);args=['objdump','-D','-b','binary','-m','i386:x86-64',str(binary)];q=subprocess.run(args,capture_output=True);(base/(name+'.asm.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();code.append(dict(function=name,jit_bytes=len(data),direct_call_sites=len(re.findall(rb'\bcall\s',q.stdout)),protected_read_range_guards=len(re.findall(rb'\$0xffffffffff600000',q.stdout)),static_frame_operands=len(re.findall(rb'\(%r(?:bp|sp)\)',q.stdout)),branch_sites=len(re.findall(rb'\bj[a-z]+\s',q.stdout))))
r.write('current-119-code.csv',code)
# Compare instruction bodies and their actual global symbol references, not
# just identical zero relocation placeholders.
import sys,struct
sys.path.insert(0,str(HERE.parent/'sched-priority-loop-cost'))
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
elf=module('elf',HERE.parent/'sched-linked-body-cost/audit.py');previous=module('old',HERE.parent/'sched-priority-loop-cost/audit.py');selected={line.split()[1] for line in (out/'work/names.txt').read_text().splitlines()};elf.NAMES=selected
def globals_used(path):
 b,sh,secs=elf.section_map(path);sym=secs['.symtab'];strings=sh[sym[6]];text=b[strings[4]:strings[4]+strings[5]];symbols=[];ranges={};refs=collections.defaultdict(list)
 for off in range(sym[4],sym[4]+sym[5],sym[9]):
  n,info,other,index,address,size=struct.unpack_from('<IBBHQQ',b,off);name=text[n:text.index(0,n)].decode();symbols.append((name,info&15,index,address,size))
  if info&15==2 and name in selected:ranges[name]=(index,address,size)
 for sec in sh:
  if sec[1]!=9:continue
  for off in range(sec[4],sec[4]+sec[5],sec[9]):
   where,info=struct.unpack_from('<QQ',b,off);name,kind,index,address,size=symbols[info>>32]
   if kind==3 and index<len(sh) and sh[index][2]&4:continue
   for f,(owner,start,length) in ranges.items():
    if owner==sec[7] and start<=where<start+length:refs[f].append((where-start,info&0xffffffff,name,kind))
 return refs
import collections
a=previous.function_addresses(elf,out/'work/component.o');b=previous.function_addresses(elf,w/'component.o');ga=globals_used(out/'work/component.o');gb=globals_used(w/'component.o');r.write('current-119-bytecode.csv',[dict(function=name,same_after_function_address_resolution=int(a[name]==b[name]),global_symbol_references_equal=int(ga[name]==gb[name])) for name in sorted(selected)])
print('Current119 frames, six executed JIT shapes and instruction/global references extracted')
