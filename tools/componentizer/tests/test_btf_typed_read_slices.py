#!/usr/bin/env python3
"""Typed parent loads retain capability; closed scalar readers acquire none."""
import argparse,json,os,re,subprocess
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
struct parent { struct node *child; word value; };
#define TRUST __attribute__((btf_decl_tag("arg:trusted")))
#define OPTIONAL TRUST __attribute__((btf_decl_tag("arg:nullable")))
word read_child(struct parent *p OPTIONAL,word n) { p->value=n; return p->child->value; }
word source_guard(struct parent *p OPTIONAL,word n) { if(!p)return 1;p->value=n;struct node*q=p->child;return q ? q->value : 2; }
word volatile_child(struct parent *p TRUST,word n) { p->value=n;return *(volatile word*)&p->child->value; }
word offset_child(struct parent *p TRUST,word n) { p->value=n;return *(word*)((char*)p->child+24); }
word untrusted_child(struct parent *p __attribute__((btf_decl_tag("arg:untrusted"))),word n) { p->value=n;return p->child->value; }
void write_child(struct parent *p TRUST,word n) { p->child->value=n; }
struct node *saved;
word escape_child(struct parent *p TRUST) { struct node *q=p->child;saved=q;return q->value; }
struct node *return_child(struct parent *p TRUST) { return p->child; }
extern word consume(struct node*);
word call_child(struct parent *p TRUST) { return p->child->value+consume(p->child); }
word mixed_child(struct parent *p TRUST,word n) { p->value=n;struct node*q=p->child;word x=*(word*)((char*)q+24);return x+consume(q); }
word mixed_volatile(struct parent *p TRUST) { struct node*q=p->child;word x=*(volatile word*)((char*)q+24);return x+consume(q); }
word mixed_write(struct parent *p TRUST,word n) { struct node*q=p->child;word x=*(word*)((char*)q+24);q->value=n;return x; }
word address_bits(struct parent *p TRUST) { word x=*(word*)((char*)p->child+24);return *(word*)x; }
word atomic_outside(struct parent *p TRUST) { return __atomic_load_n((word*)((char*)p->child+24),__ATOMIC_RELAXED); }
word atomic_child(struct parent *p TRUST) { return __atomic_load_n(&p->child->value,__ATOMIC_RELAXED); }
word owner_tag(struct parent *p __attribute__((btf_decl_tag("owner")))) { return p->child->value; }
word offset_contract(struct parent *p TRUST __attribute__((btf_decl_tag("arg:offset:8")))) { return p->child->value; }
struct qualified { struct node __attribute__((btf_type_tag("user"))) *child;word value; };
word user_child(struct qualified *p TRUST,word n) {p->value=n;return p->child->value;}
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--baseline-plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));p=subprocess.run(args,capture_output=True,text=True);(a.out/(label+'.log')).write_text(p.stdout+p.stderr);commands.append(dict(label=label,argv=args,rc=p.returncode));(a.out/'commands.json').write_text(json.dumps(commands));p.check_returncode();return p.stdout
 (a.out/'source.c').write_text(SOURCE);run('source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 source=run('source-ir',['llvm-dis-18',a.out/'source.bc','-o','-']);source,n=re.subn(r'(^define[^\n]+\(ptr)( )',r'\1 "ebpfos.typed.object"\2',source,flags=re.M);assert n==18,n;(a.out/'marked.ll').write_text(source)
 positive={'offset_child','mixed_child','mixed_volatile','mixed_write','address_bits'};negative={'atomic_outside'}| {'read_child','source_guard','volatile_child','untrusted_child','write_child','escape_child','return_child','call_child','atomic_child','owner_tag','offset_contract','user_child'}
 def bodies(s):return dict(re.findall(r'^define[^\n]*@([^ (]+)[^\n]*\{\n(.*?)^}',s,re.M|re.S))
 original=bodies(source)
 for arm,plugin in [('baseline',a.baseline_plugin),('candidate',a.plugin)]:
  output=a.out/(arm+'.bc');run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',a.out/'marked.ll','-o',output]);text=run(arm+'-ir',['llvm-dis-18',output,'-o','-']);changed=bodies(text)
  for name in positive|negative:
   if arm=='candidate' or name!='offset_child':
    assert ('@__ebpfos_read_'in changed[name])==(arm=='candidate'and name in positive),(arm,name)
   assert len(re.findall(r'\bstore\b',original[name]))==len(re.findall(r'\bstore\b',changed[name])),(arm,name,'stores')
   assert len(re.findall(r'\bbr\b',original[name]))==len(re.findall(r'\bbr\b',changed[name])),(arm,name,'branches')
   assert len(re.findall(r'load (?:volatile )?ptr',original[name]))==len(re.findall(r'load (?:volatile )?ptr',changed[name])),(arm,name,'typed field load')
  if arm=='candidate':
   assert re.search(r'load volatile i64',changed['volatile_child']),'direct volatile read retained'
   assert 'call i64 @consume' in changed['mixed_child'] and 'store i64' in changed['mixed_write']
   assert 'load volatile i64' in changed['__ebpfos_read_64_a8_volatile']
   assert 'arg:trusted'in text and 'arg:offset:8'in text
   run('repeat',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',output,'-o',a.out/'repeat.bc']);assert output.read_bytes()==(a.out/'repeat.bc').read_bytes()
  emitted=a.out/(arm+'-emitted.bc');run(arm+'-emit',['opt-18','-passes=internalize,globaldce','-internalize-public-api-list=offset_child',output,'-o',emitted])
  run(arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',emitted,'-o',a.out/(arm+'.o')])
 print(json.dumps(dict(controls=18,positive=5,negative=13,typed_field_loads_stores_and_source_branches_preserved=True,idempotent=True)))
if __name__=='__main__':main()
