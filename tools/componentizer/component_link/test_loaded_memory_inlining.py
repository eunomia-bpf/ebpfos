#!/usr/bin/env python3
"""Retain actual typed operations across memory calls fed by pointer values."""
from pathlib import Path
import argparse,gzip,json,re,subprocess

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['before','after','out']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--before-existing-rule',action='store_true',help='baseline already retains the loaded-storage rule')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv):
  q=subprocess.run(list(map(str,argv)),capture_output=True);commands.append(dict(label=label,argv=list(map(str,argv)),rc=q.returncode));(a.out/(label+'.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode();return q.stdout.decode()
 source='''typedef unsigned int word;
struct cell { word value; };
struct holder { struct cell *first,*second; };
#define T __attribute__((btf_decl_tag("arg:trusted")))
#define N __attribute__((noinline))
N void writer(struct cell *p) { p->value=7; }
N void volatile_writer(struct cell *p) { *(volatile word *)&p->value=9; }
N void atomic_writer(word *p) { __atomic_fetch_add(p,1,__ATOMIC_RELAXED); }
N void byte_writer(void *p) { __builtin_memcpy(p,"abcd",4); }
N word reader(struct cell *p) { return p->value; }
N void nominal_writer(struct cell *p T) { p->value=11; }
__attribute__((weak,noinline)) void weak_writer(struct cell *p) { p->value=13; }
N word recursive_writer(struct cell *p,word n) { if(n)p->value+=recursive_writer(p,n-1);return p->value; }
extern void external_writer(struct cell *p);
extern struct cell *produce(void);
struct incomplete;
union scalar_union { word value; unsigned char bytes[4]; };
N void default_writer(struct cell *p) { p->value=17; }
__attribute__((noinline,btf_decl_tag("context_acquire:p"))) void scoped_writer(struct cell *p) { p->value=47; }
void scoped_loaded(struct holder *h T) { scoped_writer(h->first); }
N void default_scalar(word *p) { *p=19; }
N void default_union(union scalar_union *p) { p->value=23; }
N void default_array(word (*p)[2]) { (*p)[1]=29; }
N void default_void(void *p) { ((struct cell *)p)->value=31; }
N void incomplete_writer(struct incomplete *p) { ((struct cell *)p)->value=37; }
N void nonnull_writer(struct cell *p __attribute__((btf_decl_tag("arg:nonnull")))) { if(p)p->value=41; }
N void tagged_writer(struct cell * __attribute__((btf_type_tag("user"))) p) { p->value=43; }
void default_loaded(struct holder *h T) { default_writer(h->first); }
void scalar_loaded(struct holder *h T) { default_scalar((word *)h->first); }
void union_loaded(struct holder *h T) { default_union((union scalar_union *)h->first); }
void array_loaded(struct holder *h T) { default_array((word (*)[2])h->first); }
void void_loaded(struct holder *h T) { default_void(h->first); }
void incomplete_loaded(struct holder *h T) { incomplete_writer((struct incomplete *)h->first); }
void nonnull_loaded(struct holder *h T) { nonnull_writer(h->first); }
void tagged_loaded(struct holder *h T) { tagged_writer(h->first); }
void loaded(struct holder *h T) { writer(h->first); }
void guarded(struct holder *h T) { struct cell *p=h->first;if(p)writer(p); }
void volatile_loaded(struct holder *h T) { volatile_writer(h->first); }
void atomic_loaded(struct holder *h T) { atomic_writer((word *)h->first); }
void bytes_loaded(struct holder *h T) { byte_writer(h->first); }
word read_loaded(struct holder *h T) { struct cell *p=h->first;return p?reader(p):0; }
void selected(struct holder *h T,word which) { struct cell *p=which?h->first:h->second;if(p)writer(p); }
void returned(void) { struct cell *p=produce();if(p)writer(p); }
void integer_description(unsigned long bits) { writer((struct cell *)bits); }
void plain_holder(struct holder *h) { writer(h->first); }
void nominal_loaded(struct holder *h T) { nominal_writer(h->first); }
void weak_loaded(struct holder *h T) { weak_writer(h->first); }
word recursive_loaded(struct holder *h T,word n) { return recursive_writer(h->first,n); }
void external_loaded(struct holder *h T) { external_writer(h->first); }
void unknown(struct holder *h T) { writer(h->first); }
void malformed(struct holder *h T) { writer(h->first); }
void wide_id(struct holder *h T) { writer(h->first); }
void wrong_offset(struct holder *h T) { writer(h->first); }
void no_description(struct holder *h T) { writer(h->first); }
void (*exported_address)(struct cell *)=writer;
'''
 (a.out/'source.c').write_text(source);run('clang',['clang-18','-O1','-g','-target','bpf','-fno-discard-value-names','-fno-optimize-sibling-calls','-S','-emit-llvm',a.out/'source.c','-o',a.out/'source.ll']);text=(a.out/'source.ll').read_text()
 callees=['writer','volatile_writer','atomic_writer','byte_writer','reader','nominal_writer','weak_writer','recursive_writer','external_writer','nonnull_writer','tagged_writer']
 for n in callees:
  text,count=re.subn(r'((?:define|declare)[^\n]*@'+n+r'\(ptr)',r'\1 "ebpfos.required.memory.extent"="4"',text);assert count==1
 positive={'loaded':'writer','guarded':'writer','volatile_loaded':'volatile_writer','atomic_loaded':'atomic_writer','bytes_loaded':'byte_writer','read_loaded':'reader','selected':'writer','returned':'writer','integer_description':'writer','plain_holder':'writer','default_loaded':'default_writer','scalar_loaded':'default_scalar','union_loaded':'default_union','array_loaded':'default_array'}
 negative={'nominal_loaded':'nominal_writer','weak_loaded':'weak_writer','recursive_loaded':'recursive_writer','external_loaded':'external_writer','unknown':'writer','malformed':'writer','wide_id':'writer','wrong_offset':'writer','no_description':'writer','void_loaded':'default_void','incomplete_loaded':'incomplete_writer','nonnull_loaded':'nonnull_writer','tagged_loaded':'tagged_writer','scoped_loaded':'scoped_writer'}
 def body(s,n):
  m=re.search(r'^define[^\n]*@'+n+r'\([^\n]*\{\n(.*?)^}',s,re.M|re.S);assert m,n;return m[1]
 for n in {**positive,**negative}:
  old=body(text,n);new=old
  if n!='no_description':
   tag={'unknown':900001,'malformed':900002,'wide_id':900003,'wrong_offset':900004}.get(n,900000)
   lines=old.splitlines(True);found=False
   for i,line in enumerate(lines):
    if re.match(r'\s*%\S+ = (?:load ptr|inttoptr|(?:tail )?call ptr)',line):lines[i]=line.rstrip('\n')+', !ebpfos.btf.pointee !'+str(tag)+'\n';found=True
   assert found,n;new=''.join(lines)
  text=text.replace(old,new,1)
 text+='\n!900000=!{i64 1,i64 0}\n!900001=!{i64 0,i64 0}\n!900002=!{i64 1}\n!900003=!{i64 4294967296,i64 0}\n!900004=!{i64 1,!"unknown"}\n'
 text,count=re.subn(r'(^define[^\n]*@writer\([^\n]*)( \{)$',r'\1 !ebpfos.source.write.fields !900010\2',text,flags=re.M);assert count==1
 text+='!900010=!{!900011}\n!900011=!{i64 0,!"cell",!"value",i64 0,i64 4,i64 0,i64 -1}\n'
 # LLVM18's Clang does not retain this spelling on the parameter. Use the
 # pointer annotation emitted by the product DebugTypes builder, and keep
 # the formal variable and callable signature consistent.
 definition=next(l for l in text.splitlines()if l.startswith('define ')and '@tagged_writer('in l);scope=re.search(r'!dbg !(\d+)',definition)[1]
 variable=next(l for l in text.splitlines()if '!DILocalVariable('in l and 'arg: 1,'in l and 'scope: !'+scope+','in l)
 pointer=re.search(r'type: !(\d+)',variable)[1];pointer_node=next(l for l in text.splitlines()if l.startswith('!'+pointer+' = '));pointee=re.search(r'baseType: !(\d+)',pointer_node)[1]
 text=text.replace(variable,re.sub(r'type: !\d+', 'type: !900020',variable),1)
 scope_node=next(l for l in text.splitlines()if l.startswith('!'+scope+' = '));text=text.replace(scope_node,re.sub(r'type: !\d+','type: !900022',scope_node),1)
 text+='!900020=!DIDerivedType(tag: DW_TAG_pointer_type,baseType: !'+pointee+',size: 64,annotations: !900021)\n!900021=!{!900024}\n!900024=!{!"btf_type_tag",!"user"}\n!900022=!DISubroutineType(types: !900023)\n!900023=!{null,!900020}\n'
 (a.out/'input.ll').write_text(text);rows=[]
 for arm,plugin in [('before',a.before),('after',a.after)]:
  output=a.out/(arm+'.ll');run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/'input.ll','-S','-o',output]);result=output.read_text()
  for n,callee in {**positive,**negative}.items():
   inline='@'+callee+'('not in body(result,n);wanted=(arm=='after'or a.before_existing_rule)and n in positive;assert inline==wanted,(arm,n,body(result,n));rows.append(dict(arm=arm,case=n,inlined=inline))
  for callee in callees:
   if callee!='external_writer':run(arm+'-retains-'+callee,['llvm-diff-18',a.out/'input.ll',output,callee])
  for n in ['guarded','read_loaded','selected','returned']:assert 'icmp eq ptr' in body(result,n)
  for n in ['plain_holder','integer_description']:
   definition=next(l for l in result.splitlines()if l.startswith('define ')and '@'+n+'('in l);assert 'nonnull'not in definition and 'trusted'not in definition
  assert 'inttoptr'in body(result,'integer_description')
  assert '@exported_address = 'in result and 'ptr @writer'in result
  if arm=='after':
   for n in ['loaded','guarded','plain_holder','integer_description']:assert '!ebpfos.source.write.function'in body(result,n)
   run('repeat',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',output,'-o',a.out/'repeat.bc']);run('repeat-equal',['llvm-diff-18',output,a.out/'repeat.bc'])
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(dict(paired_cases=len(rows),new_inline_shapes=len(positive),preserved_call_shapes=len(negative),NULL_tests_retained=True,no_pointer_contract_added=True)))
if __name__=='__main__':main()
