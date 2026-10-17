#!/usr/bin/env python3
"""Source zero fills include their written representation, not pointer overlays."""
import argparse,csv,hashlib,json,subprocess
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
void tail_zero(struct tail *p) { __builtin_memset(p,0,sizeof(*p)); }
void middle_zero(struct middle *p) { __builtin_memset(p,0,sizeof(*p)); }
void halves_zero(struct halves *p) { __builtin_memset(p,0,sizeof(*p)); }
void pointer_zero(struct pointer *p) { __builtin_memset(p,0,sizeof(*p)); }
void array_zero(struct array *p) { __builtin_memset(p,0,sizeof(*p)); }
void pointers_zero(struct pointers *p) { __builtin_memset(p,0,sizeof(*p)); }
void nonzero(struct tail *p) { __builtin_memset(p,1,sizeof(*p)); }
void dynamic(struct tail *p,word n) { __builtin_memset(p,0,n); }
void partial_pointer(struct pointer *p) { __builtin_memset(p,0,4); }
void outside(struct tail *p) { __builtin_memset((char *)p+12,0,8); }
void padding_store(struct tail *p) { ((char *)p)[12]=0; }
void pointer_union(struct overlay *p) { __builtin_memset(p,0,sizeof(*p)); }
'''
def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--before-existing-rule',action='store_true',help='baseline already retains zero-fill representation spans')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True);commands.append(dict(argv=argv,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands));(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode()
 (a.out/'source.c').write_text(SOURCE)
 (a.out/'reference.c').write_text('\n'.join(line.split('{',1)[0]+'{}'if line.startswith('void ')else line for line in SOURCE.splitlines()))
 run('reference',['clang-18','-target','bpf','-O1','-g','-c',a.out/'reference.c','-o',a.out/'image.o'])
 run('source',['clang-18','-O0','-g','-Xclang','-disable-O0-optnone','-emit-llvm','-c',a.out/'source.c','-o',a.out/'raw.bc'])
 run('promote',['opt-18','-passes=mem2reg,verify',a.out/'raw.bc','-o',a.out/'source.bc'])
 original=hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest();tables={}
 for name,tool in [('before',a.before),('after',a.after),('repeat',a.after)]:
  run(name,[tool.resolve(),'--input',a.out/'source.bc','--btf',a.out/'image.o','--table',a.out/(name+'.scalar'),'--load-table',a.out/(name+'.fields'),'--report',a.out/(name+'.sites'),'--pointer-table',a.out/(name+'.pointers'),'--nullability',a.out/(name+'.nulls')])
  tables[name]={tuple(r[k]for k in ['function','btf_id','offset','size'])for r in csv.DictReader((a.out/(name+'.fields')).open(),delimiter='\t')}
 assert tables['before']<=tables['after'] and tables['after']==tables['repeat']
 def spans(arm,name):return {(int(r[2]),int(r[3]))for r in tables[arm]if r[0]==name}
 for name,where in [('tail_zero',(8,8)),('middle_zero',(0,8)),('halves_zero',(0,8)),('pointer_zero',(8,8)),('array_zero',(0,8))]:
  assert (where in spans('before',name))==a.before_existing_rule and where in spans('after',name),(name,where)
 for name in ['nonzero','dynamic','partial_pointer','outside','padding_store','pointer_union','pointers_zero']:
  assert spans('before',name)==spans('after',name),name
 assert spans('after','pointers_zero')=={(0,8),(8,8)}
 for name in ['pointer_zero','pointers_zero']:
  assert not any(off<8 and (off,width)!=(0,8)for off,width in spans('after',name)),name
 for suffix in ['pointers','nulls','scalar']:
  assert (a.out/('before.'+suffix)).read_bytes()==(a.out/('after.'+suffix)).read_bytes(),suffix
 assert hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest()==original
 result=dict(source_functions=12,new_representation_cases=5,unchanged_cases=7,old_declarations_retained=True,pointer_facts_unchanged=True,source_unchanged=True,idempotent=True)
 (a.out/'checks.json').write_text(json.dumps(result));print(json.dumps(result))
if __name__=='__main__':main()
