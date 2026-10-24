#!/usr/bin/env python3
"""Closed record writers preserve code and explicit pointer contracts."""
import argparse,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
def run(label,args):
 q=subprocess.run(list(map(str,args)),capture_output=True,text=True);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(label=label,argv=list(map(str,args)),rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));assert not q.returncode,(label,q.stderr);return q.stdout+q.stderr
source='''typedef unsigned long word; struct node {struct node *next;word value;};
extern void effect(void);
#define N __attribute__((noinline))
N word required(struct node *p,word x) {p->value=x;return x+1;}
N word read(struct node *p,word x) {return p->value+x;}
N word volatile_read(struct node *p,word x) {return *(volatile word *)&p->value+x;}
N word after_call(struct node *p,word x) {effect();p->value=x;return x;}
N word branches(struct node *p,word x) {if(x&1)p->value=x;else p->value=x+1;return x;}
N word optional(struct node *p,word x) {if(p)p->value=x;return x;}
N word conditional(struct node *p,word x) {if(x)p->value=x;return x;}
N word loop(struct node *p,word x) {for(word i=0;i<x;i++)p[i].value=i;return x;}
N word publish(struct node *p,struct node **out) {*out=p;return 3;}
N word child(struct node *p,word x) {return p->next->value+x;}
N word explicit(struct node *p,word x) {p->value=x;return x;}
N word unknown_tag(struct node *p,word x) {p->value=x;return x;}
N word already_required(struct node *p,word x) {p->value=x;return x;}
N word already_required_numeric(struct node *p,word x) {word y=p->next==0;p->next=0;return y+x;}
N word explicit_required(struct node *p,word x) {p->value=x;return x;}
N word zero_extent(void *p,word x) {*(word *)p=x;return x;}
N word scalar(word p,word x) {return p+x;}
N word pointer_write(struct node *p,word x) {p->next=(void *)x;return x;}
N word zero_pointer(struct node *p,word x) {p->next=0;return x;}
N word integer_clear(struct node *p,word x) {*(word *)&p->next=0;return x;}
N word partial_clear(struct node *p,word x) {*(unsigned *)&p->next=0;return x;}
N word sentinel(struct node *p,word x) {p->next=(void *)-1L;return x;}
N word atomic_clear(struct node *p,word x) {__atomic_store_n(&p->next,0,__ATOMIC_RELAXED);return x;}
N word conditional_clear(struct node *p,word x) {if(x)p->next=0;return x;}
N word optional_clear(struct node *p,word x) {if(p)p->next=0;return x;}
N word loaded_clear(struct node *p,word x) {word y=p->next==0;p->next=0;return y+x;}
struct protected_node {struct node *const next;word value;};
N word const_clear(struct protected_node *p,word x) {*(struct node **)&p->next=0;return x;}
struct tagged_node {struct node *next __attribute__((btf_decl_tag("owned")));word value;};
N word tagged_clear(struct tagged_node *p,word x) {p->next=0;return x;}
N word qualified(const struct node *p,word x) {((struct node *)p)->value=x;return x;}
struct numeric {word values[4];};
N word fill_record(struct numeric *p,word x) {__builtin_memset(p,0,sizeof(*p));return x;}
N word optional_fill(struct numeric *p,word x) {if(p)__builtin_memset(p,0,sizeof(*p));return x;}
N word conditional_fill(struct numeric *p,word x) {if(x)__builtin_memset(p,0,sizeof(*p));return x;}
N word dynamic_fill(struct numeric *p,word x) {__builtin_memset(p,0,x);return x;}
N word empty_fill(struct numeric *p,word x) {__builtin_memset(p,0,0);return x;}
typedef struct node node_alias;
typedef node_alias node_alias_again;
N word alias_writer(node_alias_again *p,word x) {p->value=x;return x;}
N word alias_clear(node_alias *p,word x) {p->next=0;return x;}
N word alias_optional(node_alias *p,word x) {if(p)p->value=x;return x;}
N word alias_qualified(const node_alias *p,word x) {((node_alias *)p)->value=x;return x;}
N word alias_live_pointer(node_alias *p,word x) {p->next=(void *)x;return x;}
union numbers {word a;unsigned b[2];};
typedef union numbers number_alias;
N word union_writer(number_alias *p,word x) {p->a=x;return x;}
union mixed {word a;struct node *next;};
N word union_pointer(union mixed *p,word x) {p->next=(void *)x;return x;}
N word union_partial(union mixed *p,word x) {p->a=(unsigned)x;return x;}
N word numeric_read_write(struct node *p,word x) {word y=p->next!=0;p->value=x;return y;}
N word integer_read_clear(struct node *p,word x) {word y=*(word *)&p->next;p->next=0;return (y==0)+x;}
N word volatile_read_clear(struct node *p,word x) {struct node *y=*(struct node *volatile *)&p->next;p->next=0;return (y==0)+x;}
N word unused_pointer_read(struct node *p,word x) {(void)*(struct node *volatile *)&p->next;p->value=x;return x;}
N word atomic_read_clear(struct node *p,word x) {struct node *y=__atomic_load_n(&p->next,__ATOMIC_RELAXED);p->next=0;return (y==0)+x;}
N word dereference_clear(struct node *p,word x) {word y=p->next->value;p->next=0;return y+x;}
N word pointee_write(struct node *p,word x) {p->value=x;p->next->value=x;return x;}
N word pointee_atomic(struct node *p,word x) {p->value=x;return __atomic_load_n(&p->next->value,__ATOMIC_RELAXED);}
extern void consume(struct node *);
N word escaping_read_clear(struct node *p,word x) {consume(p->next);p->next=0;return x;}
N word rebuild_read_clear(struct node *p,word x) {word y=((struct node *)*(word *)&p->next)->value;p->next=0;return y+x;}
N word optional_read_clear(struct node *p,word x) {if(p){word y=p->next==0;p->next=0;return y+x;}return x;}
N word owned_numeric_read(struct tagged_node *p,word x) {word y=p->next!=0;p->value=x;return y;}
N word const_numeric_read(struct protected_node *p,word x) {word y=p->next!=0;p->value=x;return y;}
struct rcu_node {struct node __attribute__((btf_type_tag("rcu"))) *next;word value;};
N word rcu_numeric_read(struct rcu_node *p,word x) {word y=p->next!=0;p->value=x;return y;}
N word copy_loaded_pointer(struct node *p,word x) {struct node *q=p->next;*(struct node *volatile *)&p->next=q;p->value=x;return q!=0;}
N word copied_choice(struct node *p,word x) {struct node *q=x?p->next:0;*(struct node *volatile *)&p->next=q;p->value=x;return q!=0;}
N word copied_constant_choice(struct node *p,word x) {struct node *q=x?p->next:(void*)1;*(struct node *volatile *)&p->next=q;p->value=x;return q!=0;}
N word copied_escape(struct node *p,word x) {struct node *q=p->next;*(struct node *volatile *)&p->next=q;consume(q);return x;}
N word copied_pointee_write(struct node *p,word x) {struct node *q=p->next;*(struct node *volatile *)&p->next=q;q->value=x;return x;}
N word copied_atomic_origin(struct node *p,word x) {struct node *q=__atomic_load_n(&p->next,__ATOMIC_RELAXED);*(struct node *volatile *)&p->next=q;return x;}
N word copied_atomic_store(struct node *p,word x) {struct node *q=p->next;__atomic_store_n(&p->next,q,__ATOMIC_RELAXED);return x;}
N word copied_partial(struct node *p,word x) {struct node *q=p->next;*(unsigned*)&p->next=(word)q;p->value=x;return x;}
N word copied_owned_slot(struct tagged_node *p,word x) {struct node *q=p->next;*(struct node *volatile *)&p->next=q;return x;}
N word self_link(struct node *p,word x) {p->next=p;p->value=x;return x;}
N word self_scalar_target(struct node *p,word x) {p->next=(void *)&p->value;return x;}
N word self_pointer_target(struct node *p,word x) {p->next=(void *)&p->next;return x;}
N word self_volatile(struct node *p,word x) {*(struct node *volatile *)&p->next=p;return x;}
N word self_address_bits(struct node *p,word x) {p->value=(word)p;p->next=p;return x;}
struct bundle {struct node nodes[2];word tag;};
N word self_nested(struct bundle *p,word x) {p->nodes[1].next=&p->nodes[0];return x;}
N word self_indexed(struct bundle *p,word x) {p->tag=x;p->nodes[x&1].next=&p->nodes[(x>>1)&1];return x;}
N word self_external(struct node *p,struct node *q) {p->next=q;p->value=q->value;return 1;}
N word self_one_past(struct node *p,word x) {p->next=p+1;return x;}
N word self_partial(struct node *p,word x) {*(struct node **)((char *)p+4)=p;return x;}
N word self_owned(struct tagged_node *p,word x) {p->next=(void *)p;return x;}
N word self_const(const struct node *p,word x) {((struct node *)p)->next=(void *)p;return x;}
N word self_atomic(struct node *p,word x) {__atomic_store_n(&p->next,p,__ATOMIC_RELAXED);return x;}
N word self_dereference(struct node *p,word x) {p->next=p;return (*(struct node *volatile *)&p->next)->value+x;}
N word self_escape(struct node *p,word x) {p->next=p;consume(p);return x;}
N word self_optional(struct node *p,word x) {if(p)p->next=p;return x;}
N word self_conditional(struct node *p,word x) {if(x)p->next=p;return x;}
N word literal_choice(struct node *p,word x) {p->next=x&1?(void *)0x100:(void *)0x200;return x;}
N word literal_read_choice(struct node *p,word x) {p->next=p->next?(void *)1:0;return x;}
N word literal_phi(struct node *p,word x) {if(x){effect();p->next=(void *)1;}else{effect();p->next=(void *)2;}return x;}
N word literal_integer(struct node *p,word x) {*(word *)&p->next=0xdead000000000100UL;return x;}
N word literal_nested(struct bundle *p,word x) {p->nodes[1].next=(void *)-1L;return x;}
N word literal_volatile(struct node *p,word x) {*(struct node *volatile *)&p->next=(void *)1;return x;}
N word literal_qualified(const struct node *p,word x) {((struct node *)p)->next=(void *)1;return x;}
N word literal_owned(struct tagged_node *p,word x) {p->next=(void *)1;return x;}
N word literal_rcu(struct rcu_node *p,word x) {p->next=(void *)1;return x;}
N word literal_partial(struct node *p,word x) {*(struct node **)((char *)p+4)=(void *)1;return x;}
N word literal_atomic(struct node *p,word x) {__atomic_store_n(&p->next,(void *)1,__ATOMIC_RELAXED);return x;}
N word literal_optional(struct node *p,word x) {if(p)p->next=(void *)1;return x;}
N word literal_conditional(struct node *p,word x) {if(x)p->next=(void *)1;return x;}
N word literal_loaded(struct node *p,struct node *volatile *q) {p->next=*q;return 1;}
N word literal_deref(struct node *p,word x) {p->next=(void *)1;return (*(struct node *volatile *)&p->next)->value+x;}
N word untrusted_copy(struct node *p,struct node *q) {p->next=q;return 1;}
N word untrusted_volatile(struct node *p,struct node *q) {*(struct node *volatile *)&p->next=q;return 1;}
N word untrusted_derived(struct node *p,struct node *q) {p->next=q+1;return 1;}
N word untrusted_compare(struct node *p,struct node *q) {p->next=q;return q!=0;}
N word untrusted_deref(struct node *p,struct node *q) {p->next=q;return q->value;}
N word untrusted_escape(struct node *p,struct node *q) {p->next=q;consume(q);return 1;}
N word untrusted_partial(struct node *p,struct node *q) {*(struct node **)((char *)p+4)=q;return 1;}
N word untrusted_atomic(struct node *p,struct node *q) {__atomic_store_n(&p->next,q,__ATOMIC_RELAXED);return 1;}
N word untrusted_owned_slot(struct tagged_node *p,struct node *q) {p->next=q;return 1;}
N word untrusted_const_slot(struct protected_node *p,struct node *q) {*(struct node **)&p->next=q;return 1;}
N word untrusted_owned_arg(struct node *p,struct node *q) {p->next=q;return 1;}
struct padded_rcu {unsigned char tag;struct node __attribute__((btf_type_tag("rcu"))) *next;word value;};
struct padded_const {unsigned char tag;struct node *const next;word value;};
struct padded_owned_type {unsigned char tag;struct node __attribute__((btf_type_tag("owned"))) *next;word value;};
N word padding_rcu(struct padded_rcu *p,word x) {__builtin_memset((char *)p+1,0,7);return x;}
N word clear_padded_rcu(struct padded_rcu *p,word x) {__builtin_memset(p,0,sizeof(*p));return x;}
N word padding_const(struct padded_const *p,word x) {__builtin_memset((char *)p+1,0,7);return x;}
N word padding_owned_type(struct padded_owned_type *p,word x) {__builtin_memset((char *)p+1,0,7);return x;}
N word padding_rcu_nonzero_gap(struct padded_rcu *p,word x) {__builtin_memset((char *)p+1,0x5a,7);return x;}
N word padding_const_nonzero_gap(struct padded_const *p,word x) {__builtin_memset((char *)p+1,0x5a,7);return x;}
N word padding_owned_type_nonzero_gap(struct padded_owned_type *p,word x) {__builtin_memset((char *)p+1,0x5a,7);return x;}
N word clear_padded_owned_type(struct padded_owned_type *p,word x) {__builtin_memset(p,0,sizeof(*p));return x;}
N word clear_padded_const(struct padded_const *p,word x) {__builtin_memset(p,0,sizeof(*p));return x;}
N word padding_cross(struct padded_rcu *p,word x) {__builtin_memset((char *)p+1,0,8);return x;}
N word padding_rcu_partial(struct padded_rcu *p,word x) {__builtin_memset(&p->next,0,4);return x;}
N word padding_rcu_nonzero(struct padded_rcu *p,word x) {__builtin_memset(p,1,sizeof(*p));return x;}
N word padding_deref(struct padded_rcu *p,word x) {p->tag=x;return p->next->value;}
N word padding_negative(struct padded_rcu *p,word x) {__builtin_memset((char *)p-1,0,1);return x;}
struct __attribute__((packed)) packed_rcu {unsigned char tag;struct node __attribute__((btf_type_tag("rcu"))) *next;};
N word padding_packed(struct packed_rcu *p,word x) {__builtin_memset((char *)p+1,0,7);return x;}
struct empty_record {};
union empty_number {const unsigned readonly;unsigned value;};
struct empty_mixed {struct empty_record marker;struct node *next;union empty_number number;word tail;};
struct empty_rcu_mixed {struct empty_record marker;struct node __attribute__((btf_type_tag("rcu"))) *next;union empty_number number;word tail;};
N word empty_ctor(struct empty_mixed *p,word x) {__builtin_memset(p,0,sizeof(*p));return x;}
N word empty_rcu_ctor(struct empty_rcu_mixed *p,word x) {__builtin_memset(p,0,sizeof(*p));return x;}
struct empty_padded {unsigned char head;struct empty_record marker;struct node *next;};
N word empty_gap(struct empty_padded *p,word x) {__builtin_memset((char *)p+1,0x5a,7);return x;}
struct empty_inner {struct empty_record marker;union empty_number number;};
struct empty_outer {struct node *next;struct empty_inner inner;};
N word empty_nested(struct empty_outer *p,word x) {p->next=0;p->inner.number.value=x;return x;}
union empty_union {struct empty_record marker;const unsigned readonly;unsigned value;};
struct empty_union_record {union empty_union number;struct node *next;};
N word empty_union_writer(struct empty_union_record *p,word x) {p->number.value=x;return x;}
struct empty_plain {struct empty_record marker;struct node *next;word value;};
N word empty_zero(struct empty_plain *p,word x) {__builtin_memset(p,0,sizeof(*p));return x;}
struct empty_scalar {struct empty_record marker;word value;};
N word empty_numeric(struct empty_scalar *p,word x) {p->value=x;return x;}
struct empty_tail {union empty_number number;struct empty_record marker;struct node *next;};
N word empty_late(struct empty_tail *p,word x) {p->number.value=x;return x;}
struct empty_const_record {unsigned char head;const struct empty_record marker;struct node *next;};
N word empty_const(struct empty_const_record *p,word x) {__builtin_memset((char *)p+1,0x5a,7);return x;}
struct empty_owned_record {unsigned char head;struct empty_record marker __attribute__((btf_decl_tag("owned")));struct node *next;};
N word empty_owned_member(struct empty_owned_record *p,word x) {__builtin_memset((char *)p+1,0x5a,7);return x;}
struct zero_array {unsigned char data[0];};
struct empty_array_record {unsigned char head;struct zero_array marker;struct node *next;};
N word empty_zero_array(struct empty_array_record *p,word x) {__builtin_memset((char *)p+1,0x5a,7);return x;}
struct empty_owned_pointer {struct empty_record marker;struct node *next __attribute__((btf_decl_tag("owned")));};
N word empty_owned_slot(struct empty_owned_pointer *p,word x) {__builtin_memset(p,0,sizeof(*p));return x;}
N word empty_nonzero_full(struct empty_mixed *p,word x) {__builtin_memset(p,0x5a,sizeof(*p));return x;}
N word empty_live(struct empty_plain *p,struct node *q) {p->next=q;return q->value;}
N word typed_numeric_caller(struct node *p,word x) {return loaded_clear(p,x);}
N word typed_caller(struct node *p,word x) {return required(p,x);}
N word typed_clear_caller(struct node *p,word x) {return zero_pointer(p,x);}
'''
(a.out/'source.c').write_text(source)
run('compile',['clang-18','-O1','-g','-target','bpf','-fno-delete-null-pointer-checks','-fno-discard-value-names','-emit-llvm','-S',a.out/'source.c','-o',a.out/'source.ll'])
text=(a.out/'source.ll').read_text();names=['required','read','volatile_read','after_call','branches','optional','conditional','loop','publish','child','explicit','unknown_tag','already_required','already_required_numeric','explicit_required','zero_extent','scalar','pointer_write','zero_pointer','integer_clear','partial_clear','sentinel','atomic_clear','conditional_clear','optional_clear','loaded_clear','const_clear','tagged_clear','qualified','fill_record','optional_fill','conditional_fill','dynamic_fill','empty_fill','alias_writer','alias_clear','alias_optional','alias_qualified','alias_live_pointer','union_writer','union_pointer','union_partial','numeric_read_write','integer_read_clear','volatile_read_clear','unused_pointer_read','atomic_read_clear','dereference_clear','pointee_write','pointee_atomic','escaping_read_clear','rebuild_read_clear','optional_read_clear','owned_numeric_read','const_numeric_read','rcu_numeric_read','copy_loaded_pointer','copied_choice','copied_constant_choice','copied_escape','copied_pointee_write','copied_atomic_origin','copied_atomic_store','copied_partial','copied_owned_slot','typed_numeric_caller','typed_caller','typed_clear_caller'];selected={'required','after_call','branches','zero_pointer','integer_clear','fill_record','alias_writer','alias_clear','loaded_clear','numeric_read_write','integer_read_clear','volatile_read_clear','unused_pointer_read'}
self_selected={'self_link','self_scalar_target','self_pointer_target','self_volatile','self_address_bits','self_nested'}
names+=sorted(self_selected|{'self_indexed','self_external','self_one_past','self_partial','self_owned','self_const','self_atomic','self_dereference','self_escape','self_optional','self_conditional'})
literal_selected={'sentinel','literal_choice','literal_read_choice','literal_phi','literal_integer','literal_nested','literal_volatile'}
names+=sorted(literal_selected-{'sentinel'}|{'literal_qualified','literal_owned','literal_rcu','literal_partial','literal_atomic','literal_optional','literal_conditional','literal_loaded','literal_deref'})
untrusted_selected={'untrusted_copy','untrusted_volatile','untrusted_derived','untrusted_compare'}
untrusted_controls=untrusted_selected|{'untrusted_deref','untrusted_escape','untrusted_partial','untrusted_atomic','untrusted_owned_slot','untrusted_const_slot','untrusted_owned_arg'}
names+=sorted(untrusted_controls)
padding_selected={'clear_padded_rcu','padding_rcu_nonzero_gap','padding_const_nonzero_gap','padding_owned_type_nonzero_gap'}
padding_preserved={'padding_rcu','padding_const','padding_owned_type'}
padding_controls=padding_selected|padding_preserved|{'clear_padded_owned_type','clear_padded_const','padding_cross','padding_rcu_partial','padding_rcu_nonzero','padding_deref','padding_negative','padding_packed'}
names+=sorted(padding_controls)
empty_selected={'empty_ctor','empty_rcu_ctor','empty_gap','empty_nested','empty_union_writer'}
empty_preserved={'empty_zero','empty_numeric','empty_late'}
empty_controls=empty_selected|empty_preserved|{'empty_const','empty_owned_member','empty_zero_array','empty_owned_slot','empty_nonzero_full','empty_live'}
names+=sorted(empty_controls)
# These are retained compiler profiles, not input pointer facts. The explicit
# case has the same tags but no inferred-role marker; it must stay untouched.
scopes={n:re.search(r'^define[^\n]*@'+n+r'\([^\n]*!dbg !(\d+)',text,re.M)[1]for n in names}
for n in names:
 if n not in ['explicit','explicit_required','scalar','typed_caller','typed_clear_caller','typed_numeric_caller']:
  text,c=re.subn(r'(^define[^\n]*@'+n+r'\(ptr)',r'\1 "ebpfos.typed.object"',text,flags=re.M);assert c==1,n
for n,scope in scopes.items():
 if n=='scalar':continue
 tag='!900006'if n in ['typed_caller','typed_clear_caller','typed_numeric_caller']else'!900004'if n=='unknown_tag'else'!900005'if n in ['already_required','already_required_numeric','explicit_required']else'!900000'
 text,c=re.subn(r'(^!\d+ = !DILocalVariable\([^\n]*arg: 1, scope: !'+scope+r',[^\n]*)(\))$',r'\1, annotations: '+tag+r'\2',text,flags=re.M);assert c==1,n
text+='\n!900000 = !{!900001,!900002}\n!900001 = !{!"btf_decl_tag",!"arg:trusted"}\n!900002 = !{!"btf_decl_tag",!"arg:nullable"}\n!900003 = !{!"btf_decl_tag",!"arg:readonly"}\n!900004 = !{!900001,!900002,!900003}\n!900005 = !{!900001}\n!900006 = !{!900001,!900007}\n!900007 = !{!"btf_decl_tag",!"arg:nonnull"}\n'
# Untrusted addresses supply bits only. An additional ownership annotation,
# use as a pointee, unknown escape or protected output slot stays excluded.
for n in sorted(untrusted_controls):
 tag='!900010'if n=='untrusted_owned_arg'else'!900008'
 text,c=re.subn(r'(^!\d+ = !DILocalVariable\([^\n]*arg: 2, scope: !'+scopes[n]+r',[^\n]*)(\))$',r'\1, annotations: '+tag+r'\2',text,flags=re.M);assert c==1,n
text+='\n!900008 = !{!900009}\n!900009 = !{!"btf_decl_tag",!"arg:untrusted"}\n!900010 = !{!900009,!900011}\n!900011 = !{!"btf_decl_tag",!"owned"}\n'
(a.out/'input.ll').write_text(text);run('assemble',['llvm-as-18',a.out/'input.ll','-o',a.out/'input.bc']);(a.out/'members').write_text('\n'.join(names)+'\n')
for n in names:run('extract-'+n,['llvm-extract-18','--func='+n,a.out/'input.bc','-o',a.out/(n+'.bc')])
(a.out/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str((a.out/(n+'.bc')).resolve())+'\n'for n in names))
texts={};reports={}
for arm,linker in [('before',a.before),('after',a.after)]:
 cmd=[linker.resolve(),'--compiled-units','--units',a.out/'units.tsv','--members',a.out/'members','--out',a.out/(arm+'.bc'),'--graph',a.out/(arm+'.tsv')]
 for n in names:cmd+=['--entry',n]
 log=run(arm,cmd);reports[arm]=set(re.findall(r'^scalar_object_writer (\S+) argument=0 extent=\d+ required=[01]$',log,re.M))
 expected=selected|self_selected|literal_selected|untrusted_selected|padding_selected|padding_preserved|empty_selected|empty_preserved|{'already_required','already_required_numeric'}
 expected|={'dereference_clear','self_dereference','literal_deref'}
 if arm=='after':expected|={'copy_loaded_pointer','empty_live','literal_loaded','self_external','copied_choice'}
 assert reports[arm]==expected,(arm,reports[arm]^expected)
 texts[arm]=run(arm+'-ir',['llvm-dis-18',a.out/(arm+'.bc'),'-o','-'])
 # LLVM compares actual instruction operands, blocks, flags and attributes;
 # changed debug preconditions do not stand for an executable transformation.
for n in names:
 if n in ['typed_caller','typed_clear_caller','typed_numeric_caller']:continue
 run('same-'+n,['llvm-diff-18',a.out/'before.bc',a.out/'after.bc',n])
def body(ir,name):return re.search(r'^define[^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',ir,re.M|re.S)[1]
assert '@required('not in body(texts['before'],'typed_caller')
assert '@required('not in body(texts['after'],'typed_caller') and 'store i64'in body(texts['after'],'typed_caller')
assert '@zero_pointer('not in body(texts['after'],'typed_clear_caller') and 'store ptr null'in body(texts['after'],'typed_clear_caller')
assert '@loaded_clear('not in body(texts['after'],'typed_numeric_caller') and 'store ptr null'in body(texts['after'],'typed_numeric_caller')
# Replay the actual compiled linker: no second strengthening or source rewrite.
for n in names:run('again-extract-'+n,['llvm-extract-18','--func='+n,a.out/'after.bc','-o',a.out/('again-'+n+'.bc')])
(a.out/'again-units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str((a.out/('again-'+n+'.bc')).resolve())+'\n'for n in names))
cmd=[a.after.resolve(),'--compiled-units','--units',a.out/'again-units.tsv','--members',a.out/'members','--out',a.out/'again.bc','--graph',a.out/'again.tsv']
for n in names:cmd+=['--entry',n]
assert 'scalar_object_writer 'not in run('again',cmd)
run('idempotent',['llvm-diff-18',a.out/'after.bc',a.out/'again.bc'])
summary=dict(controls=len(names),new_address_copy_profiles=5,existing_profiles=len(reports['before']),after_profiles=len(reports['after']),excluded_profiles=len(names)-len(reports['after']),source_bodies_unchanged=len(names)-3,typed_caller_store_exposed=3,idempotent=1,llvm_pointer_facts_added=0)
(a.out/'summary.json').write_text(json.dumps(summary,indent=2));print(summary)
