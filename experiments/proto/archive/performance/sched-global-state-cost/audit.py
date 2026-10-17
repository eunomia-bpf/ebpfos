#!/usr/bin/env python3
"""Census retained IR, compiler frames and exact executed JIT bodies."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,re,shlex,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work';raw=out/'code';raw.mkdir(exist_ok=True);r=module('report',HERE/'report.py')
def command(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('census-build',['clang++-18',*flags,'-O2','-std=c++17',HERE / '../sched-linked-body-cost/census.cpp','-o',w/'census']);roots=[x['function'] for x in json.loads((w/'native-abi.json').read_text())['functions']];assert len(roots)==106;(w/'all-names.txt').write_text(''.join(str(i)+' '+n+'\n' for i,n in enumerate(roots)));selected=[line.split()[1] for line in (w/'names.txt').read_text().splitlines()];frames=[];ir=[];code=[]
for form,source,stage in [('compiled','component-final','compiled'),('checks','checks','checks'),('divide','divide','divide')]:
 for row in csv.DictReader(command(form+'-census',[w/'census',w/(source+'.bc'),w/'all-names.txt']).decode().splitlines()):ir.append(dict(form=form,**row))
 cache=raw/(form+'-frames.mir.gz')
 if cache.exists():mir=gzip.decompress(cache.read_bytes()).decode()
 else:
  args=list(map(str,['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',w/(source+'.bc'),'-o','-']));proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);blocks=[];block=[];name=None
  for line in proc.stdout:
   if line.startswith('---'):
    if name in roots:blocks.extend(block)
    block=[];name=None
   if line.startswith('name:'):name=line.split(':',1)[1].strip()
   if name in roots:block.append(line)
  if name in roots:blocks.extend(block)
  err=proc.stderr.read();rc=proc.wait();assert rc==0,err;mir=''.join(blocks);cache.write_bytes(gzip.compress(mir.encode()));(raw/(form+'-frame-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=rc,stderr=err)).encode()))
 for name in roots:
  start=re.search(r'^name:\s+'+re.escape(name)+r'\s*$',mir,re.M);assert start,name;section=mir[start.start():mir.find('\n...',start.end())];slots=re.findall(r'type: spill-slot[^}]*',section);frames.append(dict(form=form,function=name,stack_bytes=int(re.search(r'stackSize:\s+(\d+)',section).group(1)),spill_slots=len(slots),spill_bytes=sum(int(re.search(r'size:\s+(\d+)',x).group(1)) for x in slots)))
 path=r.latest(out,stage)
 for name in selected:
  data=gzip.decompress((path/('copy0-'+name+'.body.gz')).read_bytes());binary=w/(form+'-'+name+'.bin');binary.write_bytes(data);asm=command(form+'-'+name,['objdump','-D','-b','binary','-m','i386:x86-64',binary]);code.append(dict(form=form,function=name,jit_bytes=len(data),direct_call_sites=len(re.findall(rb'\bcall\s',asm)),protected_read_range_guards=len(re.findall(rb'\$0xffffffffff600000',asm)),static_frame_operands=len(re.findall(rb'\(%r(?:bp|sp)\)',asm)),branch_sites=len(re.findall(rb'\bj[a-z]+\s',asm))))
r.write('ir.csv',ir);r.write('frames.csv',frames);r.write('code.csv',code)
# RT retired its source aggregate after the guests completed. The six source
# sections can still be compared with the unchanged canonical native base.
elf=module('elf',HERE / '../sched-linked-body-cost/audit.py');reference=Path('/var/tmp/sc-native-inline-cr4-20261012/image/vmlinux.o');before,_,oldsecs=elf.section_map(reference);after,_,newsecs=elf.section_map(w/'with-carrier.o');rows=[]
for name in selected:
 section='.text.'+name;s=oldsecs[section];t=newsecs[section];assert s[5]==t[5];a=before[s[4]:s[4]+s[5]];b=after[t[4]:t[4]+t[5]];assert a==b,name;rows.append(dict(function=name,section=section,bytes=s[5],original_prefix_unchanged=1,sha256=hashlib.sha256(a).hexdigest(),reference=str(reference)))
r.write('native-sections.csv',rows);img=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image']);b,_,sb=elf.section_map(img/'vmlinux');y=sb['.BTF'];bt=b[y[4]:y[4]+y[5]];prior=list(csv.DictReader((HERE / '../sched-cpu-sum-loop-cost/native-btf.csv').open()))[0];assert len(bt)==int(prior['bytes']) and hashlib.sha256(bt).hexdigest()==prior['sha256'];r.write('native-btf.csv',[dict(bytes=len(bt),matches_previously_pushed_RT_BTF_digest=1,sha256=hashlib.sha256(bt).hexdigest())]);print('Census106 roots; six native source sections match canonical base; BTF matches prior RT digest')

# Resolve only function-address relocations before comparing root instructions.
import sys
sys.path.insert(0,str(HERE / '../sched-priority-loop-cost'));old=module('old',HERE / '../sched-priority-loop-cost/audit.py');elf.NAMES=set(roots);base=old.function_addresses(elf,w/'component.o');changes=[]
for form in ['clean','checks','divide']:
 now=old.function_addresses(elf,w/(form+'.o'));changed=set()
 for n in roots:
  same=base[n]==now[n];changes.append(dict(form=form,function=n,source_root_equal_after_function_address_resolution=int(same)))
  if not same:changed.add(n)
 assert changed<={'effective_cpu_util','idle_cpu','dl_bw_visited','cpu_idle_poll_ctrl','sched_update_scaling','update_max_interval'},changed
 print('Changed roots',form,sorted(changed))
r.write('bytecode.csv',changes)
