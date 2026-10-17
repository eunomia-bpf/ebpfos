#!/usr/bin/env python3
"""Read LLVM/ELF/MIR; never alter emitted bytecode or native Linux bodies."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,re,shlex,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();out=a.out.resolve();w=out/'work';raw=out/'code';raw.mkdir(exist_ok=True);r=module('report',HERE/'report.py')
 def command(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
 flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode())
 for name in ['inspect']:command(name+'-build',['clang++-18',*flags,'-O2','-std=c++17',HERE/(name+'.cpp'),'-o',w/name])
 if not (w/'quad.bc').exists():
  command('group-compiler-build',['clang++-18',*flags,'-O2','-std=c++17',HERE / '../sched-priority-callback-groups/shape.cpp','-o',w/'group-shape'])
  command('quad-regenerate',[w/'group-shape',w/'step.bc',4,w/'quad.bc'])
  command('quad-replay',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'quad.bc','-o',w/'quad-replay.o'])
  assert (w/'quad-replay.o').read_bytes()==(w/'quad.o').read_bytes()
 sys.path.insert(0,str(HERE / '../sched-priority-loop-cost'))
 elf=module('elf_audit',HERE / '../sched-linked-body-cost/audit.py');old=module('old_audit',HERE / '../sched-priority-loop-cost/audit.py');inventory={x['function'] for x in csv.DictReader((HERE / '../sched-linked-body-cost/inventory.csv').open())};elf.NAMES=inventory;before=old.function_addresses(elf,w/'step.o');changes=[];irs=[];frames=[]
 for form in ['step',*r.FORMS]:
  for row in csv.DictReader(command(form+'-ir',[w/'inspect',w/(form+'.bc')]).decode().splitlines()):irs.append(dict(form=form,**row))
  after=old.function_addresses(elf,w/(form+'.o'));assert set(after)==set(before)==inventory
  for name in sorted(inventory):
   same=before[name]==after[name];assert same,(form,name);changes.append(dict(form=form,function=name,source_root_equal_after_resolving_function_addresses=int(same)))
  cache=raw/(form+'-frames.mir.gz')
  if cache.exists():mir=gzip.decompress(cache.read_bytes()).decode()
  else:
   args=['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',w/(form+'.bc'),'-o','-'];proc=subprocess.Popen(list(map(str,args)),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);selected=[];block=[]
   for line in proc.stdout:
    if line.startswith('---'):
     if any(re.match(r'name:\s+(cpupri_find(?:\.bounded\.(?:callback|group1|group2))?)\s*$',x) for x in block):selected+=block
     block=[]
    block.append(line)
   err=proc.stderr.read();assert proc.wait()==0,err
   if any(re.match(r'name:\s+(cpupri_find(?:\.bounded\.(?:callback|group1|group2))?)\s*$',x) for x in block):selected+=block
   mir=''.join(selected);cache.write_bytes(gzip.compress(mir.encode()))
  for name in ['cpupri_find',*['cpupri_find.bounded.'+x for x in ['callback','group1','group2']]]:
   match=re.search(r'^name:\s+'+re.escape(name)+r'\s*$',mir,re.M);assert match,name;section=mir[match.start():mir.find('\n...',match.end())];slots=re.findall(r'type: spill-slot[^}]*',section);frames.append(dict(form=form,function=name,stack_bytes=int(re.search(r'stackSize:\s+(\d+)',section).group(1)),spill_slots=len(slots),spill_bytes=sum(int(re.search(r'size:\s+(\d+)',x).group(1)) for x in slots),local_object_bytes=sum(int(re.search(r'size:\s+(\d+)',x).group(1)) for x in re.findall(r'type: default[^}]*',section)),BPF_frame_depth_bytes=max([0]+[-int(x) for x in re.findall(r'offset:\s+(-?\d+)',section[:section.index('callSites:')])])))
 r.write('ir.csv',irs);r.write('frames.csv',frames);r.write('source-roots.csv',changes)
 # Retain disassembly for the exact JIT copies, including proof-generated guards.
 paired=r.latest(out,'paired');code=[]
 for form in ['step',*r.FORMS]:
  for name in ['cpupri_find',*['cpupri_find.bounded.'+x for x in ['callback','group1','group2']]]:
   b=gzip.decompress((paired/(form+'-'+name+'.body.gz')).read_bytes());binary=w/(form+'-'+name+'.bin');binary.write_bytes(b);asm=command(form+'-'+name+'-jit',['objdump','-D','-b','binary','-m','i386:x86-64',binary]);code.append(dict(form=form,function=name,jit_bytes=len(b),direct_calls=len(re.findall(rb'\bcall\s',asm)),protected_read_range_guards=len(re.findall(rb'\$0xffffffffff600000',asm)),static_branch_sites=len(re.findall(rb'\bj[a-z]+\s',asm)),static_stack_frame_operands=len(re.findall(rb'\(%r(?:bp|sp)\)',asm))))
 r.write('code.csv',code);print('All 135 source-root bodies unchanged after function address resolution; callback code and helper count change.')
if __name__=='__main__':main()
