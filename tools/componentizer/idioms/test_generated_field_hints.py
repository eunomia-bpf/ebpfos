#!/usr/bin/env python3
"""Generated obligations, source ordering, and open/unknown writer controls."""
import argparse,csv,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('tool','baseline','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();b=a.out.resolve();b.mkdir(parents=True,exist_ok=True);commands=[];summary=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=q.returncode));(b/(label+'.log')).write_bytes(q.stdout+q.stderr);(b/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode()
 common='''struct cell { unsigned long n; }; struct links { struct cell *value; struct cell __attribute__((btf_type_tag("percpu"))) *cpu; unsigned long index; struct cell __attribute__((btf_type_tag("rcu"))) *slots[2]; }; struct cell target;
'''
 reference=b/'reference.c';reference.write_text(common+'void set(struct links *p,unsigned long x) { p->value=&target;p->index=x&3; }\n')
 run('reference',['clang-18','-O1','-g','-target','bpf','-c',reference,'-o',b/'reference.o'])
 variants={
  'closed':('p->value=&target;',True,True,None),
  'slice':('p->value=&target;',False,False,None),
  'null':('p->value=0;',True,False,None),
  'mixed':('p->value=x ? &target : 0;',True,False,None),
  'integer':('p->value=(struct cell *)256;',True,False,None),
  'opaque':('asm volatile("callq concealed_writer":::"memory");p->value=&target;',True,False,None),
  'scalar-mask':('p->index=x&3;',True,False,'unsigned_max=3'),
  'scalar-minimum':('p->index=x<3 ? x : 3;',True,False,'unsigned_max=3'),
  'scalar-select-guard':('p->index=(long)x>=0 && (long)x<4 ? x : 3;',True,False,'unsigned_max=3'),
  'scalar-add-mask':('p->index=(x&7)+1;',True,False,'unsigned_max=8'),
  'scalar-guarded-add':('if(x>=8)__builtin_trap();p->index=x+2;',True,False,None),
  'scalar-guard-continues':('if(x>=8)asm volatile("":::"memory");p->index=x+2;',True,False,None),
  'scalar-multiply-add':('p->index=(x&7)*3+2;',True,False,'unsigned_max=23'),
  'scalar-wrapping-add':('p->index=x+1;',True,False,None),
  'scalar-signed-minimum':('p->index=(long)x<3 ? x : 3;',True,False,None),
  'scalar-unknown':('p->index=x;',True,False,None),
  'scalar-assume':('__builtin_assume(x<4);p->index=x;',True,False,None),
  'scalar-partial':('p->index=x&3;*(unsigned char *)&p->index=255;',True,False,None),
  'scalar-atomic-add':('__atomic_fetch_add(&p->index,1,0);',True,False,None),
  'rcu-array-writes':('p->slots[0]=&target;p->slots[1]=0;',True,False,None),
 }
 for name,(body,complete,nonnull,bound) in variants.items():
  source=b/(name+'.c');source.write_text(common+'void set(struct links *p,unsigned long x) {'+body+'}\n');inp=b/(name+'.bc');run(name+'-source',['clang-18','-O1','-g','-target','bpf','-emit-llvm','-c',source,'-o',inp])
  for arm,tool in [('before',a.baseline),('after',a.tool)]:
   prefix=b/(name+'-'+arm);cmd=[tool.resolve(),'--input',inp,'--btf',b/'reference.o','--table',str(prefix)+'.scalar','--report',str(prefix)+'.sites','--load-table',str(prefix)+'.load','--pointer-table',str(prefix)+'.pointers','--nullability',str(prefix)+'.facts']
   if complete:cmd.append('--complete-image')
   if arm=='after':cmd+=['--field-hints',str(prefix)+'.hints']
   run(name+'-'+arm,cmd)
  for suffix in ('scalar','sites','load','pointers','facts'):
   assert (b/(name+'-before.'+suffix)).read_bytes()==(b/(name+'-after.'+suffix)).read_bytes(),(name,suffix)
  rows=list(csv.DictReader((b/(name+'-after.hints')).open(),delimiter='\t'));inferred=[r for r in rows if r['source']=='1']
  assert any(r['property']=='nonnull' for r in inferred)==nonnull,(name,rows)
  assert [r['property'] for r in inferred if r['property'].startswith('unsigned_max=')]==([bound]if bound else[]),(name,rows)
  assert len([r for r in rows if r['property']=='percpu' and r['source']=='2'])==1,(name,rows)
  assert len([r for r in rows if r['property']=='rcu' and r['source']=='2' and r['field']=='slots'])==1,(name,rows)
  assert all(r['read_promotion']=='0'for r in rows),(name,rows)
  if name in ('scalar-guarded-add','scalar-guard-continues'):
   writers=list(csv.DictReader((b/(name+'-after.hints.writers.tsv')).open(),delimiter='\t'))
   observed=[r['maximum']for r in writers if r['function']=='set' and r['field']=='index']
   assert observed==(['9']if name=='scalar-guarded-add'else['']),(name,observed)
  if name=='closed':
   prefix=b/'automatic';run('automatic-output',[a.tool.resolve(),'--input',inp,'--btf',b/'reference.o','--table',str(prefix)+'.scalar','--report',str(prefix)+'.sites','--pointer-table',str(prefix)+'.pointers','--nullability',str(prefix)+'.facts','--complete-image'])
   assert Path(str(prefix)+'.facts.hints.tsv').read_bytes()==(b/(name+'-after.hints')).read_bytes()
  summary.append(dict(case=name,inferred=len(inferred),linux_source=2,proposals=0,read_promotions=0,unchanged_tables=5))
 (b/'summary.json').write_text(json.dumps(summary,indent=2));print('GENERATED_HINT_CONTROLS',len(summary),'unchanged tables',5*len(summary))
if __name__=='__main__':main()
