#!/usr/bin/env python3
"""Audit current137 code and preserve only relevant machine-frame documents."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,io,json,re,subprocess,sys,struct,collections
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());sys.path.insert(0,str(HERE / '../sched-priority-loop-cost'))
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=module('report',HERE/'report.py');elf=module('elf',HERE / '../sched-linked-body-cost/audit.py');old=module('old',HERE / '../sched-priority-loop-cost/audit.py')
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();base=out/'current137';w=base/'work';raw=base/'audit';raw.mkdir(exist_ok=True);names=[x['function'] for x in json.loads((w/'native-abi.json').read_text())['functions']];assert len(names)==137
(w/'all-names.txt').write_text(''.join(str(i)+' '+n+'\n' for i,n in enumerate(names)));irs=[];frames=[]
for form in ['base','full']:
 args=list(map(str,[out/'work/census',w/(form+'.bc'),w/'all-names.txt']));q=subprocess.run(args,capture_output=True);(raw/(form+'-census.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();irs.extend(dict(form=form,**x) for x in csv.DictReader(io.StringIO(q.stdout.decode())))
 cache=raw/(form+'-frames.mir.gz')
 if cache.exists():
  text=gzip.decompress(cache.read_bytes()).decode();starts={x.group(1):x.start() for x in re.finditer(r'^name:[ \t]+(\S+)[ \t]*$',text,re.M)}
 else:
  text=None
 if text is None:
  args=['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',str(w/(form+'.bc')),'-o','-'];proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);parts=[];part=[];name=None
  for line in proc.stdout:
   if line.startswith('---'):
    if name in names:parts.extend(part)
    part=[];name=None
   if line.startswith('name:'):name=line.split(':',1)[1].strip()
   if name in names:part.append(line)
  if name in names:parts.extend(part)
  error=proc.stderr.read();rc=proc.wait();(raw/(form+'-frames-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=rc,stderr=error)).encode()));assert rc==0,error;text=''.join(parts);(raw/(form+'-frames.mir.gz')).write_bytes(gzip.compress(text.encode()));starts={x.group(1):x.start() for x in re.finditer(r'^name:[ \t]+(\S+)[ \t]*$',text,re.M)}
 for n in names:
  start=starts[n];body=text[start:text.find('\n...',start)];slots=re.findall(r'type: spill-slot[^}]*',body);frames.append(dict(form=form,function=n,stack_bytes=int(re.search(r'stackSize:\s+(\d+)',body).group(1)),spill_slots=len(slots),spill_bytes=sum(int(re.search(r'size:\s+(\d+)',s).group(1)) for s in slots)))
r.write('current137-ir.csv',irs);r.write('current137-frames.csv',frames);elf.NAMES=set(names);original=old.function_addresses(elf,w/'component.o');rows=[]
for form,path in [('reemitted',w/'base-reemit.o'),('full',w/'full.o')]:
 actual=old.function_addresses(elf,path)
 for n in names:rows.append(dict(form=form,function=n,body_equal_after_function_address_resolution=int(original[n]==actual[n])))
def globals_used(path):
 b,sh,secs=elf.section_map(path);sym=secs['.symtab'];strings=sh[sym[6]];text=b[strings[4]:strings[4]+strings[5]];symbols=[];ranges={};refs=collections.defaultdict(list)
 for off in range(sym[4],sym[4]+sym[5],sym[9]):
  n,info,other,index,address,size=struct.unpack_from('<IBBHQQ',b,off);name=text[n:text.index(0,n)].decode();symbols.append((name,info&15,index,address,size))
  if info&15==2 and name in names:ranges[name]=(index,address,size)
 for sec in sh:
  if sec[1]!=9:continue
  for off in range(sec[4],sec[4]+sec[5],sec[9]):
   where,info=struct.unpack_from('<QQ',b,off);name,kind,index,address,size=symbols[info>>32]
   if kind==3 and index<len(sh) and sh[index][2]&4:continue
   for f,(owner,start,length) in ranges.items():
    if owner==sec[7] and start<=where<start+length:refs[f].append((where-start,info&0xffffffff,name,kind))
 return refs
original_refs=globals_used(w/'component.o')
for form,path in [('reemitted',w/'base-reemit.o'),('full',w/'full.o')]:
 actual_refs=globals_used(path)
 for x in rows:
  if x['form']==form:x['global_references_equal']=int(original_refs[x['function']]==actual_refs[x['function']])
r.write('current137-bytecode.csv',rows);code=[]
for form in ['base','full']:
 for name in (w/'names.txt').read_text().splitlines():
  name=name.split()[1];data=gzip.decompress((base/'attempts/04-compiled/04-compiled'/(form+'-copy0-'+name+'.body.gz')).read_bytes());binary=w/(form+'-'+name+'.bin');binary.write_bytes(data);q=subprocess.run(['objdump','-D','-b','binary','-m','i386:x86-64',binary],capture_output=True);q.check_returncode();(raw/(form+'-'+name+'.asm.gz')).write_bytes(gzip.compress(q.stdout));s=q.stdout.decode();code.append(dict(form=form,function=name,jit_bytes=len(data),call_sites=len(re.findall(r'\bcall\s',s)),branches=len(re.findall(r'\bj[a-z]+\s',s)),bit_clear_sites=len(re.findall(r'\bbtr\s',s)),bit_set_sites=len(re.findall(r'\bbts\s',s)),frame_operands=len(re.findall(r'\(%r(?:bp|sp)\)',s))))
r.write('current137-code.csv',code)
print('Current137 frames/code/census extracted')
