#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Actual native-import and compiled-global BTF contract controls."""
from pathlib import Path
import argparse,os,subprocess,json,struct,sys,re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
NATIVE=r'''
struct item { long value; struct item *next; };
struct scalar { long value; };
struct scalar_union { long prefix; union { struct scalar record; long bits; } storage; };
typedef struct scalar_union scalar_union_t;
struct pointer_union { union { struct item record; long words[2]; } storage; };
struct scalar_pointer_union { union { struct scalar record; struct item *pointer; } storage; };
long const_item_type(const struct item *p) { return p->value; }
long scalar_union_type(struct scalar_union *p) { return p->prefix; }
long scalar_union_alias_type(scalar_union_t *p) { return p->prefix; }
long pointer_union_type(struct pointer_union *p) { return p->storage.words[0]; }
long scalar_pointer_union_type(struct scalar_pointer_union *p) { return p->storage.record.value; }
struct enclosing { struct item first; long tail; };
struct nested { struct enclosing first; long extra; };
struct displaced { long prefix; struct item item; };
struct shifted { long prefix; struct displaced inner; };
union ambiguous { struct item item; long words[2]; };
__attribute__((btf_decl_tag("bpf_kfunc"))) long scalar_consume(struct scalar *p) { return p->value; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long consume(struct item *p) { return p->value; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long optional(struct item *p__nullable) { return p__nullable ? p__nullable->value : 0; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long probe(struct item *p __attribute__((btf_decl_tag("arg:untrusted")))) { return p->value; }
__attribute__((btf_decl_tag("bpf_kfunc"),btf_decl_tag("context_release:source_lock"))) long contextual_consume(struct item *p) { return p->value; }
__attribute__((btf_decl_tag("bpf_kfunc"),btf_decl_tag("context_try_acquire:1:lock"))) long try_contextual_consume(struct item *p,long *lock) { *lock=1;return p->value; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long void_input(struct item *p,void *address) { return p->value+(address!=0); }
__attribute__((btf_decl_tag("bpf_kfunc"))) long user_void_input(struct item *p,void __attribute__((btf_type_tag("user"))) *address) { return p->value+(address!=0); }
__attribute__((btf_decl_tag("bpf_kfunc"))) long enclosing_consume(struct enclosing *p) { return p->tail; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long mixed_scalar(struct item *p,long n __attribute__((btf_decl_tag("arg:max:7")))) { return p->value+n; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long mixed_address(struct item *p,void *address __attribute__((btf_decl_tag("arg:address")))) { return p->value+(address!=0); }
__attribute__((btf_decl_tag("bpf_kfunc"))) long mixed_same(struct item *p __attribute__((btf_decl_tag("arg:untrusted"))),long n __attribute__((btf_decl_tag("arg:max:7")))) { return p->value+n; }
__attribute__((btf_decl_tag("bpf_kfunc"),btf_decl_tag("unknown_protocol"))) long mixed_protocol(struct item *p,long n __attribute__((btf_decl_tag("arg:max:7")))) { return p->value+n; }
long nested_type(struct nested *p) { return p->extra; }
long displaced_type(struct displaced *p) { return p->prefix; }
long shifted_type(struct shifted *p) { return p->prefix; }
long displaced_rcu(struct displaced __attribute__((btf_type_tag("rcu"))) *p) { return p->prefix; }
long displaced_percpu(struct displaced __attribute__((btf_type_tag("percpu"))) *p) { return p->prefix; }
'''
SOURCE=r'''
struct item { long value; struct item *next; };
struct scalar { long value; };
struct scalar_union { long prefix; union { struct scalar record; long bits; } storage; };
typedef struct scalar_union scalar_union_t;
struct pointer_union { union { struct item record; long words[2]; } storage; };
struct scalar_pointer_union { union { struct scalar record; struct item *pointer; } storage; };
struct enclosing { struct item first; long tail; };
struct nested { struct enclosing first; long extra; };
struct displaced { long prefix; struct item item; };
struct shifted { long prefix; struct displaced inner; };
union ambiguous { struct item item; long words[2]; };
extern long consume(struct item *p);
extern long scalar_consume(struct scalar *p);
long scalar_union_forward(struct scalar_union *p) { return scalar_consume(&p->storage.record); }
long scalar_union_alias_forward(scalar_union_t *p) { return scalar_consume(&p->storage.record); }
long scalar_union_conditional(struct scalar_union *p,int flag) { return flag ? scalar_consume(&p->storage.record) : 3; }
long scalar_union_bad_offset(struct scalar_union *p) { return scalar_consume((struct scalar *)((char *)p+1)); }
long pointer_union_forward(struct pointer_union *p) { return consume(&p->storage.record); }
long scalar_pointer_union_forward(struct scalar_pointer_union *p) { return scalar_consume(&p->storage.record); }
__attribute__((noinline,visibility("hidden"))) long source_closed(struct item *p,int flag) { return flag ? consume(p) : 3; }
__attribute__((noinline,visibility("hidden"))) long scalar_closed(struct scalar *p,int flag) { return flag ? scalar_consume(p) : 3; }
long source_guarded_caller(struct item *p,int flag) { return p ? source_closed(p,flag) : 0; }
long scalar_guarded_caller(struct scalar *p,int flag) { return p ? scalar_closed(p,flag) : 0; }
extern long probe(struct item *p);
extern long optional(struct item *p);
extern long contextual_consume(struct item *p);
extern long try_contextual_consume(struct item *p,long *lock);
extern long void_input(struct item *p,void *address);
extern long user_void_input(struct item *p,void __attribute__((btf_type_tag("user"))) *address);
extern long enclosing_consume(struct enclosing *p);
extern long mixed_scalar(struct item *p,long n);
extern long mixed_address(struct item *p,void *address);
extern long mixed_same(struct item *p,long n);
extern long mixed_protocol(struct item *p,long n);
long mixed_scalar_forward(struct item *p,long n) { return mixed_scalar(p,n); }
long mixed_address_forward(struct item *p,void *address __attribute__((btf_decl_tag("arg:address")))) { return mixed_address(p,address); }
long mixed_same_forward(struct item *p,long n) { return mixed_same(p,n); }
long mixed_protocol_forward(struct item *p,long n) { return mixed_protocol(p,n); }
long mixed_explicit_forward(struct item *p __attribute__((btf_decl_tag("arg:untrusted"))),long n) { return mixed_scalar(p,n); }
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
extern long opaque_scalar(void);
long late_write_conditional(struct item *p,int flag) { long before=opaque_scalar(); *(volatile long *)&p->value+=before; return before+(flag ? consume(p) : 3); }
long enclosing_read_then_conditional(struct enclosing *p,int flag) { long value=*(volatile long *)&p->tail; return value+(flag ? consume(&p->first) : 3); }
long optimization_nonnull(struct item *p,int flag) __attribute__((nonnull(1)));
long optimization_nonnull(struct item *p,int flag) { return flag ? consume(p) : 3; }
long guarded_read_conditional(struct item *p,int flag) { return p ? (flag ? consume(p) : p->value) : 3; }
long guarded_write_conditional(struct item *p,int flag,long value) { if(!p)return 3;p->value=value;return flag ? consume(p) : p->value; }
long guarded_member_read(struct enclosing *p,int flag) { return p ? (flag ? enclosing_consume(p) : p->first.value) : 3; }
long guarded_member_write(struct enclosing *p,int flag,long value) { if(!p)return 3;p->first.value=value;return flag ? enclosing_consume(p) : p->first.value; }
long guarded_displaced_compare(struct displaced *p,struct displaced *other) { if(!p || p==other)return 3;return consume(&p->item); }
long guarded_displaced_bad(struct displaced *p,struct displaced *other) { if(!p || p==other)return 3;return consume((struct item *)((char *)p+1)); }
long guarded_displaced_loaded(struct displaced *p,struct displaced *other) { if(!p || p==other)return 3;return consume(p->item.next); }
long guarded_displaced_explicit(struct displaced *p __attribute__((btf_decl_tag("arg:untrusted"))),struct displaced *other) { if(!p || p==other)return 3;return consume(&p->item); }
long guarded_displaced_wrong_edge(struct displaced *p,int flag) { if(!p && flag)return 3;return consume(&p->item); }
long unguarded_member_read(struct enclosing *p,int flag) { return flag ? enclosing_consume(p) : p->first.value; }
long guarded_value_escape(struct item *p,struct item **out) { if(!p)return 3;*out=p;return consume(p); }
long guarded_local_frame(struct item *p) { struct item *volatile saved=p; if(!p)return 3;return consume(p)+(saved!=0); }
long other_guard_local_frame(struct item *p,struct item *q) { struct item *volatile saved=p; if(!q)return 3;return consume(p)+(saved!=0); }
long explicit_local_frame(struct item *p __attribute__((btf_decl_tag("arg:untrusted")))) { struct item *volatile saved=p; if(!p)return 3;return consume(p)+(saved!=0); }
long guarded_void_input(struct item *p) { if(!p)return 3;return p->value+consume(p)+void_input(p,p); }
long guarded_user_void_input(struct item *p) { if(!p)return 3;return p->value+consume(p)+user_void_input(p,p); }
long guarded_zero(struct item *p) { if(!p)return 3;__builtin_memset(p,0,sizeof(*p));return consume(p); }
long conditional_read(struct item *p,int flag) { return flag ? p->value+consume(p) : 3; }
long conditional_explicit(struct item *p __attribute__((btf_decl_tag("arg:untrusted")))) { return p ? consume(p) : 3; }
long contextual(struct item *p) { return p ? contextual_consume(p) : 7; }
long try_contextual(struct item *p) { long lock;return p ? try_contextual_consume(p,&lock) : 7; }
__attribute__((noinline)) long outer(struct item *p) { return inner(p); }
__attribute__((noinline)) long inner(struct item *p) { return consume(p); }
long direct(struct item *p) { return consume(p); }
long nonnull_object(struct item *p __attribute__((btf_decl_tag("arg:nonnull")))) { return consume(p); }
long nonnull_conditional(struct item *p __attribute__((btf_decl_tag("arg:nonnull"))),int flag) { return flag ? consume(p) : 3; }
long nonnull_embedded(struct enclosing *p __attribute__((btf_decl_tag("arg:nonnull")))) { return consume(&p->first); }
long nonnull_scalar(struct scalar *p __attribute__((btf_decl_tag("arg:nonnull")))) { return scalar_consume(p); }
long nonnull_untrusted(struct item *p __attribute__((btf_decl_tag("arg:nonnull"),btf_decl_tag("arg:untrusted")))) { return consume(p); }
long nonnull_nullable(struct item *p __attribute__((btf_decl_tag("arg:nonnull")))) { return p ? consume(p) : 3; }
long nonnull_reload(struct item *p __attribute__((btf_decl_tag("arg:nonnull")))) { return consume(p->next); }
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
long erased_direct(void *p) { return consume(p); }
long erased_guarded(void *p) { return p ? consume(p) : 7; }
long erased_nonnull(void *p __attribute__((btf_decl_tag("arg:nonnull")))) { return consume(p); }
long erased_inner(void *p);
long erased_outer(void *p) { return erased_inner(p); }
__attribute__((noinline)) long erased_inner(void *p) { return consume(p); }
long erased_read(void *p) { return *(volatile long *)p + consume(p); }
static __attribute__((always_inline)) inline long cast_inline(void *p) { struct item *object=p; return object->value+consume(object); }
long erased_cast_inline(void *p) { return cast_inline(p); }
long erased_cast_read(void *p) { struct item *object=p; return object->value+consume(object); }
long erased_cast_guarded(void *p) { struct item *object=p; return p ? object->value+consume(object) : 7; }
struct wrong_item { long value; struct item *next; };
long erased_cast_wrong(void *p) { struct wrong_item *object=p; return object->value+consume((struct item *)object); }
long erased_cast_qualified(void *p) { const struct item *object=p; return object->value+consume((struct item *)object); }
long erased_cast_loaded(void **p) { struct item *object=*p; return object->value+consume(object); }
long erased_cast_interior(void *p) { struct item *object=(struct item *)p+1; return object->value+consume(object); }
long erased_cast_explicit(void *p __attribute__((btf_decl_tag("arg:untrusted")))) { struct item *object=p; return object->value+consume(object); }
long erased_cast_conflicting(void *p) { struct item *object=p; struct wrong_item *other=p; return object->value+other->value+consume(object); }

long erased_shift(void *p) { return consume((char *)p+1); }
long erased_conditional(void *p,int flag) { return flag ? consume(p) : 7; }
long erased_spill(void *p) { void *volatile saved=p; return consume(saved); }
long erased_user(void __attribute__((btf_type_tag("user"))) *p) { return consume(p); }
long erased_scalar(void *p) { return scalar_consume(p); }
'''.replace('__attribute__((noinline)) long outer','long inner(struct item *p);\n__attribute__((noinline)) long outer').replace('__attribute__((noinline)) long nullable_outer','long nullable_inner(struct item *p);\n__attribute__((noinline)) long nullable_outer')
SOURCE+=r'''
long source_cast_read(void *p) { struct item *object=p; return p ? object->value : 7; }
long source_cast_compare(void *p,void *q) { struct item *a=p,*b=q; return p && q ? a->next==b->next : 7; }
long source_cast_volatile(void *p) { struct item *object=p; return p ? *(volatile long *)&object->value : 7; }
long source_cast_chain(void *p) { struct item *object=p; return p && object->next ? object->next->value : 7; }
long source_cast_write(void *p,long n) { struct item *object=p; if(!p)return 7;object->value=n;return object->value; }
static __attribute__((always_inline)) inline long source_cast_inline_read(void *p) { struct item *object=p;return p ? object->value : 7; }
long source_cast_inline(void *p) { return source_cast_inline_read(p); }
__attribute__((noinline)) long source_cast_loaded(void *p) { struct item *object=p;return p ? consume(object->next) : 7; }
long source_cast_forward(void *p) { return source_cast_loaded(p); }
long source_cast_explicit(void *p __attribute__((btf_decl_tag("arg:untrusted")))) { struct item *object=p;return p ? object->value : 7; }
long source_cast_const(void *p) { const struct item *object=p;return p ? object->value : 7; }
long source_cast_scalar(void *p) { struct scalar *object=p;return p ? object->value : 7; }
long source_cast_shift(void *p) { struct item *object=(struct item *)p+1;return p ? object->value : 7; }
long source_cast_reload(void **p) { struct item *object=*p;return object ? object->value : 7; }
long source_cast_user(void __attribute__((btf_type_tag("user"))) *p) { struct item *object=p;return p ? object->value : 7; }
'''

SOURCE+='\nlong inferred_direct(struct item *p) { return consume(p); }\nlong closed_direct(struct item *p) { return consume(p); }\n'
SOURCE+=r'''long delayed_read(struct item *p,int flag) { long n=opaque_scalar();n+=*(volatile long *)&p->value;return n+(flag ? consume(p) : 3); }
long delayed_unused(struct item *p,int flag) { long n=opaque_scalar();return n+(flag ? consume(p) : 3); }
long delayed_explicit(struct item *p __attribute__((btf_decl_tag("arg:untrusted"))),int flag) { long n=opaque_scalar();n+=*(volatile long *)&p->value;return n+(flag ? consume(p) : 3); }
long delayed_inferred(struct item *p __attribute__((btf_decl_tag("arg:untrusted"))),int flag) { long n=opaque_scalar();n+=*(volatile long *)&p->value;return n+(flag ? consume(p) : 3); }
long delayed_scalar_writer(struct scalar *p,int flag) { long n=opaque_scalar();p->value=n;return flag ? scalar_consume(p) : n; }'''
SOURCE+='\nlong eager_scalar_writer(struct scalar *p) { p->value=3;return scalar_consume(p); }\n'
SOURCE+=r'''
__attribute__((noinline)) long compiled_consumer(struct item *p __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable")))) { return p ? p->value : 0; }
long compiled_direct(struct item *p) { return compiled_consumer(p); }
long compiled_member(struct displaced *p) { return compiled_consumer(&p->item); }
long compiled_loaded(struct item *p) { return compiled_consumer(p->next); }
long compiled_explicit(struct item *p __attribute__((btf_decl_tag("arg:untrusted")))) { return compiled_consumer(p); }
long compiled_wrong_member(struct displaced *p) { return compiled_consumer((struct item *)((char *)p+1)); }
'''

NATIVE+='\nstruct lock_owner { struct scalar lock; struct item *next; };\nlong lock_owner_type(struct lock_owner *p) { return p->lock.value; }\n'
SOURCE+=r'''
struct lock_owner { struct scalar lock; struct item *next; };
long inferred_lock_owner(struct lock_owner *p __attribute__((btf_decl_tag("arg:untrusted")))) { long n=opaque_scalar();return n+scalar_consume(&p->lock); }
long conditional_lock_owner(struct lock_owner *p __attribute__((btf_decl_tag("arg:untrusted"))),int flag) { return flag ? scalar_consume(&p->lock) : 3; }
long explicit_lock_owner(struct lock_owner *p __attribute__((btf_decl_tag("arg:untrusted")))) { return scalar_consume(&p->lock); }
long bounded_lock_memory(struct scalar *p) { p->value=3;return scalar_consume(p); }
long nominal_scalar_late(struct scalar *p __attribute__((btf_decl_tag("arg:untrusted")))) { long n=opaque_scalar();return n+scalar_consume(p); }
long nominal_scalar_conditional(struct scalar *p __attribute__((btf_decl_tag("arg:untrusted"))),int flag) { return flag ? scalar_consume(p) : 3; }
long nominal_scalar_buffer(struct scalar *p __attribute__((btf_decl_tag("arg:untrusted"))),int flag) { return flag ? scalar_consume(p) : 3; }
long explicit_scalar_late(struct scalar *p __attribute__((btf_decl_tag("arg:untrusted")))) { long n=opaque_scalar();return n+scalar_consume(p); }

'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--early-contracts',action='store_true',help='also infer native requirements before later object typing')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);(a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands));r.check_returncode();return r.stdout
 for name,source in [('native',NATIVE),('source',SOURCE)]:
  (a.out/(name+'.c')).write_text(source);run(name+'-cc',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',a.out/(name+'.c'),'-o',a.out/(name+'.bc')])
 run('native-object',['llc-18','-mtriple=bpf','-filetype=obj',a.out/'native.bc','-o',a.out/'native.o'])
 (a.out/'native.def').write_text('NATIVE_FUNCTION(scalar_consume, scalar_consume, 0)\nNATIVE_FUNCTION(consume, consume, KF_DESTRUCTIVE)\nNATIVE_FUNCTION(probe, probe, 0)\nNATIVE_FUNCTION(optional, optional, 0)\nNATIVE_FUNCTION(contextual_consume, contextual_consume, 0)\nNATIVE_FUNCTION(try_contextual_consume, try_contextual_consume, 0)\nNATIVE_FUNCTION(void_input, void_input, 0)\nNATIVE_FUNCTION(user_void_input, user_void_input, 0)\nNATIVE_FUNCTION(enclosing_consume, enclosing_consume, 0)\nNATIVE_ARG(probe, 0, "arg:untrusted")\n')
 with (a.out/'native.def').open('a') as stream:
  stream.write(''.join('NATIVE_FUNCTION('+name+', '+name+', 0)\n' for name in ['mixed_scalar','mixed_address','mixed_same','mixed_protocol']))
 env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'native.o').resolve()),'EBPFOS_NATIVE_SET':str((a.out/'native.def').resolve())}
 plugin='-load-pass-plugin='+str(a.plugin.resolve())
 run('imports',['opt-18',plugin,'-passes=ebpfos-closed-image-nonnull,ebpfos-native-set,verify',a.out/'source.bc','-o',a.out/'imports.bc'],env)
 # Model the checked extent retained by whole-image memory preparation.
 # Its BTF non-null tag is emitted during typing, after native inference.
 incoming=run('incoming',['llvm-dis-18',a.out/'imports.bc','-o','-'])
 incoming,n=re.subn(r'(^define[^\n]*@late_write_conditional\(ptr)( )',
     r'\1 "ebpfos.required.memory.extent"="16"\2',incoming,flags=re.M)
 assert n==1
 for name in ['inferred_lock_owner','conditional_lock_owner','explicit_lock_owner','bounded_lock_memory']:
  role=' "ebpfos.inferred.read.object"' if name in ['inferred_lock_owner','conditional_lock_owner'] else ''
  extent='8' if name=='bounded_lock_memory' else '16'
  incoming,n=re.subn(r'(^define[^\n]*@'+name+r'\(ptr)( )',r'\1 "ebpfos.record.writer.extent"="'+extent+'"'+role+r'\2',incoming,flags=re.M)
  assert n==1,name
 # A selected nominal scalar input has no retained bounded-memory role.
 # Preserve scalar buffers and explicit source read contracts as controls.
 for name in ['nominal_scalar_late','nominal_scalar_conditional','nominal_scalar_buffer']:
  role=' "ebpfos.inferred.read.object" "ebpfos.typed.object"'
  if name=='nominal_scalar_buffer':role+=' "ebpfos.required.memory.extent"="8"'
  incoming,n=re.subn(r'(^define[^\n]*@'+name+r'\(ptr)( )',r'\1'+role+r'\2',incoming,flags=re.M)
  assert n==1,name
 # These are already-retained source facts, distinct from an optimization-only
 # nonnull attribute or a native consumer's demand. Both must survive forwarding.
 incoming,n=re.subn(r'(^define[^\n]*@delayed_scalar_writer\(ptr)( )',
     r'\1 "ebpfos.record.writer.extent"="8"\2',incoming,flags=re.M)
 assert n==1
 incoming,n=re.subn(r'(^define[^\n]*@delayed_inferred\(ptr)( )',
     r'\1 "ebpfos.inferred.read.object"\2',incoming,flags=re.M)
 assert n==1
 incoming,n=re.subn(r'(^define[^\n]*@eager_scalar_writer\(ptr)( )',
     r'\1 "ebpfos.required.memory.extent"="8"\2',incoming,flags=re.M)
 assert n==1
 for name,fact in [('inferred_direct','ebpfos.inferred.nonnull'),('closed_direct','ebpfos.closed.image.nonnull')]:
  incoming,n=re.subn(r'(^define[^\n]*@'+name+r'\(ptr)( )',
      r'\1 "'+fact+r'"\2',incoming,flags=re.M)
  assert n==1,name
 (a.out/'incoming.ll').write_text(incoming)
 run('incoming-assemble',['llvm-as-18',a.out/'incoming.ll','-o',a.out/'imports.bc'])
 before=run('before',['llvm-dis-18',a.out/'imports.bc','-o','-'])
 passes='ebpfos-btf-object-types,verify'
 if a.early_contracts:passes='ebpfos-btf-native-object-arguments,'+passes
 run('types',['opt-18',plugin,'-passes='+passes,a.out/'imports.bc','-o',a.out/'types.bc'],env)
 after=run('after',['llvm-dis-18',a.out/'types.bc','-o','-'])
 run('object',['llc-18','-mtriple=bpf','-filetype=obj',a.out/'types.bc','-o',a.out/'program.o'])
 types=btf_types(a.out/'program.o');names={i:x['name'] for i,x in types.items() if x['kind']==12};tags={(names.get(x['target']),x['name'],struct.unpack('<i',x['payload'])[0]) for x in types.values() if x['kind']==17}
 positive={'source_guarded_caller','source_closed','direct','inner','outer','conditional','nullable_inner','nullable_outer','guard_too_late','contextual','member_and_enclosing','member_only','nested_member','read_then_conditional','enclosing_read_then_conditional','displaced_member','shifted_member','guarded_read_conditional','guarded_write_conditional','guarded_member_read','guarded_member_write','try_contextual','guarded_void_input','guarded_zero'};negative={'scalar_guarded_caller','scalar_closed','optimization_nonnull','load_field','selected','explicit','readonly','integer','interior','wrong_type','optional_forward','flag_only','guarded_reload','guarded_escape','conditional_explicit','choose_nullable','displaced_bad_offset','displaced_past','displaced_dynamic','displaced_negative','displaced_conditional','union_member','conditional_read','unguarded_member_read','guarded_value_escape','guarded_user_void_input'}
 positive.update({'source_cast_write','source_cast_loaded','source_cast_forward'})
 # A closed read graph needs the existing checked read ABI, not an incoming
 # trusted allocation. Actual native consumers and writes above still do.
 negative.update({'source_cast_read','source_cast_inline','source_cast_compare','source_cast_volatile','source_cast_chain'})
 negative.update({'source_cast_const','source_cast_explicit','source_cast_scalar','source_cast_shift','source_cast_reload','source_cast_user'})
 positive.update({'nonnull_object','nonnull_embedded','nonnull_conditional','nonnull_nullable','late_write_conditional'})
 positive.add('guarded_displaced_compare')
 positive.update({'compiled_direct','compiled_member'})
 negative.update({'compiled_loaded','compiled_explicit','compiled_wrong_member'})
 # Saving an input does not discharge or invalidate its native consumer's
 # nominal object obligation. Actual stores keep their verifier checks.
 positive.update({'guarded_value_escape','guarded_escape','guarded_local_frame'})
 negative.difference_update({'guarded_value_escape','guarded_escape'})
 negative.update({'other_guard_local_frame','explicit_local_frame'})
 negative.update({'guarded_displaced_bad','guarded_displaced_loaded','guarded_displaced_explicit','guarded_displaced_wrong_edge'})
 positive.update({'scalar_union_forward','scalar_union_alias_forward'})
 positive.update({'erased_direct','erased_guarded','erased_nonnull','erased_inner','erased_outer','inferred_direct','closed_direct'})
 positive.update({'delayed_read','delayed_inferred'})
 negative.update({'delayed_unused','delayed_explicit','delayed_scalar_writer'})
 negative.add('eager_scalar_writer')
 negative.update({'nonnull_scalar','nonnull_untrusted','nonnull_reload'})
 negative.update({'scalar_union_conditional','scalar_union_bad_offset','pointer_union_forward'})
 negative.add('scalar_pointer_union_forward')
 negative.update({'erased_read','erased_shift','erased_conditional','erased_spill','erased_user','erased_scalar'})
 native_types=btf_types(a.out/'native.o')
 record=next(i for i,t in native_types.items()if t['kind']==4 and t['name']=='scalar_union')
 aliases={i for i,t in native_types.items()if t['kind']==8 and t['target']==record}
 pointers={i for i,t in native_types.items()if t['kind']==2 and t['target']in({record}|aliases)}
 assert aliases and len(pointers)>=2,(aliases,pointers)
 positive.update({'erased_cast_read','erased_cast_guarded','erased_cast_inline'})
 negative.update({'erased_cast_wrong','erased_cast_qualified','erased_cast_loaded','erased_cast_interior','erased_cast_explicit','erased_cast_conflicting'})
 # An independent plain consume still imposes its typed input even when a
 # second native consumer requires a user address. Its distinct user tag and
 # the actual call must survive; this contract supplies no user capability.
 user=next(t for t in types.values() if t['kind']==12 and t['name']=='user_void_input')
 user_proto=types[user['target']]
 user_pointer=types[struct.unpack_from('<II',user_proto['payload'],8)[1]]
 assert user_pointer['kind']==2,user_pointer
 user_tag=types[user_pointer['target']]
 assert user_tag['kind']==18 and user_tag['name']=='user',user_tag
 # Conditional native object demands impose a nullable typed precondition;
 # the ordinary verifier still checks every unguarded use. Scalar-only native
 # buffers and explicit source contracts retain their preceding interfaces.
 conditional={'optimization_nonnull','flag_only','displaced_conditional',
     'conditional_read','delayed_unused','other_guard_local_frame',
     'guarded_displaced_wrong_edge','erased_conditional',
     'unguarded_member_read','guarded_user_void_input'}
 positive.update(conditional);negative.difference_update(conditional)
 positive.update({'mixed_scalar_forward','mixed_address_forward'})
 negative.update({'mixed_same_forward','mixed_protocol_forward','mixed_explicit_forward'})
 positive.update({'inferred_lock_owner','conditional_lock_owner','nominal_scalar_late','nominal_scalar_conditional'})
 # These closed forwarders also acquire a nominal read interface during
 # typing. Its scalar-only pointee does not remove a native object demand.
 positive.update({'scalar_closed','scalar_guarded_caller','scalar_union_conditional'})
 negative.difference_update({'scalar_closed','scalar_guarded_caller','scalar_union_conditional'})
 negative.update({'explicit_lock_owner','bounded_lock_memory','nominal_scalar_buffer','explicit_scalar_late'})
 for name in positive|negative:assert ((name,'arg:trusted',0) in tags)==(name in positive),(name,tags)
 for name in {'nonnull_scalar','nonnull_untrusted','nonnull_reload'}:
  assert (name,'arg:nonnull',0) in tags,(name,tags)
 nullable={'source_guarded_caller','conditional','nullable_inner','nullable_outer','contextual','guarded_read_conditional','guarded_write_conditional','guarded_member_read','guarded_member_write','try_contextual','guarded_void_input','guarded_zero'}
 nullable.update({'erased_cast_read','erased_cast_guarded','erased_cast_inline'})
 nullable.update({'erased_direct','erased_guarded','erased_inner','erased_outer'})
 nullable.update({'direct','inner','outer','guard_too_late','member_and_enclosing','member_only','nested_member','read_then_conditional','enclosing_read_then_conditional','displaced_member','shifted_member'})
 nullable.update({'source_cast_write','source_cast_loaded','source_cast_forward'})
 nullable.update({'scalar_union_forward','scalar_union_alias_forward','delayed_read','delayed_inferred','late_write_conditional'})
 nullable.add('guarded_displaced_compare')
 nullable.update({'compiled_direct','compiled_member','inferred_lock_owner','conditional_lock_owner','nominal_scalar_late','nominal_scalar_conditional'})
 nullable.update({'guarded_value_escape','guarded_escape','guarded_local_frame'})
 nullable.update(conditional)
 nullable.update({'mixed_scalar_forward','mixed_address_forward','scalar_guarded_caller','scalar_union_conditional'})
 for name in positive|negative:assert ((name,'arg:nullable',0) in tags)==(name in nullable),(name,tags)
 assert ('explicit','arg:untrusted',0) in tags
 # Inferred nominal interfaces remain distinguishable when real providers
 # are linked later. Explicit source annotations are never given this role.
 for name in ['direct','inner','outer','compiled_direct','compiled_member']:
  assert '"ebpfos.typed.object"' in re.search(r'^define[^\n]*@'+name+r'\([^\n]*',after,re.M)[0],name
 for name in ['explicit','compiled_explicit','erased_cast_explicit','nonnull_object','nonnull_conditional','nonnull_embedded','erased_nonnull']:
  assert '"ebpfos.typed.object"' not in re.search(r'^define[^\n]*@'+name+r'\([^\n]*',after,re.M)[0],name
 assert 'ebpfos.inferred.read.object' not in re.search(r'^define[^\n]*@delayed_unused\([^\n]*',after,re.M)[0]
 assert 'ebpfos.inferred.read.object' not in re.search(r'^define[^\n]*@delayed_inferred\([^\n]*',after,re.M)[0]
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
