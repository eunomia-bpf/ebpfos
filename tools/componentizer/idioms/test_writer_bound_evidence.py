#!/usr/bin/env python3
"""Source-edge bounds and unresolved writers; no trusted hint or execution."""
import argparse,csv,gzip,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('tool','baseline','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();b=a.out.resolve();b.mkdir(parents=True,exist_ok=True);commands=[];summary=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True)
  commands.append(dict(label=label,argv=args,rc=q.returncode));(b/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(b/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode()
 common='struct cell { unsigned long n; unsigned index; };\n'
 cases={
  'u32-mask':('p->index=x&3;',3,False),
  'u32-guard':('if(x<4)p->index=x;',3,True),
  'u32-return':('if(x>=4)return;p->index=x;',3,True),
  'u64-return':('if(y>=4)return;p->n=y;',3,True),
  'u64-swapped':('if(4>y)p->n=y;',3,True),
  'signed-only-upper':('if((long)y<4)p->n=y;',None,False),
  'signed-both':('if((long)y<0)return;if((long)y>=4)return;p->n=y;',3,True),
  'lower-only':('if(y>3)p->n=y;',None,False),
  'wrong-edge':('if(y<4)return;p->n=y;',None,False),
  'warning-continues':('if(y>=4)warn();p->n=y;',None,False),
  'assume':('__builtin_assume(y<4);p->n=y;',None,False),
  'wrong-value':('if(y>=4)return;p->n=z;',None,False),
  'wrap':('if(y>=4)return;p->n=y-1;',None,False),
  'zext-guard':('if(x>=4)return;p->n=x;',3,True),
  'mod32':('p->index=x%4;',3,False),
  'shift32':('p->index=x>>30;',3,False),
  'select':('p->n=z ? y&3 : 2;',3,False),
  'two-writes':('p->n=y&3;p->n=z;',None,False),
  'atomic-add':('__atomic_fetch_add(&p->n,1,0);',None,False),
 }
 ref=b/'reference.c';ref.write_text(common+'void set(struct cell*p,unsigned x,unsigned long y,unsigned long z){p->n=1;p->index=2;}')
 run('reference',['clang-18','-target','bpf','-O1','-g','-c',ref,'-o',b/'reference.o'])
 for name,(body,bound,guard) in cases.items():
  source=b/(name+'.c');source.write_text(common+'extern void warn(void);void set(struct cell*p,unsigned x,unsigned long y,unsigned long z){'+body+'}')
  inp=b/(name+'.bc');run(name+'-source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',source,'-o',inp])
  for arm,tool in [('before',a.baseline),('after',a.tool)]:
   prefix=b/(name+'-'+arm)
   run(name+'-'+arm,[tool.resolve(),'--input',inp,'--btf',b/'reference.o','--table',str(prefix)+'.scalar','--report',str(prefix)+'.sites','--load-table',str(prefix)+'.load','--pointer-table',str(prefix)+'.pointers','--nullability',str(prefix)+'.facts','--complete-image'])
  for suffix in ('scalar','sites','load','pointers','facts'):
   assert (b/(name+'-before.'+suffix)).read_bytes()==(b/(name+'-after.'+suffix)).read_bytes(),(name,suffix)
  rows=list(csv.DictReader((b/(name+'-after.facts.hints.tsv.writers.tsv')).open(),delimiter='\t'))
  assert rows,(name,'missing actual writer')
  observed=[int(r['maximum'])if r['maximum']else None for r in rows]
  # A field candidate is the maximum of EVERY ordinary writer, never one
  # favourable write. Opaque/warning calls still keep global closure open.
  actual=None if None in observed else max(observed)
  assert actual==bound,(name,actual,bound,rows)
  assert any(r['evidence']=='source_branch'for r in rows)==guard,(name,rows)
  assert all(r['read_promotion']=='0'for r in rows),(name,rows)
  fields=list(csv.DictReader((b/(name+'-after.facts.hints.tsv.writers.tsv.fields.tsv')).open(),delimiter='\t'))
  unknown=list(csv.DictReader((b/(name+'-after.facts.hints.tsv.writers.tsv.unknown.tsv')).open(),delimiter='\t'))
  assert all(int(r['unknown_writers'])==sum(x['count_domain']=='all_fields'for x in unknown)and
      int(r['unknown_scalar_spans'])==sum(x['count_domain']=='scalar_fields'for x in unknown)for r in fields),(name,unknown)
  hints=list(csv.DictReader((b/(name+'-after.facts.hints.tsv')).open(),delimiter='\t'))
  if name=='warning-continues':assert not hints,hints
  summary.append(dict(case=name,writers=len(rows),maximum=actual,source_branch=guard,unchanged_tables=5,read_promotions=0))
 # A small post-initialization write cannot erase a larger original value.
 # Partial writes are unresolved effects, even beside otherwise bounded data.
 for name,tail,partial in [('initializer','',False),('partial-initializer','*(unsigned char *)&p->n=255;',True)]:
  source=b/(name+'.c');source.write_text(common+'struct cell original={100,7};void set(struct cell*p,unsigned x,unsigned long y,unsigned long z){p->n=y&3;'+tail+'}')
  inp=b/(name+'.bc');run(name+'-source',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',source,'-o',inp])
  prefix=b/name
  run(name,[a.tool.resolve(),'--input',inp,'--btf',b/'reference.o','--table',str(prefix)+'.scalar','--report',str(prefix)+'.sites','--pointer-table',str(prefix)+'.pointers','--nullability',str(prefix)+'.facts','--complete-image'])
  fields=list(csv.DictReader((b/(name+'.facts.hints.tsv.writers.tsv.fields.tsv')).open(),delimiter='\t'))
  field=next(r for r in fields if r['offset']=='0'and r['type']=='cell')
  assert int(field['maximum'])==100 and int(field['initializers'])==1,(name,field)
  assert bool(int(field['unknown_scalar_spans']))==partial,(name,field)
  hints=list(csv.DictReader((b/(name+'.facts.hints.tsv')).open(),delimiter='\t'))
  assert any(r['property']=='unsigned_max=100'for r in hints)!=partial,(name,hints)
  summary.append(dict(case=name,maximum=100,partial_writer_blocks=partial,read_promotions=0))
 (b/'summary.json').write_text(json.dumps(summary,indent=2));print('WRITER_BOUND_CONTROLS',len(summary))
if __name__=='__main__':main()
