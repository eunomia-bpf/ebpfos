#!/usr/bin/env python3
"""Normal-return construction facts never promote field reads."""
import argparse,csv,gzip,hashlib,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 bodies={
 'initialize':'store ptr %v,ptr %s\nret void',
 'late_null':'store ptr %v,ptr %s\nstore ptr null,ptr %s\nret void',
 'conditional':'br i1 %c,label %yes,label %exit\nyes:\nstore ptr %v,ptr %s\nbr label %exit\nexit:\nret void',
 'same_branches':'br i1 %c,label %yes,label %no\nyes:\nstore ptr %v,ptr %s\nbr label %exit\nno:\nstore ptr %v,ptr %s\nbr label %exit\nexit:\nret void',
 'different_branches':'br i1 %c,label %yes,label %no\nyes:\nstore ptr %v,ptr %s\nbr label %exit\nno:\nstore ptr %w,ptr %s\nbr label %exit\nexit:\nret void',
 'other_field':'store ptr %v,ptr %s\n%p=getelementptr i8,ptr %s,i64 8\nstore ptr null,ptr %p\nret void',
 'partial':'store ptr %v,ptr %s\nstore i8 0,ptr %s\nret void',
 'integer':'store ptr %v,ptr %s\nstore i64 0,ptr %s\nret void',
 'alias':'store ptr %v,ptr %s\nstore ptr null,ptr %alias\nret void',
 'disjoint':'store ptr %v,ptr %s\nstore ptr null,ptr %alias\nret void',
 'call':'store ptr %v,ptr %s\ncall void @mutate(ptr %s)\nret void',
 'readonly_call':'store ptr %v,ptr %s\ncall void @observe(ptr %s)\nret void',
 'atomic_store':'store atomic ptr %v,ptr %s seq_cst,align 8\nret void',
 'compare_exchange':'store ptr %v,ptr %s\n%old=cmpxchg ptr %s,ptr %v,ptr null seq_cst seq_cst\nret void',
 'readnone_asm':'store ptr %v,ptr %s\ncall void asm sideeffect "","r"(ptr %s) memory(none)\nret void',
 'loop_same':'store ptr %v,ptr %s\nbr label %loop\nloop:\nstore ptr %v,ptr %s\nbr i1 %c,label %loop,label %exit\nexit:\nret void',
 'loop_clear':'store ptr %v,ptr %s\nbr label %loop\nloop:\nbr i1 %c,label %clear,label %exit\nclear:\nstore ptr null,ptr %s\nbr label %loop\nexit:\nret void',
 'no_return':'store ptr %v,ptr %s\nbr label %loop\nloop:\nbr label %loop',
 'unreachable':'store ptr %v,ptr %s\nret void\ndead:\nstore ptr null,ptr %s\nret void',
 'two_returns':'store ptr %v,ptr %s\nbr i1 %c,label %yes,label %no\nyes:\nret void\nno:\nret void',
 'bulk':'store ptr %v,ptr %s\ncall void @llvm.memset.p0.i64(ptr %s,i8 0,i64 16,i1 false)\nret void',
 'poison':'store ptr inttoptr (i64 256 to ptr),ptr %s\nret void',
 'maybe_argument':'store ptr %w,ptr %s\nret void',
 'guarded_return':'%nonzero=icmp ne ptr %w,null\nbr i1 %nonzero,label %yes,label %no\nyes:\nstore ptr %w,ptr %s\nret void\nno:\nunreachable',
 'reentered_value':'br label %loop\nloop:\n%i=phi i32 [0,%entry],[%next,%after]\n%p=phi ptr [%w,%entry],[%v,%after]\n%first=icmp eq i32 %i,0\nbr i1 %first,label %save,label %after\nsave:\nstore ptr %p,ptr %s\nbr label %after\nafter:\n%next=add i32 %i,1\n%more=icmp ult i32 %next,2\nbr i1 %more,label %loop,label %exit\nexit:\n%nonzero=icmp ne ptr %p,null\nbr i1 %nonzero,label %yes,label %no\nyes:\nret void\nno:\nunreachable',
 }
 prefix='struct state {void *head,*tail;};\n'
 c=prefix+''.join(f'void {n}(struct state *s,void *v,void *w,void **alias,_Bool c){{s->head=v;}}\n' for n in bodies)
 (a.out/'source.c').write_text(c)
 def run(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);(a.out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode()
 run('btf',['clang-18','-target','bpf','-O1','-g','-c',a.out/'source.c','-o',a.out/'types.o'])
 source='target datalayout="e-m:e-p:64:64-i64:64-n8:16:32:64-S128"\n'
 for name,body in bodies.items():
  attributes='noalias ' if name=='disjoint' else ''
  source+=f'define void @{name}(ptr {attributes}%s,ptr nonnull %v,ptr %w,ptr {attributes}%alias,i1 %c) {{\nentry:\n{body}\n}}\n'
 source+='declare void @mutate(ptr)\ndeclare void @observe(ptr) memory(read)\ndeclare void @llvm.memset.p0.i64(ptr,i8,i64,i1)\n'
 (a.out/'source.ll').write_text(source);run('assemble',['llvm-as-18',a.out/'source.ll','-o',a.out/'source.bc'])
 before=hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest()
 args=[a.tool.resolve(),'--input',a.out/'source.bc','--btf',a.out/'types.o','--table',a.out/'scalar.tsv','--report',a.out/'writes.tsv','--pointer-table',a.out/'pointers.tsv','--nullability',a.out/'facts.tsv','--postconditions',a.out/'postconditions.tsv']
 run('facts',args)
 rows=list(csv.DictReader((a.out/'postconditions.tsv').open(),delimiter='\t'))
 head={r['function']:r for r in rows if r['field']=='head'};assert set(head)==set(bodies),(set(head),set(bodies))
 positive={'initialize','same_branches','other_field','disjoint','readonly_call','atomic_store','loop_same','unreachable','two_returns','guarded_return'}
 for name,row in head.items():
  assert row['read_promotion']=='0',row
  # The ordinary LLVM nonnull attribute on %v is not a checked caller
  # contract. It does not change the exact returned field value, but only
  # the explicit source guard on %w proves a nonzero return address here.
  assert row['nonzero_address']==str(int(name=='guarded_return')),(name,row)
  if name in positive:assert row['return_value']=='source',row
  elif name=='late_null':assert row['return_value']=='null',row
  elif name=='poison':assert row['return_value']=='integer_address',row
  elif name=='maybe_argument':assert row['return_value']=='source' and row['value_argument']=='2',row
  else:assert row['return_value']=='unresolved',row
 assert head['no_return']['normal_returns']=='0'
 assert head['two_returns']['normal_returns']=='2'
 assert head['unreachable']['normal_returns']=='1'
 assert all(r['effective_nullable']=='1' for r in csv.DictReader((a.out/'facts.tsv').open(),delimiter='\t'))
 expected=(a.out/'postconditions.tsv').read_bytes();run('repeat',args);assert (a.out/'postconditions.tsv').read_bytes()==expected
 assert hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest()==before
 # Optional analysis must leave the existing writer and nullability tables exact.
 originals={n:(a.out/n).read_bytes() for n in ('scalar.tsv','writes.tsv','pointers.tsv','facts.tsv')}
 run('ordinary',args[:-2]);assert all((a.out/n).read_bytes()==v for n,v in originals.items())
 (a.out/'summary.json').write_text(json.dumps(dict(cases=len(bodies),resolved_source_values=len(positive),nonzero_candidates=1,read_promotions=0,input_unchanged=True),indent=2))
 print((a.out/'summary.json').read_text())
if __name__=='__main__':main()
