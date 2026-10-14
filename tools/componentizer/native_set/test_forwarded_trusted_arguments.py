#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Actual native-import and compiled-global BTF contract controls."""
from pathlib import Path
import argparse,os,subprocess,json,struct,sys,re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_abi_frame_types import btf_types
NATIVE=r'''
struct item { long value; struct item *next; };
struct enclosing { struct item first; long tail; };
struct nested { struct enclosing first; long extra; };
struct displaced { long prefix; struct item item; };
struct shifted { long prefix; struct displaced inner; };
union ambiguous { struct item item; long words[2]; };
__attribute__((btf_decl_tag("bpf_kfunc"))) long consume(struct item *p) { return p->value; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long optional(struct item *p__nullable) { return p__nullable ? p__nullable->value : 0; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long probe(struct item *p __attribute__((btf_decl_tag("arg:untrusted")))) { return p->value; }
__attribute__((btf_decl_tag("bpf_kfunc"),btf_decl_tag("context_release:source_lock"))) long contextual_consume(struct item *p) { return p->value; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long enclosing_consume(struct enclosing *p) { return p->tail; }
long nested_type(struct nested *p) { return p->extra; }
long displaced_type(struct displaced *p) { return p->prefix; }
long shifted_type(struct shifted *p) { return p->prefix; }
long displaced_rcu(struct displaced __attribute__((btf_type_tag("rcu"))) *p) { return p->prefix; }
long displaced_percpu(struct displaced __attribute__((btf_type_tag("percpu"))) *p) { return p->prefix; }
'''
SOURCE=r'''
struct item { long value; struct item *next; };
struct enclosing { struct item first; long tail; };
struct nested { struct enclosing first; long extra; };
struct displaced { long prefix; struct item item; };
struct shifted { long prefix; struct displaced inner; };
union ambiguous { struct item item; long words[2]; };
extern long consume(struct item *p);
extern long probe(struct item *p);
extern long optional(struct item *p);
extern long contextual_consume(struct item *p);
extern long enclosing_consume(struct enclosing *p);
long member_and_enclosing(struct enclosing *p) { return contextual_consume(&p->first)+enclosing_consume(p); }
long member_only(struct enclosing *p) { return consume(&p->first); }
long nested_member(struct nested *p) { return consume(&p->first.first); }
long displaced_member(struct displaced *p) { return consume(&p->item); }
long shifted_member(struct shifted *p) { return consume(&p->inner.item); }
long displaced_bad_offset(struct displaced *p) { return consume((struct item *)((char *)p+1)); }
long displaced_past(struct displaced *p) { return consume(&p->item+1); }
long displaced_dynamic(struct displaced *p,long n) { return consume((struct item *)((char *)p+n)); }
long displaced_negative(struct displaced *p) { return consume((struct item *)((char *)p-8)); }
long displaced_conditional(struct displaced *p,int flag) { return flag ? consume(&p->item) : 3; }
long union_member(union ambiguous *p) { return consume(&p->item); }
long read_then_conditional(struct item *p,int flag) { long value=*(volatile long *)&p->value; return value+(flag ? consume(p) : 3); }
long enclosing_read_then_conditional(struct enclosing *p,int flag) { long value=*(volatile long *)&p->tail; return value+(flag ? consume(&p->first) : 3); }
long checked_nonnull(struct item *p,int flag) __attribute__((nonnull(1)));
long checked_nonnull(struct item *p,int flag) { return flag ? consume(p) : 3; }
long guarded_read_conditional(struct item *p,int flag) { return p ? (flag ? consume(p) : p->value) : 3; }
long conditional_read(struct item *p,int flag) { return flag ? p->value+consume(p) : 3; }
long conditional_explicit(struct item *p __attribute__((btf_decl_tag("arg:untrusted")))) { return p ? consume(p) : 3; }
long contextual(struct item *p) { return p ? contextual_consume(p) : 7; }
__attribute__((noinline)) long outer(struct item *p) { return inner(p); }
__attribute__((noinline)) long inner(struct item *p) { return consume(p); }
long direct(struct item *p) { return consume(p); }
long load_field(struct item *p) { return consume(p->next); }
long conditional(struct item *p) { return p ? consume(p) : 3; }
__attribute__((noinline)) long nullable_outer(struct item *p) { return nullable_inner(p); }
__attribute__((noinline)) long nullable_inner(struct item *p) { return p ? consume(p) : 5; }
long choose_nullable(struct item *p,int flag) { return nullable_inner(flag ? p : (struct item *)0); }
long flag_only(struct item *p,int flag) { return flag ? consume(p) : 3; }
long guard_too_late(struct item *p) { long value=consume(p); return p ? value : 3; }
long guarded_reload(struct item *p) { return p ? consume(p->next) : 3; }
long guarded_escape(struct item *p,struct item **out) { *out=p; return p ? consume(p) : 3; }
long selected(struct item *p,struct item *q,int which) { return consume(which ? p : q); }
long explicit(struct item *p __attribute__((btf_decl_tag("arg:untrusted")))) { return consume(p); }
long readonly(struct item *p) { return probe(p); }
long optional_forward(struct item *p) { return optional(p); }
long integer(unsigned long p) { return consume((struct item *)p); }
long interior(struct item *p) { return consume(p+1); }
long wrong_type(long *p) { return consume((struct item *)p); }
'''.replace('__attribute__((noinline)) long outer','long inner(struct item *p);\n__attribute__((noinline)) long outer').replace('__attribute__((noinline)) long nullable_outer','long nullable_inner(struct item *p);\n__attribute__((noinline)) long nullable_outer')
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);(a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands));r.check_returncode();return r.stdout
 for name,source in [('native',NATIVE),('source',SOURCE)]:
  (a.out/(name+'.c')).write_text(source);run(name+'-cc',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',a.out/(name+'.c'),'-o',a.out/(name+'.bc')])
 run('native-object',['llc-18','-mtriple=bpf','-filetype=obj',a.out/'native.bc','-o',a.out/'native.o'])
 (a.out/'native.def').write_text('NATIVE_FUNCTION(consume, consume, KF_DESTRUCTIVE)\nNATIVE_FUNCTION(probe, probe, 0)\nNATIVE_FUNCTION(optional, optional, 0)\nNATIVE_FUNCTION(contextual_consume, contextual_consume, 0)\nNATIVE_FUNCTION(enclosing_consume, enclosing_consume, 0)\nNATIVE_ARG(probe, 0, "arg:untrusted")\n')
 env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'native.o').resolve()),'EBPFOS_NATIVE_SET':str((a.out/'native.def').resolve())}
 plugin='-load-pass-plugin='+str(a.plugin.resolve())
 run('imports',['opt-18',plugin,'-passes=ebpfos-native-set,verify',a.out/'source.bc','-o',a.out/'imports.bc'],env)
 before=run('before',['llvm-dis-18',a.out/'imports.bc','-o','-'])
 run('types',['opt-18',plugin,'-passes=ebpfos-btf-object-types,verify',a.out/'imports.bc','-o',a.out/'types.bc'],env)
 after=run('after',['llvm-dis-18',a.out/'types.bc','-o','-'])
 run('object',['llc-18','-mtriple=bpf','-filetype=obj',a.out/'types.bc','-o',a.out/'program.o'])
 types=btf_types(a.out/'program.o');names={i:x['name'] for i,x in types.items() if x['kind']==12};tags={(names.get(x['target']),x['name'],struct.unpack('<i',x['payload'])[0]) for x in types.values() if x['kind']==17}
 positive={'direct','inner','outer','conditional','nullable_inner','nullable_outer','guard_too_late','contextual','member_and_enclosing','member_only','nested_member','read_then_conditional','enclosing_read_then_conditional','checked_nonnull','displaced_member','shifted_member'};negative={'load_field','selected','explicit','readonly','integer','interior','wrong_type','optional_forward','flag_only','guarded_reload','guarded_escape','conditional_explicit','choose_nullable','displaced_bad_offset','displaced_past','displaced_dynamic','displaced_negative','displaced_conditional','union_member','guarded_read_conditional','conditional_read'}
 for name in positive|negative:assert ((name,'arg:trusted',0) in tags)==(name in positive),(name,tags)
 nullable={'conditional','nullable_inner','nullable_outer','contextual'}
 for name in positive|negative:assert ((name,'arg:nullable',0) in tags)==(name in nullable),(name,tags)
 assert ('explicit','arg:untrusted',0) in tags
 assert 'context_release:source_lock' in before and 'context_release:source_lock' in after
 selected_body=re.search(r'^define[^\n]*@choose_nullable\([^\n]*\{\n(.*?)^}',after,re.M|re.S)[1]
 assert 'nullable.pointer.slot' in selected_body and 'store volatile ptr null' in selected_body
 assert 'load volatile ptr' in selected_body and 'freeze i1' in selected_body
 # The rule emits debug contracts; source instructions and operands survive.
 for name in positive:
  def body(s):return re.search(r'^define[^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',s,re.M|re.S)[1]
  def normalize(s,module):
   attributes=dict(re.findall(r'^attributes #(\d+) = (.*)$',module,re.M))
   s=re.sub(r'#(\d+)',lambda m:attributes[m[1]],s)
   s=re.sub(r', !ebpfos\.btf\.(pointee|access) !\d+','',s)
   return re.sub(r'!\d+','!slot',s)
  assert normalize(body(before),before)==normalize(body(after),after),name
 opaque='struct item; extern long consume(struct item *); long opaque_forward(struct item *p){return consume(p);}'
 (a.out/'opaque.c').write_text(opaque)
 run('opaque-cc',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',a.out/'opaque.c','-o',a.out/'opaque.bc'])
 run('opaque-import',['opt-18',plugin,'-passes=ebpfos-native-set,verify',a.out/'opaque.bc','-o',a.out/'opaque-import.bc'],env)
 run('opaque-types',['opt-18',plugin,'-passes=ebpfos-btf-object-types,verify',a.out/'opaque-import.bc','-o',a.out/'opaque-types.bc'],env)
 run('opaque-object',['llc-18','-mtriple=bpf','-filetype=obj',a.out/'opaque-types.bc','-o',a.out/'opaque.o'])
 emitted=btf_types(a.out/'opaque.o');fid=next(i for i,t in emitted.items() if t['kind']==12 and t['name']=='opaque_forward')
 assert any(t['kind']==17 and t['target']==fid and t['name']=='arg:trusted' for t in emitted.values())
 proto=emitted[emitted[fid]['target']];argument=struct.unpack('<II',proto['payload'])[1]
 pointer=emitted[argument];record=emitted[pointer['target']]
 assert record['kind']==4 and record['name']=='item' and record['target']==16,record
 print(json.dumps(dict(controls=len(positive|negative)+1,trusted=len(positive)+1,forwarder_bodies_unchanged=True,opaque_record_completed=True)))
if __name__=='__main__':main()
