#!/usr/bin/env python3
"""Compare complete native union layouts and keep pointer tails refused."""
import argparse,csv,gzip,json,subprocess
from pathlib import Path

SOURCE='''struct node {long value;};
union first {struct node *pointer;unsigned char bytes[32];};
union second {struct {struct node *a,*b;} pair;unsigned char bytes[64];};
union third {struct node *pointers[2];unsigned char bytes[64];};
struct fourth {union first nested;long scalar;};
union fifth {struct {struct node *pointer;int tag;} record;unsigned char bytes[64];};
struct sixth {union second array[2];int flags;};
union hidden {long word;struct node *pointers[4];};
union first one;
union second two;
union third three;
struct fourth four;
union fifth five;
struct sixth six;
union hidden hidden;
long first(struct node *p){one.pointer=p;return one.pointer?one.pointer->value:0;}
long second(struct node *p){two.pair.a=p;return two.pair.a?two.pair.a->value:0;}
long third(struct node *p){three.pointers[1]=p;return three.pointers[1]?three.pointers[1]->value:0;}
long fourth(struct node *p){four.nested.pointer=p;return four.nested.pointer?four.nested.pointer->value:0;}
long fifth(struct node *p){five.record.pointer=p;return five.record.pointer?five.record.pointer->value:0;}
long sixth(struct node *p){six.array[1].pair.b=p;return six.array[1].pair.b?six.array[1].pair.b->value:0;}
long retained(void){return hidden.pointers[3]?hidden.pointers[3]->value:0;}
int main(void){return 0;}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','globals','before_check','check','fields','pahole','out']:p.add_argument('--'+n.replace('_','-'),type=Path,required=True)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd,allow=False):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr))
  if not allow:q.check_returncode()
  return q
 source=a.out/'source.c';source.write_text(SOURCE);run('native',['clang-18','-O0','-g','-gdwarf-5','-no-pie',source,'-o',a.out/'native'])
 run('native-types',[a.pahole.resolve(),'-j1','--btf_encode_detached='+str(a.out/'native.btf'),'--btf_features=encode_force,var,global_var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func',a.out/'native'])
 run('image',['llvm-objcopy-18','--add-section=.BTF='+str(a.out/'native.btf'),a.out/'native',a.out/'image'])
 run('source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',source,'-o',a.out/'source.bc'])
 for arm,tool,check in [('before',a.before,a.before_check),('after',a.globals,a.check)]:
  q=run(arm+'-layouts',[check.resolve(),a.out/'source.bc',a.out/'image',arm]);rows.append(json.loads(q.stdout))
  q=run(arm+'-bind',[tool.resolve(),a.out/'source.bc',a.out/'image',a.out/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'};expected={'hidden'}if arm=='before'else{'one','two','three','four','five','six','hidden'};assert bound==expected,(arm,bound,expected)
  strict=run(arm+'-strict',[tool.resolve(),a.out/'source.bc',a.out/'image',a.out/(arm+'-strict.bc'),'--require-bound'],arm=='before');assert strict.returncode==(6 if arm=='before'else 0)
  run(arm+'-bodies',['llvm-diff-18',a.out/'source.bc',a.out/(arm+'.bc'),'first','second','third','fourth','fifth','sixth','retained','main'])
  table=a.out/(arm+'-writes.tsv');run(arm+'-fields',[a.fields.resolve(),'--input',a.out/(arm+'.bc'),'--btf',a.out/'image','--table',a.out/(arm+'-facts.tsv'),'--report',a.out/(arm+'-sites.tsv'),'--load-table',table]);declarations=list(csv.DictReader(table.open(),delimiter='\t'));rows.append(dict(arm=arm,bindings=len(bound),load_declarations=len(declarations),executed=False))
 # Binding preserves the physical instructions; no pointer load/store is rewritten.
 run('paired-bodies',['llvm-diff-18',a.out/'before.bc',a.out/'after.bc','first','second','third','fourth','fifth','sixth','retained','main'])
 run('repeat',[a.globals.resolve(),a.out/'after.bc',a.out/'image',a.out/'repeat.bc']);run('repeat-bodies',['llvm-diff-18',a.out/'after.bc',a.out/'repeat.bc','first','second','third','fourth','fifth','sixth','retained','main'])
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
