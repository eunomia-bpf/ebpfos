#!/usr/bin/env python3
"""Fixed source copies retain padding writes without granting pointer values."""
import argparse,csv,gzip,hashlib,json,subprocess
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
struct tail { word a;unsigned b; };
struct middle { unsigned char a;word b; };
struct halves { unsigned a,b; };
struct pointer { void *p;unsigned b; };
struct array { unsigned cells[3]; };
struct pointers { void *p[2]; };
union mixed { void *p;word bits; };
struct overlay { union mixed value; };
void tail_copy(struct tail *p,struct tail *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void middle_copy(struct middle *p,struct middle *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void halves_copy(struct halves *p,struct halves *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void pointer_copy(struct pointer *p,struct pointer *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void array_copy(struct array *p,struct array *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void pointers_copy(struct pointers *p,struct pointers *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void moved(struct tail *p,struct tail *q) { __builtin_memmove(p,q,sizeof(*p)); }
void dynamic(struct tail *p,struct tail *q,word n) { __builtin_memcpy(p,q,n); }
void partial_pointer(struct pointer *p,struct pointer *q) { __builtin_memcpy(p,q,4); }
void outside(struct tail *p,struct tail *q) { __builtin_memcpy((char *)p+12,q,8); }
void padding_store(struct tail *p) { ((char *)p)[12]=1; }
void pointer_union(struct overlay *p,struct overlay *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void nonzero(struct tail *p) { __builtin_memset(p,1,sizeof(*p)); }
void empty(struct tail *p,struct tail *q) { __builtin_memcpy(p,q,0); }
void tail_word(struct tail *p,word n) { *(word *)((char *)p+8)=n; }
void pointer_tail_word(struct pointer *p,word n) { *(word *)((char *)p+8)=n; }
void pointer_overlap(struct pointer *p,word n) { *(word *)((char *)p+4)=n; }
void ordinary_halves(struct halves *p,word n) { *(word *)p=n; }
'''
def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(a.out/'commands.json').write_text(json.dumps(commands));q.check_returncode()
 (a.out/'source.c').write_text(SOURCE);(a.out/'reference.c').write_text('\n'.join(x.split('{',1)[0]+'{}'if x.startswith('void ')else x for x in SOURCE.splitlines()))
 run('reference',['clang-18','-target','bpf','-O1','-g','-c',a.out/'reference.c','-o',a.out/'image.o'])
 run('source',['clang-18','-O0','-g','-Xclang','-disable-O0-optnone','-emit-llvm','-c',a.out/'source.c','-o',a.out/'raw.bc'])
 run('promote',['opt-18','-passes=mem2reg,verify',a.out/'raw.bc','-o',a.out/'source.bc'])
 original=hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest();tables={}
 for arm,tool in [('before',a.before),('after',a.after),('repeat',a.after)]:
  run(arm,[tool.resolve(),'--input',a.out/'source.bc','--btf',a.out/'image.o','--table',a.out/(arm+'.scalar'),'--load-table',a.out/(arm+'.fields'),'--report',a.out/(arm+'.sites'),'--pointer-table',a.out/(arm+'.pointers'),'--nullability',a.out/(arm+'.nulls')])
  tables[arm]={tuple(x[k]for k in ['function','btf_id','offset','size'])for x in csv.DictReader(open(a.out/(arm+'.fields')),delimiter='\t')}
 assert tables['before']<=tables['after']and tables['after']==tables['repeat']
 def spans(arm,name):return {(int(x[2]),int(x[3]))for x in tables[arm]if x[0]==name}
 accepted=[('tail_copy',(8,8)),('middle_copy',(0,8)),('halves_copy',(0,8)),('pointer_copy',(8,8)),('array_copy',(0,8)),('moved',(8,8)),('pointers_copy',(0,8)),('tail_word',(8,8)),('pointer_tail_word',(8,8))]
 for name,span in accepted:assert span not in spans('before',name)and span in spans('after',name),(name,span)
 for name in ['dynamic','partial_pointer','outside','padding_store','pointer_union','nonzero','empty','pointer_overlap','ordinary_halves']:
  assert spans('before',name)==spans('after',name),name
 assert spans('after','pointers_copy')=={(0,8),(8,8)}
 for name in ['pointer_copy','pointers_copy']:
  assert not any(off<8 and(off,width)!=(0,8)for off,width in spans('after',name)),name
 for suffix in ['scalar','pointers','nulls']:
  assert(a.out/('before.'+suffix)).read_bytes()==(a.out/('after.'+suffix)).read_bytes(),suffix
 assert hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest()==original
 records=[dict(function=name,new_span=list(span))for name,span in accepted]+[dict(function=name,unchanged=True)for name in ['dynamic','partial_pointer','outside','padding_store','pointer_union','nonzero','empty','pointer_overlap','ordinary_halves']]
 (a.out/'summary.json').write_text(json.dumps(records,indent=2)+'\n');print('bulk copy controls',len(records),'all old rows retained; pointer/nullability facts and source unchanged')
if __name__=='__main__':main()
