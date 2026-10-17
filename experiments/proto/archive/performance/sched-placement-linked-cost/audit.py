#!/usr/bin/env python3
"""Retain whole-object census, frames and normalized emitted-body comparisons."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,io,json,re,shlex,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
sys.path.insert(0,str(HERE / '../sched-priority-loop-cost'))
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
elf=module('elf',HERE / '../sched-linked-body-cost/audit.py');old=module('old',HERE / '../sched-priority-loop-cost/audit.py');r=module('report',HERE/'report.py')
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work';raw=out/'audit';raw.mkdir(exist_ok=True)
def command(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
names=[x['function'] for x in json.loads((w/'native-abi.json').read_text())['functions']];assert len(names)==121
(w/'all-names.txt').write_text(''.join(str(i)+' '+n+'\n' for i,n in enumerate(names)));flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('census-build',['clang++-18',*flags,'-O2','-std=c++17',HERE / '../sched-linked-body-cost/census.cpp','-o',w/'census'])
frames=[];ir=[]
for form in ['base','inline','divide','combined']:
 text=command(form+'-census',[w/'census',w/(form+'.bc'),w/'all-names.txt']).decode();ir.extend(dict(form=form,**x) for x in csv.DictReader(io.StringIO(text)))
 cache=raw/(form+'-frames.log.gz')
 if cache.exists():text=gzip.decompress(cache.read_bytes()).split(b'\n',1)[1].decode()
 else:text=command(form+'-frames',['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',w/(form+'.bc'),'-o','-']).decode()
 starts={x.group(1):x.start() for x in re.finditer(r'^name:[ \t]+(\S+)[ \t]*$',text,re.M)}
 for name in names+(['wide_product_quotient'] if form=='combined' else []):
  assert name in starts,name;start=starts[name];body=text[start:text.find('\n...',start)];slots=re.findall(r'type: spill-slot[^}]*',body);frames.append(dict(form=form,function=name,stack_bytes=int(re.search(r'stackSize:\s+(\d+)',body).group(1)),spill_slots=len(slots),spill_bytes=sum(int(re.search(r'size:\s+(\d+)',s).group(1)) for s in slots)))
r.write('ir.csv',ir);r.write('frames.csv',frames)
elf.NAMES=set(names);base=old.function_addresses(elf,w/'base.o');bytecode=[]
for form in ['inline','divide','combined']:
 actual=old.function_addresses(elf,w/(form+'.o'))
 for name in names:bytecode.append(dict(form=form,function=name,body_equal_after_function_address_resolution=int(base[name]==actual[name])))
r.write('bytecode.csv',bytecode)
path=sorted((out/'attempts').glob('*-compiled'))[-1];path=path/path.name;code=[]
for form in ['base','inline','divide','combined']:
 for name in ['place_entity','cputime_adjust']:
  data=gzip.decompress((path/(form+'-copy0-'+name+'.body.gz')).read_bytes());binary=w/(form+'-'+name+'.bin');binary.write_bytes(data);asm=command(form+'-'+name+'-jit',['objdump','-D','-b','binary','-m','i386:x86-64',binary]).decode();code.append(dict(form=form,function=name,jit_bytes=len(data),call_sites=len(re.findall(r'\bcall\s',asm)),protected_address_guards=len(re.findall(r'\$0xffffffffff600000',asm)),branches=len(re.findall(r'\bj[a-z]+\s',asm)),frame_operands=len(re.findall(r'\(%r(?:bp|sp)\)',asm))))
r.write('code.csv',code)
ident=[]
for label,path in [('rt_original',w/'component.o'),('base',w/'base.o'),('inline',w/'inline.o'),('divide',w/'divide.o'),('combined',w/'combined.o'),('fields',w/'fields.tsv')]:
 data=path.read_bytes();ident.append(dict(artifact=label,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
r.write('identity.csv',ident);assert (w/'component.o').read_bytes()==(w/'base.o').read_bytes()
print('Whole121 census, frames and executed code extracted')
