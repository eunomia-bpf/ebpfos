#!/usr/bin/env python3
"""Generated integer contracts retain all-caller proof and source widths."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
import argparse,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('tool','out'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);rows=[];commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True)
  (a.out/(label+'.log')).write_bytes(q.stdout+q.stderr)
  commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2))
  q.check_returncode();return q.stdout.decode()
 run = partial(run_logged, commands=commands, compress=False, log_first=True)
 prefix='typedef unsigned long u64; u64 sink; __attribute__((noinline)) void f(u64 x){sink=x;}'
 cases={
  'constant':(prefix+'void caller(void){f(3);}',3),
  'all-callers':(prefix+'void a(void){f(3);}void b(void){f(7);}',7),
  'guard':(prefix+'void a(u64 x){if(x<8)f(x);}',7),
  'unknown-caller':(prefix+'void a(void){f(3);}void b(u64 x){f(x);}',None),
  'address-escape':(prefix+'void (*escape)(u64)=f;void a(void){f(3);}',None),
  'wide-maximum':(prefix+'void a(void){f(4294967296UL);}',None),
  'mask':(prefix+'void a(u64 x){f(x&7);}',7),
  'forward-chain':(prefix+'__attribute__((noinline))void a(u64 x){f(x);}void b(void){a(7);}',7),
  'no-assumption':(prefix+'void a(u64 x){__builtin_assume(x<8);f(x);}',None),
  'new-caller':(prefix+'void a(void){f(3);}void b(u64 x){f(x);}',None),
  'module-assembly':(prefix+'void a(void){f(3);} __asm__(".pushsection .text\\ncall f\\n.popsection");',None),
  'inline-assembly':(prefix+'void a(void){f(3);}void b(void){__asm__ volatile("call f":::"memory");}',None),
  'record-payload':('typedef unsigned long u64;u64 sink;struct wrapped{u64 n;};__attribute__((noinline))void f(struct wrapped x){sink=x.n;}void a(void){f((struct wrapped){7});}',None),
  'enum-payload':('enum state{A,B};int sink;__attribute__((noinline))void f(enum state x){sink=x;}void a(void){f(B);}',1),
 }
 for name,(source,bound)in cases.items():
  base=a.out/name;base.mkdir();c=base/'source.c';c.write_text(source)
  run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', c, '-o', base / 'source.bc'], a.out / (name + '-compile' + '.log'), record=a.out / 'commands.json', label=name + '-compile').stdout.decode()
  if name=='new-caller':
   text=run(['llvm-dis-18', base / 'source.bc', '-o', '-'], a.out / (name + '-source' + '.log'), record=a.out / 'commands.json', label=name + '-source').stdout.decode()
   text=text.replace('define dso_local void @f(i64 noundef %0)','define dso_local void @f(i64 noundef "ebpfos.source.unsigned_max"="64:3" %0)')
   assert '"ebpfos.source.unsigned_max"="64:3"'in text
   (base/'source.ll').write_text(text);inp=base/'source.ll'
  else:inp=base/'source.bc'
  run([a.tool.resolve(), '--input', inp, '--out', base / 'proof.bc', '--infer', '--repeat'], a.out / (name + '-infer' + '.log'), record=a.out / 'commands.json', label=name + '-infer').stdout.decode()
  run([a.tool.resolve(), '--input', base / 'proof.bc', '--out', base / 'tagged.bc', '--describe'], a.out / (name + '-describe' + '.log'), record=a.out / 'commands.json', label=name + '-describe').stdout.decode()
  text=run(['llvm-dis-18', base / 'tagged.bc', '-o', '-'], a.out / (name + '-inspect' + '.log'), record=a.out / 'commands.json', label=name + '-inspect').stdout.decode()
  assert ('!"arg:max:'+str(bound)+'"'in text)if bound is not None else '!"arg:max:'not in text,(name,text)
  run(['llvm-diff-18', inp, base / 'tagged.bc'], a.out / (name + '-unchanged' + '.log'), record=a.out / 'commands.json', label=name + '-unchanged').stdout.decode()
  if name=='mask':
   # A retained fact belongs to the original physical width, not an equal
   # argument position after register packing or another ABI transformation.
   proof=run(['llvm-dis-18', base / 'proof.bc', '-o', '-'], a.out / (name + '-proof' + '.log'), record=a.out / 'commands.json', label=name + '-proof').stdout.decode()
   for label,value in [('width','32:7'),('overflow','64:4294967296'),('malformed','64:no')]:
    candidate=proof.replace('"64:7"','"'+value+'"');assert candidate!=proof
    (base/(label+'.ll')).write_text(candidate)
    run([a.tool.resolve(), '--input', base / (label + '.ll'), '--out', base / (label + '.bc'), '--describe'], a.out / (label + '.log'), record=a.out / 'commands.json', label=label).stdout.decode()
    revised=run(['llvm-dis-18', base / (label + '.bc'), '-o', '-'], a.out / (label + '-inspect' + '.log'), record=a.out / 'commands.json', label=label + '-inspect').stdout.decode()
    assert '!"arg:max:'not in revised
    rows.append(dict(case=label,bound=None,unchanged=True))
  rows.append(dict(case=name,bound=bound,unchanged=True))
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2));print('IMAGE_INTEGER_CONTRACT_CONTROLS',len(rows))
