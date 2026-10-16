#!/usr/bin/env python3
"""Host checks for exact helper writes through embedded source arguments."""
import argparse,csv,hashlib,json,subprocess
from pathlib import Path

PREFIX='''typedef unsigned long word;
struct inner { word a,b; }; struct other { word a,b; };
struct outer { word prefix; struct inner member; word tail; };
struct nested { word prefix; struct outer member; };
struct array { word prefix; struct inner member[2]; word tail; };
struct first { struct inner member; word tail; };
struct wrong { word prefix; struct other member; word tail; };
union overlay { struct inner member; struct other other; };
struct pointer { struct inner *member; };
void anchor_outer(struct outer *p){p->prefix=1;}
void anchor_nested(struct nested *p){p->prefix=1;}
void anchor_array(struct array *p){p->prefix=1;}
void anchor_first(struct first *p){p->tail=1;}
void anchor_wrong(struct wrong *p){p->prefix=1;}
void anchor_pointer(struct pointer *p){p->member=0;}
'''
CASES=[
 ('direct','struct outer *p','&p->member',[('outer',16)]),
 ('nested','struct nested *p','&p->member.member',[('nested',24)]),
 ('array','struct array *p','&p->member[1]',[('array',32)]),
 ('first','struct first *p','&p->member',[('first',8)]),
 ('same','struct inner *p','p',[]),
 ('wrong_nominal','struct wrong *p','(struct inner *)&p->member',[]),
 ('scalar_overlay','struct outer *p','(struct inner *)&p->prefix',[]),
 ('unaligned','struct outer *p','(struct inner *)((char *)&p->member+1)',[]),
 ('past_member','struct outer *p','&p->member+1',[]),
 ('negative','struct outer *p','(struct inner *)((char *)p-8)',[]),
 ('loaded','struct pointer *p','p->member',[]),
 ('unknown','struct inner **p','*p',[]),
 ('dynamic','struct array *p, word i','&p->member[i]',[]),
 ('union','union overlay *p','&p->member',[]),
 ('opaque','void *p','p',[]),
]

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));v=subprocess.run(args,capture_output=True,text=True)
  (a.out/(label+'.log')).write_text(v.stdout+v.stderr);commands.append(dict(argv=args,rc=v.returncode))
  (a.out/'commands.json').write_text(json.dumps(commands));v.check_returncode()
 source=PREFIX
 for name,args,actual,expected in CASES:
  source+=f'__attribute__((noinline)) void writer_{name}(struct inner *p){{p->b=7;}}\n'
  source+=f'void caller_{name}({args}){{writer_{name}({actual});}}\n'
 source+='''__attribute__((noinline)) void writer_unused(struct inner *p){p->b=7;}
__attribute__((noinline)) void writer_multi(struct inner *p){p->b=7;}
void caller_multi(struct outer *a,struct first *b){writer_multi(&a->member);writer_multi(&b->member);}
'''
 path=a.out/'source.c';path.write_text(source)
 run('reference',['clang-18','-target','bpf','-O1','-g','-c',path,'-o',a.out/'reference.o'])
 run('source',['clang-18','-O1','-g','-Xclang','-disable-llvm-passes','-emit-llvm','-c',path,'-o',a.out/'source.raw.bc'])
 run('promote',['opt-18','-passes=function(mem2reg),verify',a.out/'source.raw.bc','-o',a.out/'source.bc'])
 digest=hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest();results={}
 for label,tool in [('before',a.before),('after',a.after)]:
  run(label,[tool.resolve(),'--input',a.out/'source.bc','--btf',a.out/'reference.o','--table',a.out/(label+'.scalar.tsv'),'--report',a.out/(label+'.writes.tsv'),'--load-table',a.out/(label+'.load.tsv')])
  results[label]=list(csv.DictReader((a.out/(label+'.load.tsv')).open(),delimiter='\t'))
 assert (a.out/'before.scalar.tsv').read_bytes()==(a.out/'after.scalar.tsv').read_bytes()
 reports=list(csv.DictReader((a.out/'after.writes.tsv').open(),delimiter='\t'))
 roots={x['function'].removeprefix('anchor_'):x['btf_id']for x in reports if x['function'].startswith('anchor_')}
 inner=next(x['btf_id']for x in reports if x['function']=='writer_direct')
 controls=[]
 for name,args,actual,extra in CASES+[('unused','','',[]),('multi','','',[('outer',16),('first',8)])]:
  def selected(label):return {(x['btf_id'],int(x['offset']),int(x['size']))for x in results[label]if x['function']=='writer_'+name}
  expected={(inner,8,8)};assert selected('before')==expected,(name,selected('before'))
  expected.update((roots[root],offset,8)for root,offset in extra)
  assert selected('after')==expected,(name,selected('after'),expected)
  controls.append(dict(case=name,parent_declarations=len(extra),passed=True))
 assert hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest()==digest
 (a.out/'summary.json').write_text(json.dumps(dict(controls=controls,source_unchanged=True,ordinary_writer_table_unchanged=True)))
 print(json.dumps(dict(controls=len(controls),source_unchanged=True,ordinary_writer_table_unchanged=True)))
if __name__=='__main__':main()
