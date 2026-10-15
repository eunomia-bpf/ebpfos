#!/usr/bin/env python3
"""Split array address calculations preserve source writes, never index facts."""
import argparse,csv,hashlib,json,subprocess
from pathlib import Path
REFERENCE='''
struct cell { struct cell *next,*prev; };
struct state { unsigned long prefix;struct cell queue[4];unsigned long tail; };
struct scalars { unsigned long a,b; };
struct scalar_state { unsigned long prefix;struct scalars queue[4];unsigned long tail; };
struct outer { unsigned long prefix;struct state inner; };
union overlay { struct cell queue[4];unsigned long words[8]; };
struct union_state { unsigned long prefix;union overlay value; };
void split(struct state *p,unsigned long i) {}
void scalar(struct scalar_state *p,unsigned long i) {}
void nested(struct outer *p,unsigned long i) {}
void atomic(struct scalar_state *p,unsigned long i) {}
void partial(struct state *p,unsigned long i) {}
void forged(struct state *p,unsigned long i) {}
void stepping(struct state *p,unsigned long i) {}
void union_array(struct union_state *p,unsigned long i) {}
'''
HEADER='''target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"
%struct.cell = type {ptr,ptr}
%struct.state = type {i64,[4 x %struct.cell],i64}
%struct.scalars = type {i64,i64}
%struct.scalar_state = type {i64,[4 x %struct.scalars],i64}
%struct.outer = type {i64,%struct.state}
%struct.forged = type {i64,[8 x %struct.cell],i64}
%union.overlay = type {[4 x %struct.cell]}
%struct.union_state = type {i64,%union.overlay}
'''
def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);calls=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);calls.append(dict(argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(calls));(a.out/(label+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode()
 (a.out/'reference.c').write_text(REFERENCE);run('btf',['clang-18','-target','bpf','-O1','-g','-c',a.out/'reference.c','-o',a.out/'image.o'])
 bodies=[]
 for name,record,element in [('split','state','cell'),('scalar','scalar_state','scalars'),('nested','outer','cell'),('atomic','scalar_state','scalars'),('partial','state','cell'),('forged','forged','cell'),('stepping','state','cell'),('union_array','union_state','cell')]:
  code=['define void @'+name+'(ptr %p,i64 %i) {']
  if name=='stepping':address='%p'
  else:
   indices='i64 0,i32 1,i32 1'if name=='nested'else'i64 0,i32 1,i32 0'if name=='union_array'else'i64 0,i32 1'
   code+=['%array = getelementptr %struct.'+record+',ptr %p,'+indices];address='%array'
  code+=['%item = getelementptr %struct.'+element+',ptr '+address+',i64 %i']
  if name=='partial':code+=['store i32 0,ptr %item,align 4']
  elif name=='atomic':code+=['%old = atomicrmw add ptr %item,i64 1 monotonic,align 8']
  elif name=='scalar':code+=['store i64 7,ptr %item,align 8']
  else:code+=['store ptr %item,ptr %item,align 8']
  code+=['ret void','}'];bodies.append('\n'.join(code))
 (a.out/'source.ll').write_text(HEADER+'\n'.join(bodies));run('source',['llvm-as-18',a.out/'source.ll','-o',a.out/'source.bc']);digest=hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest();tables={}
 for arm,tool in [('before',a.before),('after',a.after),('repeat',a.after)]:
  args=[tool.resolve(),'--input',a.out/'source.bc','--btf',a.out/'image.o']
  for flag,suffix in [('table','scalar'),('load-table','fields'),('report','sites'),('pointer-table','pointers'),('nullability','nulls')]:args+=['--'+flag,a.out/(arm+'.'+suffix)]
  run(arm,args);tables[arm]={tuple(r[k]for k in ['function','btf_id','offset','size'])for r in csv.DictReader((a.out/(arm+'.fields')).open(),delimiter='\t')}
 assert tables['before']<=tables['after']and tables['after']==tables['repeat']
 for name,start in [('split',8),('scalar',8),('nested',16),('atomic',8)]:
  old={(int(r[2]),int(r[3]))for r in tables['before']if r[0]==name};new={(int(r[2]),int(r[3]))for r in tables['after']if r[0]==name}
  assert not old and new=={(start+i*16,8)for i in range(4)},(name,old,new)
 for name in ['partial','forged','stepping','union_array']:
  assert not any(r[0]==name for r in tables['after']),name
 for suffix in ['scalar','pointers','nulls']:assert (a.out/('before.'+suffix)).read_bytes()==(a.out/('after.'+suffix)).read_bytes(),suffix
 direct=[]
 for name,record in [('split','state'),('scalar','scalar_state'),('nested','outer'),('atomic','scalar_state')]:
  body=next(x for x in bodies if x.startswith('define void @'+name+'('))
  indices='i64 0,i32 1,i32 1,i64 %i'if name=='nested'else'i64 0,i32 1,i64 %i'
  lines=[('%item = getelementptr %struct.'+record+',ptr %p,'+indices)if x.startswith('%item =')else x for x in body.splitlines()];direct.append('\n'.join(lines))
 (a.out/'direct.ll').write_text(HEADER+'\n'.join(direct));run('direct-ir',['llvm-as-18',a.out/'direct.ll','-o',a.out/'direct.bc'])
 run('direct-fields',[a.before.resolve(),'--input',a.out/'direct.bc','--btf',a.out/'image.o','--table',a.out/'direct.scalar','--report',a.out/'direct.sites','--load-table',a.out/'direct.fields'])
 direct_rows={tuple(r[k]for k in ['function','btf_id','offset','size'])for r in csv.DictReader((a.out/'direct.fields').open(),delimiter='\t')}
 assert direct_rows==tables['after'],(direct_rows,tables['after'])
 assert digest==hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest();result=dict(source_functions=8,new_array_writers=4,negative_writers=4,direct_array_equivalence=4,old_retained=True,pointer_facts_unchanged=True,source_unchanged=True,idempotent=True);(a.out/'checks.json').write_text(json.dumps(result));print(json.dumps(result))
if __name__=='__main__':main()
