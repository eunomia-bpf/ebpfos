#!/usr/bin/env python3
"""Host controls for enclosing-object argument descriptions; no KVM claim."""
import argparse,json,re,subprocess,os
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
struct node { struct node *left,*right;word key; };
struct owner { word prefix;struct node member;word aggregate; };
struct zero_owner { struct node member;word aggregate; };
extern void consume(struct zero_owner *);
__attribute__((noinline)) void rotate(struct node *a,struct node *b) {
 struct owner *x=(void *)((char *)a-8),*y=(void *)((char *)b-8);
 y->aggregate=x->aggregate;x->aggregate=x->prefix+x->member.key;
}
__attribute__((noinline)) void zero(struct node *a,struct node *b) {
 struct zero_owner *x=(void *)a,*y=(void *)b;y->aggregate=x->aggregate;x->aggregate=x->member.key;consume(x);
}
void covered(struct node *a,struct node *b) {struct zero_owner *x=(void *)a,*y=(void *)b;y->aggregate=x->aggregate;x->aggregate=x->member.key;}
void bad_offset(struct node *a) {struct owner *x=(void *)((char *)a-7);x->aggregate=1;}
void dynamic_offset(struct node *a,word n) {struct owner *x=(void *)((char *)a-n);x->aggregate=1;}
void standalone(struct node *a) {a->key=1;}
void forward(struct owner *a,struct owner *b) {rotate(&a->member,&b->member);}
'''
IMAGE=r'''
typedef unsigned long word;
struct node {struct node *left,*right;word key;};
struct owner {word prefix;struct node member;word aggregate;};
struct zero_owner {struct node member;word aggregate;};
struct bpf_subprog_arg_info {int has_btf_offset;unsigned btf_offset;};
void image(struct owner *a,struct zero_owner *b,struct bpf_subprog_arg_info *c) {}
'''
def main():
 p=argparse.ArgumentParser(__doc__)
 for k in ('plugin','units','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();assert 'ignoring invalid debug info' not in r.stderr,label;return r.stdout
 (a.out/'source.c').write_text(SOURCE)
 run('source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 states={}
 for name,image in [('matching',IMAGE),('older',IMAGE.replace('int has_btf_offset;unsigned btf_offset;','int other;')),('wrong-layout',IMAGE.replace('word prefix;struct node member;word aggregate;','word prefix[2];struct node member;word aggregate;'))]:
  f=a.out/(name+'.c');f.write_text(image);obj=f.with_suffix('.o');run(name+'-image',['clang-18','-target','bpf','-O1','-g','-c',f,'-o',obj])
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(obj.resolve()))
  bc=a.out/(name+'.bc');run(name,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'source.bc','-o',bc],env)
  text=run(name+'-ir',['llvm-dis-18',bc,'-o','-'])
  headers={n:next(l for l in text.splitlines() if l.startswith('define ') and '@'+n+'(' in l) for n in ('rotate','zero','bad_offset','dynamic_offset','standalone','covered')}
  wanted={'matching':{'rotate','zero'},'older':set(),'wrong-layout':{'zero'}}[name]
  for n,h in headers.items():assert ('"ebpfos.container.contract"' in h)==(n in wanted),(name,n,h)
  assert ('!"arg:offset:8"' in text)==(name=='matching')
  assert ('!"arg:offset:0"' in text)==(name!='older')
  # This rule changes descriptions and call obligations, never source addresses.
  run(name+'-instructions',['llvm-diff-18',a.out/'source.bc',bc])
  if name=='matching':
   again=a.out/'twice.bc';run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',bc,'-o',again],env)
   run('repeat-instructions',['llvm-diff-18',bc,again])
  states[name]=dict(contracts=sorted(wanted),source_instructions_preserved=True)
 run('prepare',[a.units.resolve(),'--prepare','--input',a.out/'source.bc','--out',a.out/'prepared'])
 run('extract',[a.units.resolve(),'--input',a.out/'prepared/linked.bc','--out',a.out/'units'])
 import csv
 rows=list(csv.DictReader((a.out/'units/functions-0.tsv').open(),delimiter='\t'))
 root=next(r for r in rows if r['function']=='forward')
 unit=a.out/'units'/(root['id']+'.bc')
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'matching.o').resolve()))
 run('declaration',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',unit,'-o',a.out/'declaration.bc'],env)
 declaration=run('declaration-ir',['llvm-dis-18',a.out/'declaration.bc','-o','-'])
 assert '!"arg:offset:8"' in declaration and '!ebpfos.container.arguments' in declaration
 summary=dict(extracted_declaration_contract=True,images=states,negative_views=['bad_offset','dynamic_offset','standalone'],repeat_verified=True,kvm_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
