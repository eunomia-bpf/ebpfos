from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Numeric union views retain layout and grant no pointer interpretation."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections
SOURCE=r'''
typedef unsigned long word;
struct left { word flags; void *link; };
struct right { unsigned low,high; void *link; };
union common { struct left left; struct right right; };
struct record { union common data; word untouched; };
struct nested { struct record data[2]; };
struct const_alt { const word flags; void *link; };
struct tagged_alt { word flags __attribute__((btf_decl_tag("owner"))); void *link; };
struct bits_alt { unsigned low:3; unsigned rest:29; void *link; };
struct pointer_alt { void *flags; word tail; };
struct float_alt { double flags; void *link; };
struct frozen { union { struct left left; struct const_alt right; } data; };
struct tagged { union { struct left left; struct tagged_alt right; } data; };
struct bits { union { struct left left; struct bits_alt right; } data; };
struct address { union { struct left left; struct pointer_alt right; } data; };
struct fraction { union { struct left left; struct float_alt right; } data; };
struct owned_pointer { union { word number; void *pointer __attribute__((btf_decl_tag("owner"))); } data; };
struct tagged_pointer { union { word number; void __attribute__((btf_type_tag("kptr"))) *pointer; } data; };
struct rcu_pointer { union { word number; void __attribute__((btf_type_tag("rcu"))) *pointer; } data; };
struct narrow_pointer { union { unsigned number; void *pointer; } data; };
struct short_alt { union { struct left left; unsigned right; } data; };
struct long_numeric { word words[2]; };
struct short_pointer { union { struct long_numeric wide; void *short_view; } data; };
struct short_const { union { struct long_numeric wide; const unsigned short_view; } data; };
struct alias { union { const unsigned reader; unsigned writer; } data; word guard; };
union alias_value { const unsigned reader; unsigned writer; };
struct constant_alias { const union alias_value data; word guard; };
struct read_alias_only { union { const unsigned first; const word second; } data; };
struct const_pointer_alias { union { const void *const pointer; word writer; } data; };
struct owned_read_alias { union { const unsigned reader __attribute__((btf_decl_tag("owner"))); unsigned writer; } data; };
enum flags { zero,one };
struct enum_alias { union { const enum flags reader; enum flags writer; } data; };
struct short_owned { union { struct long_numeric wide; unsigned short_view __attribute__((btf_decl_tag("owner"))); } data; };
word common_word(struct record *p,word n) { p->data.left.flags+=n;return p->data.left.flags; }
word common_half(struct record *p,unsigned n) { p->data.right.high^=n;return p->data.right.high; }
word common_atomic(struct record *p,word n) { return __atomic_fetch_or(&p->data.left.flags,n,__ATOMIC_SEQ_CST); }
word common_volatile(volatile struct record *p,word n) { p->data.left.flags=n;return p->data.left.flags; }
word nested_word(struct nested *p,word n) { p->data[1].data.left.flags+=n;return p->data[1].data.left.flags; }
void pointer_bytes(struct record *p) { *(word *)&p->data.left.link=1; }
void crossing(struct record *p) { *(word *)((char *)&p->data+4)=1; }
void different_alt(struct address *p) { p->data.left.flags=1; }
word atomic_address(struct address *p,word n) { return __atomic_fetch_xor(&p->data.left.flags,n,__ATOMIC_SEQ_CST); }
word volatile_address(volatile struct address *p,word n) { p->data.left.flags^=n;return p->data.left.flags; }
void partial_address(struct address *p,unsigned n) { *(unsigned *)&p->data.left.flags=n; }
unsigned partial_atomic(struct narrow_pointer *p,unsigned n) { return __atomic_fetch_add(&p->data.number,n,__ATOMIC_SEQ_CST); }
unsigned partial_volatile(volatile struct narrow_pointer *p,unsigned n) { p->data.number^=n;return p->data.number; }
void beyond_numeric(struct narrow_pointer *p,unsigned n) { *(unsigned *)((char *)&p->data+4)=n; }
void partial_owned(struct owned_pointer *p,unsigned n) { *(unsigned *)&p->data.number=n; }
void partial_tagged(struct tagged_pointer *p,unsigned n) { *(unsigned *)&p->data.number=n; }
void partial_rcu(struct rcu_pointer *p,unsigned n) { *(unsigned *)&p->data.number=n; }
void partial_dereferenced(struct narrow_pointer *p,unsigned n) { p->data.number=n;*(unsigned *)*(void *volatile *)&p->data.pointer=1; }
void owned_pointer_alias(struct owned_pointer *p,word n) { p->data.number=n; }
void tagged_pointer_alias(struct tagged_pointer *p,word n) { p->data.number=n; }
void rcu_pointer_alias(struct rcu_pointer *p,word n) { p->data.number=n; }
void dereferenced_address(struct address *p,word n) { p->data.left.flags=n;*(unsigned *)*(void *volatile *)&p->data.right.flags=1; }
void frozen_alt(struct frozen *p) { p->data.left.flags=1; }
void owned_alt(struct tagged *p) { p->data.left.flags=1; }
void bitfield_alt(struct bits *p) { p->data.left.flags=1; }
void float_alt(struct fraction *p) { p->data.left.flags=1; }
void short_view(struct short_alt *p) { p->data.left.flags=1; }
word short_pointer_tail(struct short_pointer *p,word n) { p->data.wide.words[1]+=n;return p->data.wide.words[1]; }
void short_const_tail(struct short_const *p,word n) { p->data.wide.words[1]=n; }
void short_owned_tail(struct short_owned *p,word n) { p->data.wide.words[1]=n; }
void short_const_touched(struct short_const *p,word n) { p->data.wide.words[0]=n; }
unsigned alias_write(struct alias *p,unsigned n) { p->data.writer=n;return p->data.reader; }
unsigned alias_atomic(struct alias *p,unsigned n) { return __atomic_fetch_add(&p->data.writer,n,__ATOMIC_SEQ_CST); }
unsigned alias_volatile(volatile struct alias *p,unsigned n) { p->data.writer=n;return p->data.reader; }
void alias_clear(struct alias *p) { __builtin_memset(p,0,sizeof(*p)); }
void alias_enum(struct enum_alias *p) { p->data.writer=one; }
void alias_only(struct read_alias_only *p) { *(unsigned *)&p->data=1; }
void alias_const_union(struct constant_alias *p) { *(unsigned *)&p->data.writer=1; }
void alias_const_root(const struct alias *p) { ((struct alias *)p)->data.writer=1; }
void alias_pointer(struct const_pointer_alias *p) { p->data.writer=1; }
void alias_owned(struct owned_read_alias *p) { p->data.writer=1; }
void alias_outside(struct alias *p) { *((word *)(p+1))=1; }
void short_owned_touched(struct short_owned *p,word n) { p->data.wide.words[0]=n; }
void short_pointer_crossing(struct short_pointer *p) { *(word *)((char *)&p->data+4)=1; }
void short_one_past(struct short_pointer *p) { p->data.wide.words[2]=1; }
void optional(struct record *p) { if(p)p->data.left.flags=1; }
void const_root(const struct record *p) { ((struct record *)p)->data.left.flags=1; }
union root_numeric { word value; unsigned halves[2]; };
union root_bits { word value; struct { word low:3, rest:61; } bits; };
union root_owned { word value; void *pointer __attribute__((btf_decl_tag("owner"))); };
union root_tagged { word value; void __attribute__((btf_type_tag("kptr"))) *pointer; };
union root_float { word value; double number; };
union root_alias { const unsigned reader; unsigned writer; };
union root_pointer { word integer; void *begin; };
union opaque;
extern void unavailable(union root_numeric *);
union root_numeric *saved_root;
word root_common(union common *p,word n) { p->left.flags+=n;return p->left.flags; }
word root_numeric(union root_numeric *p,word n) { p->value^=n;return p->value; }
word root_bitfield(union root_bits *p,word n) { p->bits.low=n;return p->bits.rest; }
word root_atomic(union root_numeric *p,word n) { return __atomic_fetch_add(&p->value,n,__ATOMIC_SEQ_CST); }
word root_volatile(volatile union root_numeric *p,word n) { p->value=n;return p->value; }
unsigned root_read_alias(union root_alias *p,unsigned n) { p->writer=n;return p->reader; }
void root_forward(union root_numeric *p,word n) { root_numeric(p,n); }
void root_owned(union root_owned *p,word n) { p->value=n; }
void root_tagged(union root_tagged *p,word n) { p->value=n; }
void root_float(union root_float *p,word n) { p->value=n; }
void root_const(const union root_numeric *p,word n) { ((union root_numeric *)p)->value=n; }
void root_optional(union root_numeric *p,word n) { if(p)p->value=n; }
void root_escape(union root_numeric *p,word n) { p->value=n;saved_root=p; }
void root_unknown(union root_numeric *p,word n) { p->value=n;unavailable(p); }
void root_beyond(union root_numeric *p,word n) { ((word *)p)[1]=n; }
void root_opaque(union opaque *p,word n) { *(word *)p=n; }
void root_dereference(union root_pointer *p,word n) {
 p->integer=n;
 // Retain the pointer reload: forwarding n would test a different address graph.
 *(word *volatile)*(void *volatile *)&p->begin=1;
}
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE);(a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 common=['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-fno-delete-null-pointer-checks']
 run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc']);run('source-object',[*common,'-c',a.out/'source.c','-o',a.out/'source.o']);run('image',[*common,'-c',a.out/'unrelated.c','-o',a.out/'image.o'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 for before,after in [('source','typed'),('typed','twice')]:
  run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
  run(after+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(after+'.bc'),'-o',a.out/(after+'.o')])
 types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12};tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
 accepted=('common_word','common_half','common_atomic','common_volatile','nested_word','bitfield_alt',
           'pointer_bytes','short_view','short_pointer_tail','short_const_tail','short_owned_tail',
           'different_alt','atomic_address','volatile_address','partial_address',
           'partial_atomic','partial_volatile','short_pointer_crossing',
           'short_const_touched','alias_write','alias_atomic','alias_volatile','alias_clear','alias_enum',
           'root_common','root_numeric','root_bitfield','root_atomic','root_volatile',
           'root_read_alias','root_forward')
 excluded=('crossing','frozen_alt','owned_alt','float_alt',
           'optional','const_root','short_owned_touched',
           'short_one_past','beyond_numeric','partial_owned','partial_tagged','partial_rcu','partial_dereferenced',
           'owned_pointer_alias','tagged_pointer_alias','rcu_pointer_alias','dereferenced_address',
           'alias_only','alias_const_union','alias_const_root','alias_pointer','alias_owned','alias_outside',
           'root_owned','root_tagged','root_float','root_const','root_optional','root_escape',
           'root_unknown','root_beyond','root_opaque','root_dereference')
 for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
 # Required-memory inference can also annotate these source dereferences.
 before=sections((a.out/'source.o').read_bytes())[1]
 for name in ('typed','twice'):
  after=sections((a.out/(name+'.o')).read_bytes())[1];assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
 run('instructions',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
 assert assert_same_ir(a.out/'typed.bc', a.out/'twice.bc') is None
 ir=run('typed-ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
 assert 'atomicrmw or' in ir and 'seq_cst' in ir and 'load volatile' in ir and 'store volatile' in ir
 for line in ir.splitlines():
  if line.startswith('define ') and any('@'+name+'(' in line for name in accepted):assert 'nonnull' not in line and 'dereferenceable' not in line
 summary=dict(common_union_writers=len(accepted),other_source_views=len(excluded),identical_executable_bytes=True,atomic_and_volatile_preserved=True,idempotent=True,llvm_nonnull_added=False,stock_admission_claim=False,kvm_execution_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
