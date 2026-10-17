#!/usr/bin/env python3
"""Complete/partial bulk writers, effect closure, and unchanged authority."""
import argparse,csv,gzip,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('tool','baseline','out'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();b=a.out.resolve();b.mkdir(parents=True,exist_ok=True);commands=[];summary=[]
 def run(name,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);commands.append(dict(label=name,argv=args,rc=q.returncode))
  (b/(name+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(b/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode()
 def rows(path):return list(csv.DictReader(path.open(),delimiter='\t'))
 common='struct cell {unsigned long value;};struct box {unsigned long n;struct cell *ptr;unsigned small;};struct cell target;\n'
 signature='void set(struct box*p,struct box*q,unsigned long n,unsigned char byte)'
 ref=b/'reference.c';ref.write_text(common+signature+'{p->n=n;p->ptr=&target;p->small=1;}')
 run('reference',['clang-18','-target','bpf','-g','-O1','-c',ref,'-o',b/'reference.o'])
 cases={
  'zero':('__builtin_memset(p,0,sizeof(*p));','bulk_fill',0),
  'nonzero':('__builtin_memset(p,1,sizeof(*p));','bulk_fill',0),
  'byte-intermediate':('p->n=512;__builtin_memset(&p->n,1,8);','bulk_fill',0),
  'variable-byte':('__builtin_memset(p,byte,sizeof(*p));','bulk_fill',0),
  'copy':('__builtin_memcpy(p,q,sizeof(*p));','bulk_copy',0),
  'move':('__builtin_memmove(p,q,sizeof(*p));','bulk_copy',0),
  'partial-pointer':('__builtin_memset((char*)&p->ptr+1,0,3);','bulk_fill',0),
  'partial-scalar':('__builtin_memset((char*)&p->n+1,0,3);','bulk_fill',0),
  'padding':('__builtin_memset((char*)p+20,0,4);',None,0),
  'oversize':('__builtin_memset(p,0,sizeof(*p)+1);',None,1),
  'dynamic-length':('__builtin_memset(p,0,n);',None,1),
  'zero-length':('__builtin_memset((void*)0,0,0);','zero_length_memory',0),
  'mixed-null':('p->ptr=&target;__builtin_memset(&p->ptr,0,sizeof(p->ptr));','bulk_fill',0),
  'opaque':('__builtin_memset(p,0,sizeof(*p));asm volatile("callq concealed_writer":::"memory");','bulk_fill',1),
  'assume':('__builtin_assume(n<4);p->n=n;','optimizer_constraint',0),
 }
 for name,(body,kind,unknown)in cases.items():
  src=b/(name+'.c');src.write_text(common+signature+'{'+body+'}')
  raw=b/(name+'-raw.bc');inp=b/(name+'.bc')
  run(name+'-source',['clang-18','-target','bpf','-O1','-g','-Xclang','-disable-llvm-passes','-emit-llvm','-c',src,'-o',raw])
  run(name+'-promote',['opt-18','-passes=function(mem2reg),verify',raw,'-o',inp])
  for arm,tool in [('before',a.baseline),('after',a.tool)]:
   pre=b/(name+'-'+arm)
   run(name+'-'+arm,[tool.resolve(),'--input',inp,'--btf',b/'reference.o','--table',str(pre)+'.scalar','--report',str(pre)+'.sites','--load-table',str(pre)+'.load','--pointer-table',str(pre)+'.pointers','--nullability',str(pre)+'.facts','--complete-image'])
  pre=b/(name+'-after');base=str(pre)+'.facts.hints.tsv.writers.tsv'
  effects=rows(Path(base+'.effects.tsv'));open_=rows(Path(base+'.unknown.tsv'))
  assert sum(r['count_domain']=='all_fields'for r in open_)==unknown,(name,open_)
  assert (kind in {r['effect']for r in effects})if kind else not effects,(name,effects)
  for suffix in ('scalar','sites','load'):
   assert Path(str(pre)+'.'+suffix).read_bytes()==(b/(name+'-before.'+suffix)).read_bytes(),(name,suffix)
  fields=rows(Path(base+'.fields.tsv'));facts=rows(Path(str(pre)+'.facts'))
  pointers=[r for r in facts if r['type']=='box'and r['field']=='ptr']
  if name in ('zero','mixed-null'):assert pointers and int(pointers[0]['nulls'])==1 and pointers[0]['effective_nullable']=='1',(name,pointers)
  if name=='nonzero':assert int(pointers[0]['integer_addresses'])==1 and pointers[0]['candidate_nonnull']=='0',pointers
  if name in ('copy','move','partial-pointer','variable-byte'):assert int(pointers[0]['maybe'])==1 and pointers[0]['candidate_nonnull']=='0',(name,pointers)
  if name in ('zero','nonzero'):
   expected=0 if name=='zero'else 0x0101010101010101
   field=next(r for r in fields if r['type']=='box'and r['offset']=='0');assert int(field['maximum'])==expected,(name,field)
  if name=='byte-intermediate':
   field=next(r for r in fields if r['type']=='box'and r['offset']=='0')
   assert int(field['maximum'])==0x0101010101010201,(name,field)
  if name in ('partial-scalar','assume'):
   field=next(r for r in fields if r['type']=='box'and r['offset']=='0');assert field['maximum']==''and field['unproved_value']=='1',(name,field)
  hints=rows(Path(str(pre)+'.facts.hints.tsv'));assert all(r['read_promotion']=='0'for r in hints)
  summary.append(dict(case=name,effects=len(effects),unknown_writers=unknown,unchanged_authority_tables=3,read_promotions=0))
 # A lifetime operation remains an open initialization/lifetime obligation.
 text=subprocess.check_output(['llvm-dis-18',str(b/'assume.bc'),'-o','-'],text=True)
 text=text.replace('  ret void','  call void @llvm.lifetime.end.p0(i64 24, ptr %0)\n  ret void',1)
 text+='\ndeclare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture)\n';inp=b/'lifetime.ll';inp.write_text(text)
 pre=b/'lifetime';run('lifetime',[a.tool.resolve(),'--input',inp,'--btf',b/'reference.o','--table',str(pre)+'.scalar','--report',str(pre)+'.sites','--pointer-table',str(pre)+'.pointers','--nullability',str(pre)+'.facts','--complete-image'])
 open_=rows(Path(str(pre)+'.facts.hints.tsv.writers.tsv.unknown.tsv'));assert any(r['reason']=='lifetime_transition'for r in open_),open_
 summary.append(dict(case='lifetime',unknown_writers=1,read_promotions=0))
 (b/'summary.json').write_text(json.dumps(summary,indent=2));print('BULK_WRITER_EFFECT_CONTROLS',len(summary))
if __name__=='__main__':main()
