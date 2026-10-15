#!/usr/bin/env python3
"""MC-decoded bit updates name scalar words, never pointer or index facts."""
import argparse,csv,hashlib,json,subprocess
from pathlib import Path
NAMES=['dynamic64','register100','immediate100','dynamic32','pointer_bits','union_bits','extra_opcode','wrong_element','read_only','negative_index']
REFERENCE='''
struct words { unsigned long bits[2];void *pointer; };
struct words32 { unsigned bits[4];void *pointer; };
struct pointers { void *bits[2]; };
union overlay { unsigned long word;void *pointer; };
struct mixed { union overlay value; };
'''+''.join('void '+n+'(struct '+('words32'if n=='dynamic32'else'pointers'if n=='pointer_bits'else'mixed'if n=='union_bits'else'words')+' *p,unsigned long index) {}\n'for n in NAMES)
HEADER='''target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"
'''
def main():
 p=argparse.ArgumentParser(__doc__)
 for n in ['before','after','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);commands.append(dict(argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands));(a.out/(label+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode()
 (a.out/'reference.c').write_text(REFERENCE);run('btf',['clang-18','-target','bpf','-O1','-g','-c',a.out/'reference.c','-o',a.out/'image.o']);bodies=[]
 for name in NAMES:
  bits=32 if name=='dynamic32'else 64;index='100'if name in ['register100','immediate100']else'-1'if name=='negative_index'else'%index';body='define void @'+name+'(ptr %p,i64 %index) {\n'
  if bits==32:body+='%short = trunc i64 %index to i32\n';index='%short'
  instruction=('bt'if name=='read_only'else'btr')+('l'if bits==32 else'q')+' $1,$0'
  if name=='extra_opcode':instruction+='; nop'
  constraint='i'if name=='immediate100'else'r';element='ptr'if name=='wrong_element'else'i'+str(bits)
  body+='call void asm sideeffect "'+instruction+'", "*m,'+constraint+',~{memory},~{flags}"(ptr elementtype('+element+') %p,i'+str(bits)+' '+index+')\nret void\n}\n';bodies.append(body)
 (a.out/'source.ll').write_text(HEADER+''.join(bodies));run('source',['llvm-as-18',a.out/'source.ll','-o',a.out/'source.bc']);digest=hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest();tables={}
 for arm,tool in [('before',a.before),('after',a.after),('repeat',a.after)]:
  args=[tool.resolve(),'--input',a.out/'source.bc','--btf',a.out/'image.o']
  for flag,suffix in [('table','scalar'),('load-table','fields'),('report','sites'),('pointer-table','pointers'),('nullability','nulls')]:args+=['--'+flag,a.out/(arm+'.'+suffix)]
  run(arm,args);tables[arm]={tuple(r[k]for k in ['function','btf_id','offset','size'])for r in csv.DictReader((a.out/(arm+'.fields')).open(),delimiter='\t')}
 assert tables['before']<=tables['after']and tables['after']==tables['repeat']
 for name,spans in [('dynamic64',{(0,8),(8,8)}),('register100',{(8,8)}),('immediate100',{(0,8)}),('dynamic32',{(0,4),(4,4),(8,4),(12,4)})]:
  actual={(int(r[2]),int(r[3]))for r in tables['after']if r[0]==name};assert actual==spans,(name,actual)
 for name in NAMES[4:]:assert not any(r[0]==name for r in tables['after']),name
 for suffix in ['scalar','pointers','nulls']:assert(a.out/('before.'+suffix)).read_bytes()==(a.out/('after.'+suffix)).read_bytes(),suffix
 assert digest==hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest();checks=dict(source_functions=10,scalar_bit_cases=4,refused_cases=6,register_and_immediate_distinguished=True,old_retained=True,pointer_facts_unchanged=True,source_unchanged=True,idempotent=True);(a.out/'checks.json').write_text(json.dumps(checks));print(json.dumps(checks))
if __name__=='__main__':main()
