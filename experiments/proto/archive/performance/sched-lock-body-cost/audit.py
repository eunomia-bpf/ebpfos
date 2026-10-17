#!/usr/bin/env python3
"""Audit complete bodies, globals, source replay and actual machine frames."""
from pathlib import Path
import argparse,collections,csv,gzip,hashlib,importlib.util,io,json,re,shlex,struct,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07';sys.path.insert(0,str(HERE / '../sched-priority-loop-cost'))
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=module('report',HERE/'report.py');elf=module('elf',HERE / '../sched-linked-body-cost/audit.py');old=module('old',HERE / '../sched-priority-loop-cost/audit.py')
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work';raw=out/'audit';raw.mkdir(exist_ok=True)
names=[x['function'] for x in json.loads((w/'native-abi.json').read_text())['functions']];selected=[x.split()[1] for x in (w/'names.txt').read_text().splitlines()];assert len(names)==137
(w/'all-names.txt').write_text(''.join(str(i)+' '+n+'\n' for i,n in enumerate(names)))
def command(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('census-build',['clang++-18',*flags,'-O2','-std=c++17',HERE / '../sched-linked-body-cost/census.cpp','-o',w/'census'])
frames=[];irs=[]
for form in r.FORMS:
 print('audit '+form,flush=True);text=command(form+'-census',[w/'census',w/(form+'.bc'),w/'all-names.txt']).decode();irs.extend(dict(form=form,**x) for x in csv.DictReader(io.StringIO(text)))
 cache=raw/(form+'-frames.mir.gz')
 if cache.exists():text=gzip.decompress(cache.read_bytes()).decode()
 else:
  args=['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',str(w/(form+'.bc')),'-o','-'];proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);parts=[];part=[];name=None
  for line in proc.stdout:
   if line.startswith('---'):
    if name in names:parts.extend(part)
    part=[];name=None
   if line.startswith('name:'):name=line.split(':',1)[1].strip()
   if name in names:part.append(line)
  if name in names:parts.extend(part)
  error=proc.stderr.read();rc=proc.wait();(raw/(form+'-frames-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=rc,stderr=error)).encode()));assert rc==0,error;text=''.join(parts);cache.write_bytes(gzip.compress(text.encode()))
 starts={x.group(1):x.start() for x in re.finditer(r'^name:[ \t]+(\S+)[ \t]*$',text,re.M)}
 for n in names:
  start=starts[n];body=text[start:text.find('\n...',start)];slots=re.findall(r'type: spill-slot[^}]*',body);frames.append(dict(form=form,function=n,stack_bytes=int(re.search(r'stackSize:\s+(\d+)',body).group(1)),spill_slots=len(slots),spill_bytes=sum(int(re.search(r'size:\s+(\d+)',s).group(1)) for s in slots)))
r.write('ir.csv',irs);r.write('frames.csv',frames)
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
elf.NAMES=set(names);original=old.function_addresses(elf,w/'component.o');refs=globals_used(w/'component.o');bytecode=[]
for form,changed in [('base',set()),('select',{'double_rq_lock'}),('boolean',{'raw_spin_rq_trylock'}),('combined',{'double_rq_lock','raw_spin_rq_trylock'})]:
 actual=old.function_addresses(elf,w/(form+'.o'));actual_refs=globals_used(w/(form+'.o'))
 for n in names:
  same=original[n]==actual[n];same_refs=refs[n]==actual_refs[n];assert (same and same_refs) or n in changed,(form,n);bytecode.append(dict(form=form,function=n,body_equal_after_function_address_resolution=int(same),global_references_equal=int(same_refs)))
r.write('bytecode.csv',bytecode);code=[];path=sorted((out/'attempts').glob('*-compiled'))[-1];path=path/path.name
for form in r.FORMS:
 for n in selected:
  data=gzip.decompress((path/(form+'-copy0-'+n+'.body.gz')).read_bytes());binary=w/(form+'-'+n+'.bin');binary.write_bytes(data);asm=command(form+'-'+n+'-jit',['objdump','-D','-b','binary','-m','i386:x86-64',binary]).decode();code.append(dict(form=form,function=n,jit_bytes=len(data),call_sites=len(re.findall(r'\bcall\s',asm)),protected_address_guards=len(re.findall(r'\$0xffffffffff600000',asm)),branches=len(re.findall(r'\bj[a-z]+\s',asm)),frame_operands=len(re.findall(r'\(%r(?:bp|sp)\)',asm))))
r.write('code.csv',code)
def section(path,name):
 b,_,secs=elf.section_map(path);x=secs[name];return b[x[4]:x[4]+x[5]]
image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image']);native=[]
for part,a,b in [('.BTF',RT/'coherent-substrate-image/vmlinux',image/'vmlinux')]+[(f'.text.{n}',RT/'coherent-substrate-image/vmlinux.o',w/'with-carrier.o') for n in names]:
 x=section(a,part);y=section(b,part);assert x==y;native.append(dict(section=part,bytes=len(x),identical=1,sha256=hashlib.sha256(x).hexdigest()))
r.write('native-audit.csv',native)
ident=[]
for n in ['component-final.bc','component.o','base.o','select.o','boolean.o','combined.o','fields.tsv','control','context','builtin.o']:
 data=(w/n).read_bytes();ident.append(dict(artifact=n,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
for n in ['vmlinux','arch/x86/boot/bzImage']:
 data=(image/n).read_bytes();ident.append(dict(artifact='measurement-image/'+n,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
assert (w/'component.o').read_bytes()==(w/'base.o').read_bytes();r.write('identities.csv',ident)
replay=[]
for source,archive in [('carrier.c',out/'image-build-01/carrier.c.gz'),('abi.h',out/'image-build-01/abi.h.gz'),('inspect.cpp',out/'attempts/01-build/inspect.cpp.gz'),('shape-measured.cpp',out/'attempts/02-forms/shape.cpp.gz'),('shape.cpp',out/'compiler-replay/shape.cpp.gz'),('control.cpp',path.parent/'control.cpp.gz'),('context.cpp',out/'attempts/05-context/context.cpp.gz')]:
 data=(HERE/source).read_bytes();assert data==gzip.decompress(archive.read_bytes());replay.append(dict(source=source,executed_archive=str(archive.relative_to(ROOT)),sha256=hashlib.sha256(data).hexdigest(),identical=1))
r.write('source-replay.csv',replay)
coverage=[];historical={x['function'] for x in csv.DictReader((HERE / '../sched-initializer-loop-cost/coverage.csv').open()) if x['historically_timed']=='1'};historical|=set(selected);wk={x['function']:x for x in csv.DictReader((ROOT/'docs/history/wk-runs/wk-sched-compiler-refresh-20261015T215253Z/functions-01.csv').open())};rt={x['function']:x for x in csv.DictReader((ROOT/'experiments/rt-live/timing-context-data/bindings.csv').open())}
for n in names:
 coverage.append(dict(function=n,historically_timed=int(n in historical),timed_here=int(n in selected),WK_215253Z_admitted=wk[n]['own_body_admitted'],RT_active=rt[n]['active_together']))
r.write('coverage.csv',coverage);assert sum(x['historically_timed'] for x in coverage)==112
inventory=[]
for form in r.FORMS:
 a=[x for x in irs if x['form']==form];b=[x for x in frames if x['form']==form];inventory.append(dict(form=form,originals=len(a),spilling_roots=sum(int(x['spill_bytes'])>0 for x in b),spill_bytes=sum(int(x['spill_bytes']) for x in b),null_roots=sum(int(x['inserted_null_checks'])>0 for x in a),null_sites=sum(int(x['inserted_null_checks']) for x in a),loop_roots=sum(int(x['loops'])>0 for x in a),loops=sum(int(x['loops']) for x in a),native_source_call_roots=sum(int(x['native_boundary_calls'])>0 for x in a),native_source_call_sites=sum(int(x['native_boundary_calls']) for x in a)))
r.write('inventory.csv',inventory);print(inventory);print('Audits passed;112/137 historical names')
