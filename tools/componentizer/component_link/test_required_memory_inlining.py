#!/usr/bin/env python3
"""Check ordinary inlining of retained fixed-memory extents into typed callers."""
from pathlib import Path
import argparse,gzip,json,re,subprocess

def main():
 p=argparse.ArgumentParser(__doc__)
 for key in ['before','after','out']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--before-existing-rule',action='store_true',help='baseline already retains the previous memory-call inlining rule')
 p.add_argument('--before-loaded-rule',action='store_true',help='baseline also retains the complete-C-pointee memory rule')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));v=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=v.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(v.stdout+v.stderr));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));v.check_returncode();return v.stdout.decode()
 source='''typedef unsigned int word;
struct cell { word value; };
struct outer { word prefix; struct cell leaf; };
#define T __attribute__((btf_decl_tag("arg:trusted")))
#define U __attribute__((btf_decl_tag("arg:untrusted")))
#define N __attribute__((noinline))
extern struct outer kernel_object __attribute__((section(".ksyms")));
struct outer private_object;
N void writer(struct cell *p) { p->value=7; }
N void volatile_writer(struct cell *p) { *(volatile word *)&p->value=9; }
N void atomic_writer(word *p) { __atomic_fetch_add(p,1,__ATOMIC_RELAXED); }
N void byte_writer(void *p) { __builtin_memcpy(p,"abcd",4); }
N void nominal_writer(struct cell *p T) { p->value=11; }
__attribute__((weak,noinline)) void weak_writer(struct cell *p) { p->value=13; }
N word recursive_writer(struct cell *p,word n) { if(n)p->value+=recursive_writer(p,n-1);return p->value; }
extern void external_writer(struct cell *p);
N word reader(struct cell *p) { return p->value; }
N void zero_writer(struct cell *p) { p->value=17; }
N void invalid_writer(struct cell *p) { p->value=19; }
N void unbounded_writer(struct cell *p) { p->value=23; }
void embedded(struct outer *p T) { writer(&p->leaf); }
void global(void) { writer(&kernel_object.leaf); }
void volatile_case(struct outer *p T) { volatile_writer(&p->leaf); }
void atomic_case(struct outer *p T) { atomic_writer(&p->leaf.value); }
void bytes(struct outer *p T) { byte_writer(&p->leaf); }
void untrusted(struct outer *p U) { writer(&p->leaf); }
void plain(struct outer *p) { writer(&p->leaf); }
void stack(void) { struct cell p;writer(&p);asm volatile(""::"r"(&p):"memory"); }
void private_global(void) { writer(&private_object.leaf); }
void nominal(struct outer *p T) { nominal_writer(&p->leaf); }
void weak(struct outer *p T) { weak_writer(&p->leaf); }
word recursive(struct outer *p T,word n) { return recursive_writer(&p->leaf,n); }
void external(struct outer *p T) { external_writer(&p->leaf); }
word read_case(struct outer *p T) { return reader(&p->leaf); }
void zero_case(struct outer *p T) { zero_writer(&p->leaf); }
void invalid_case(struct outer *p T) { invalid_writer(&p->leaf); }
void unbounded_case(struct outer *p T) { unbounded_writer(&p->leaf); }
void (*exported_address)(struct cell *)=writer;
'''
 (a.out/'source.c').write_text(source)
 run('compile',['clang-18','-O1','-g','-target','bpf','-fno-discard-value-names','-fno-optimize-sibling-calls','-S','-emit-llvm',a.out/'source.c','-o',a.out/'source.ll'])
 text=(a.out/'source.ll').read_text();extents={'writer':'record','volatile_writer':'record','atomic_writer':'scalar','byte_writer':'byte','nominal_writer':'record','weak_writer':'record','recursive_writer':'record','external_writer':'record','reader':'record','zero_writer':'record','invalid_writer':'record'}
 for name,kind in extents.items():
  pattern=r'((?:define|declare)[^\n]*@'+name+r'\(ptr)([^,\)]*)'
  text,n=re.subn(pattern,lambda m:m[1]+' "ebpfos.required.memory.extent"="'+({'zero_writer':'0','invalid_writer':'invalid'}.get(name,'4'))+'"'+m[2],text);assert n==1,(name,n)
 # Use the metadata shape retained by source-write analysis. Inlining must
 # carry all existing declarations; this fixture grants no kernel permission.
 text,n=re.subn(r'(^define[^\n]*@writer\([^\n]*)( \{)$',r'\1 !ebpfos.source.write.fields !999990 !ebpfos.source.write.ranges !999991 !ebpfos.source.write.globals !999992 !ebpfos.source.write.bitfields !999993\2',text,flags=re.M);assert n==1
 text+='\n!999990=!{!999994}\n!999991=!{!"range witness"}\n!999992=!{!"global witness"}\n!999993=!{!"bit witness"}\n!999994=!{i64 0,!"cell",!"value",i64 0,i64 4,i64 0,i64 -1}\n'
 (a.out/'input.ll').write_text(text);rows=[]
 def body(text,name):
  m=re.search(r'^define[^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',text,re.M|re.S);assert m,name;return m[1]
 positive={'embedded':'writer','global':'writer','volatile_case':'volatile_writer','atomic_case':'atomic_writer','bytes':'byte_writer','untrusted':'writer','read_case':'reader','unbounded_case':'unbounded_writer'}
 negative={'plain':'writer','stack':'writer','private_global':'writer','nominal':'nominal_writer','weak':'weak_writer','recursive':'recursive_writer','external':'external_writer','zero_case':'zero_writer','invalid_case':'invalid_writer'}
 for arm,plugin in [('before',a.before),('after',a.after)]:
  output=a.out/(arm+'.ll');run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/'input.ll','-S','-o',output]);result=output.read_text()
  for name,callee in {**positive,**negative}.items():
   wanted=name in positive and (arm=='after' or (a.before_existing_rule and (a.before_loaded_rule or name!='unbounded_case')));inline='@'+callee+'('not in body(result,name);assert inline==wanted,(arm,name,body(result,name));rows.append(dict(arm=arm,case=name,inlined=inline,kvm_admission_claim=False))
  for callee in extents:
   if callee!='external_writer':run(arm+'-preserves-'+callee,['llvm-diff-18',a.out/'input.ll',output,callee])
  assert '@exported_address = ' in result and 'ptr @writer' in result
  if arm=='after':
   for name in ['embedded','global','untrusted']:assert '!ebpfos.source.write.function' in body(result,name)
   for witness in ['range witness','global witness','bit witness']:assert witness in result
   run('idempotent',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',output,'-o',a.out/'repeat.bc']);run('repeat-body',['llvm-diff-18',output,a.out/'repeat.bc'])
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(dict(paired_cases=len(rows),inlined_cases=len(positive),preserved_calls=len(negative),source_exports_preserved=True,write_declarations_retained=True,idempotent=True)))
if __name__=='__main__':main()
