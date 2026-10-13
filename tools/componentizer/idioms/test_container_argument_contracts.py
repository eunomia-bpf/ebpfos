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
void prefix_write(struct node *a) {
 struct owner *x=(void *)((char *)a-8);x->prefix=1;x->aggregate=2;
}
__attribute__((noinline)) void zero(struct node *a,struct node *b) {
 struct zero_owner *x=(void *)a,*y=(void *)b;y->aggregate=x->aggregate;x->aggregate=x->member.key;consume(x);
}
void covered(struct node *a,struct node *b) {struct zero_owner *x=(void *)a,*y=(void *)b;y->aggregate=x->aggregate;x->aggregate=x->member.key;}
void bad_offset(struct node *a) {struct owner *x=(void *)((char *)a-7);x->aggregate=1;}
void dynamic_offset(struct node *a,word n) {struct owner *x=(void *)((char *)a-n);x->aggregate=1;}
void standalone(struct node *a) {a->key=1;}
void forward(struct owner *a,struct owner *b) {rotate(&a->member,&b->member);}
__attribute__((noinline)) word read_parent(struct node *a,word *output) {
 struct owner *x=(void *)((char *)a-8);word value=x->prefix+x->aggregate;
 *output=value;return value+x->member.key;
}
word read_through_call(struct node *a,word *output) {return read_parent(a,output);}
word forward_read(struct owner *a,word *output) {return read_parent(&a->member,output);}
void mixed(struct node *a,struct node *b) {
 struct zero_owner *x=(void *)a,*y=(void *)b;y->aggregate=x->aggregate;consume(y);
}
word read_unknown(struct node *a) {struct zero_owner *x=(void *)a;consume(x);return x->aggregate;}
struct owner *escape_parent(struct node *a) {struct owner *x=(void *)((char *)a-8);return x;}
word *read_return_member(struct node *a) {
 struct owner *x=(void *)((char *)a-8);return x->prefix&1 ? &x->aggregate : &x->prefix;
}
word *read_return_unknown(struct node *a) {
 struct zero_owner *x=(void *)a;consume(x);return x->aggregate ? &x->aggregate : &x->member.key;
}
void late_region(struct node *a) {struct zero_owner *x=(void *)a;x->aggregate=x->member.key;}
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
 p.add_argument('--field-tool',type=Path)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();assert 'ignoring invalid debug info' not in r.stderr,label;return r.stdout
 (a.out/'source.c').write_text(SOURCE)
 run('source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 states={}
 for name,image in [('matching',IMAGE),('anonymous',IMAGE.replace('unsigned btf_offset;','union {unsigned btf_offset;unsigned scalar_max;};')),('named',IMAGE.replace('unsigned btf_offset;','union {unsigned btf_offset;unsigned scalar_max;} hidden;')),('older',IMAGE.replace('int has_btf_offset;unsigned btf_offset;','int other;')),('wrong-layout',IMAGE.replace('word prefix;struct node member;word aggregate;','word prefix[2];struct node member;word aggregate;'))]:
  f=a.out/(name+'.c');f.write_text(image);obj=f.with_suffix('.o');run(name+'-image',['clang-18','-target','bpf','-O1','-g','-c',f,'-o',obj])
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(obj.resolve()))
  bc=a.out/(name+'.bc');run(name,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'source.bc','-o',bc],env)
  text=run(name+'-ir',['llvm-dis-18',bc,'-o','-'])
  original=('rotate','prefix_write','zero','bad_offset','dynamic_offset','standalone','covered')
  readers=('read_parent','read_through_call','mixed','read_unknown','escape_parent','read_return_member','read_return_unknown')
  headers={n:next(l for l in text.splitlines() if l.startswith('define ') and '@'+n+'(' in l) for n in original+readers}
  supported=name not in ('older','named')
  wanted={'matching':{'rotate','prefix_write','zero','mixed','read_unknown','escape_parent','read_return_unknown'},'anonymous':{'rotate','prefix_write','zero','mixed','read_unknown','escape_parent','read_return_unknown'},'named':set(),'older':set(),'wrong-layout':{'zero','mixed','read_unknown','read_return_unknown'}}[name]
  for n,h in headers.items():assert ('"ebpfos.container.contract"' in h)==(n in wanted),(name,n,h)
  if supported:
   parameters=headers['mixed'].split('@mixed(',1)[1].split(')',1)[0].split(',')
   assert 'ebpfos.container.contract' not in parameters[0] and 'ebpfos.container.contract' in parameters[1]
  assert ('!"arg:offset:8"' in text)==(name in ('matching','anonymous'))
  assert ('!"arg:offset:0"' in text)==supported
  # This rule changes descriptions and call obligations, never source addresses.
  run(name+'-instructions',['llvm-diff-18',a.out/'source.bc',bc,*original])
  if name=='matching':
   again=a.out/'twice.bc';run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',bc,'-o',again],env)
   run('repeat-instructions',['llvm-diff-18',bc,again])
  states[name]=dict(contracts=sorted(wanted),original_source_instructions_preserved=True)
 run('prepare',[a.units.resolve(),'--prepare','--input',a.out/'source.bc','--out',a.out/'prepared'])
 # A prepared enclosing view is not a proof that its stronger nominal
 # precondition is still needed after instruction lowering/inlining.
 prepared=run('prepared-ir',['llvm-dis-18',a.out/'prepared/linked.bc','-o','-'])
 zero=next(l for l in prepared.splitlines() if l.startswith('define ') and '@zero(' in l)
 view=re.search(r'!ebpfos.container.arguments (!\d+)',zero).group(1)
 first=re.search(r'^'+re.escape(view)+r' = !\{(!\d+)',prepared,re.M).group(1)
 fresh=max(map(int,re.findall(r'^!(\d+) =',prepared,re.M)))+1
 late=next(l for l in prepared.splitlines() if l.startswith('define ') and '@late_region(' in l)
 revised=prepared.replace(late,late[:-1]+' !ebpfos.container.arguments !'+str(fresh)+' {')+'\n!'+str(fresh)+' = !{'+first+'}\n'
 (a.out/'late-view.ll').write_text(revised)
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'matching.o').resolve()))
 run('late-view',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'late-view.ll','-o',a.out/'late-view.bc'],env)
 late=run('late-view-ir',['llvm-dis-18',a.out/'late-view.bc','-o','-'])
 header=next(l for l in late.splitlines() if l.startswith('define ') and '@late_region(' in l)
 assert 'ebpfos.container.contract' not in header and 'ebpfos.enclosing.writer.extent' in header,header
 header=next(l for l in late.splitlines() if l.startswith('define ') and '@zero(' in l)
 assert 'ebpfos.container.contract' in header,header
 run('extract',[a.units.resolve(),'--input',a.out/'prepared/linked.bc','--out',a.out/'units'])
 import csv
 rows=list(csv.DictReader((a.out/'units/functions-0.tsv').open(),delimiter='\t'))
 root=next(r for r in rows if r['function']=='forward')
 unit=a.out/'units'/(root['id']+'.bc')
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'matching.o').resolve()))
 run('declaration',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',unit,'-o',a.out/'declaration.bc'],env)
 declaration=run('declaration-ir',['llvm-dis-18',a.out/'declaration.bc','-o','-'])
 assert '!"arg:offset:8"' in declaration and '!ebpfos.container.arguments' in declaration
 reader=next(r for r in rows if r['function']=='forward_read')
 run('reader-declaration',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'units'/(reader['id']+'.bc'),'-o',a.out/'reader-declaration.bc'],env)
 declaration=run('reader-declaration-ir',['llvm-dis-18',a.out/'reader-declaration.bc','-o','-'])
 header=next(l for l in declaration.splitlines() if l.startswith('declare ') and '@read_parent(' in l)
 assert 'ebpfos.read.graph' in header and 'ebpfos.container.contract' not in header,header
 if a.field_tool:
  import csv
  for label,image,accepted in [('container-fields','matching.o',True),('changed-container-fields','wrong-layout.o',False)]:
   run(label,[a.field_tool.resolve(),'--input',a.out/'prepared/linked.bc','--btf',a.out/image,
       '--table',a.out/(label+'-scalar.tsv'),'--report',a.out/(label+'-sites.tsv'),
       '--load-table',a.out/(label+'-load.tsv')])
   rows=list(csv.DictReader((a.out/(label+'-sites.tsv')).open(),delimiter='\t'))
   rotate=[r for r in rows if r['function']=='rotate']
   if accepted:
    assert len(rotate)==2 and all(r['type']=='owner' and r['offset']=='32' and r['status']=='field' for r in rotate),rotate
    assert {r['argument'] for r in rotate}=={'0','1'},rotate
    prefix=[r for r in rows if r['function']=='prefix_write']
    assert len(prefix)==2 and {r['offset'] for r in prefix}=={'0','32'} and all(r['type']=='owner' and r['status']=='field' for r in prefix),prefix
   else:assert rotate and all(r['status']=='unresolved' for r in rotate),rotate
   assert all(r['status']=='unresolved' for r in rows if r['function'] in ('bad_offset','dynamic_offset')),rows
  # A stale or forged member displacement must not name the enclosing field.
  invalid=prepared
  for entry in re.findall(r'^!\d+ = !\{i64 \d+, !\d+, i64 8\}$',prepared,re.M):
   invalid=invalid.replace(entry,entry.replace('i64 8','i64 7'))
  assert invalid!=prepared
  (a.out/'changed-container-source.ll').write_text(invalid)
  run('changed-container-source',[a.field_tool.resolve(),'--input',a.out/'changed-container-source.ll',
      '--btf',a.out/'matching.o','--table',a.out/'changed-container-source-scalar.tsv',
      '--report',a.out/'changed-container-source-sites.tsv','--load-table',a.out/'changed-container-source-load.tsv'])
  rows=list(csv.DictReader((a.out/'changed-container-source-sites.tsv').open(),delimiter='\t'))
  assert all(r['status']=='unresolved' for r in rows if r['function']=='rotate'),rows
 summary=dict(late_writer_region_rechecked=True,late_unknown_call_retains_contract=True,extracted_declaration_contract=True,extracted_reader_profile=True,images=states,closed_readers=['read_parent','read_through_call','mixed:arg0','read_return_member'],retained_obligations=['mixed:arg1','read_unknown','escape_parent','read_return_unknown'],negative_views=['bad_offset','dynamic_offset','standalone'],repeat_verified=True,kvm_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
