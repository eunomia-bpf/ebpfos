from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Union pointer representations require a complete pointer view and unowned alternatives."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
SOURCE=r'''
typedef unsigned long word;
struct source { char *begin; };
struct alt { unsigned low:3, rest:29; word tail; };
struct report { union { char *begin; word integer; struct alt bits; } value; word untouched; };
struct nested { struct report record[2]; };
struct owned { union { char *begin; word integer __attribute__((btf_decl_tag("owner"))); } value; };
struct owner_tail { word value; word tail __attribute__((btf_decl_tag("owner"))); };
struct outside_owner { union { char *begin; struct owner_tail other; } value; };
struct type_owned { union { char __attribute__((btf_type_tag("owner"))) *begin; word integer; } value; };
struct rcu { union { char __attribute__((btf_type_tag("rcu"))) *begin; word integer; } value; };
struct frozen { union { char *begin; const word integer; } value; };
struct fraction { union { char *begin; double number; } value; };
struct numeric_only { union { word bits; unsigned halves[2]; } value; };
union overlap { char *begin; word integer; };
char *saved;
void selected_bits(const struct source *s,struct report *d,word n) {
    char *a=*(char *const volatile *)&s[0].begin,*b=*(char *const volatile *)&s[1].begin;
    d->value.begin=(n&1) ? a : b;
}
void null_selected(const struct source *s,struct report *d,word n) { d->value.begin=n ? s->begin : 0; }
void joined_bits(const struct source *s,struct report *d,word n) {
    char *p; if(n&1) { p=s[0].begin;__asm__ volatile("" : : : "memory"); }
    else { p=s[1].begin;__asm__ volatile("" : : : "memory"); }
    d->value.begin=p;
}
void loop_joined(const struct source *s,struct report *d,word n) {
    char *p=s->begin;
    for(word i=0;i<(n&3);++i)if(i&1)p=*(char *const volatile *)&s[1].begin;
    d->value.begin=p;
}
void mixed_incoming(const struct source *s,struct report *d,word n,char *p) { d->value.begin=n ? s->begin : p; }
void mixed_literal(const struct source *s,struct report *d,word n) { d->value.begin=n ? s->begin : (char *)3; }
void selected_owned(const struct source *s,struct owned *d,word n) { d->value.begin=n ? s[0].begin : s[1].begin; }
void selected_write(const struct source *s,struct report *d,word n) { char *p=n ? s[0].begin : s[1].begin;d->value.begin=p;*p=1; }
void selected_escaped(const struct source *s,struct report *d,word n) { char *p=n ? s[0].begin : s[1].begin;d->value.begin=p;saved=p; }

extern void consume(char *);
void copy_bits(const struct source *s,struct report *d) { d->value.begin=s->begin; }
void volatile_bits(const volatile struct source *s,volatile struct report *d) { d->value.begin=s->begin; }
void incoming(char *p,struct report *d) { d->value.begin=p; }
void nested_bits(const struct source *s,struct nested *d) { d->record[1].value.begin=s->begin+8; }
void incoming_owned(char *p __attribute__((btf_decl_tag("owner"))),struct report *d) { d->value.begin=p; }
void incoming_type_owned(char __attribute__((btf_type_tag("owner"))) *p,struct report *d) { d->value.begin=p; }
void type_owned_bits(char *p,struct type_owned *d) { d->value.begin=p; }
word incoming_followed(char *p,struct report *d) { d->value.begin=p;return *p; }
char *incoming_returned(char *p,struct report *d) { d->value.begin=p;return p; }
void incoming_escaped(char *p,struct report *d) { d->value.begin=p;saved=p; }
void incoming_unknown(char *p,struct report *d) { d->value.begin=p;consume(p); }
void owned_bits(const struct source *s,struct owned *d) { d->value.begin=s->begin; }
void outside_owned_bits(const struct source *s,struct outside_owner *d) { d->value.begin=s->begin; }
void rcu_bits(const struct source *s,struct rcu *d) { d->value.begin=s->begin; }
void rcu_null(const struct source *s,struct rcu *d) { d->value.begin=0; }
void frozen_bits(const struct source *s,struct frozen *d) { d->value.begin=s->begin; }
void float_bits(const struct source *s,struct fraction *d) { d->value.begin=s->begin; }
void undeclared_pointer(const struct source *s,struct numeric_only *d) { *(char **)&d->value=s->begin; }
void const_record(const struct source *s,const struct report *d) { ((struct report *)d)->value.begin=s->begin; }
void union_bits(const struct source *s,union overlap *d) { d->begin=s->begin; }
void partial_bits(const struct source *s,struct report *d) { *(char **)((char *)&d->value+4)=s->begin; }
void optional_bits(const struct source *s,struct report *d) { if(d)d->value.begin=s->begin; }
word followed_bits(const struct source *s,struct report *d) { d->value.begin=s->begin;return *d->value.begin; }
void dereferenced_write(const struct source *s,struct report *d) { d->value.begin=s->begin;*d->value.begin=1; }
void escaped_bits(const struct source *s,struct report *d) { char *bits=s->begin;saved=bits;d->value.begin=bits; }
void unknown_bits(const struct source *s,struct report *d) { char *bits=s->begin;consume(bits);d->value.begin=bits; }
char *returned_bits(const struct source *s,struct report *d) { char *bits=s->begin;d->value.begin=bits;return bits; }
'''

def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    common=['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks']
    run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    run('image',[*common,'-c',a.out/'unrelated.c','-o',a.out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',
                   a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
        run(after+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(after+'.bc'),'-o',a.out/(after+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    # Closed reads and returned representation bits are supported by the
    # existing saved-cursor ABI; they grant no authority through the output.
    accepted=('copy_bits','volatile_bits','incoming','nested_bits','incoming_followed','followed_bits','returned_bits','selected_bits','null_selected','joined_bits','loop_joined','union_bits')
    excluded=('incoming_owned','incoming_type_owned','type_owned_bits','incoming_returned','incoming_escaped','incoming_unknown','owned_bits','outside_owned_bits','rcu_bits','rcu_null','frozen_bits','float_bits','undeclared_pointer','const_record','partial_bits','optional_bits','dereferenced_write','escaped_bits','unknown_bits','mixed_incoming','mixed_literal','selected_owned','selected_write','selected_escaped')
    for name in accepted:assert (functions[name],'arg:nonnull',1) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',1) not in tags,name
    ir=run('typed-ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
    assert 'load volatile i64' in ir and 'store volatile ptr' in ir
    for line in ir.splitlines():
        if line.startswith('define ') and any('@'+name+'(' in line for name in accepted):
            assert 'nonnull' not in line and 'dereferenceable' not in line,line
    assert assert_same_ir(a.out/'typed.bc', a.out/'twice.bc') is None
    # Atomic pointer copies keep their original operations and do not gain
    # ordinary byte-memory writer requirements. LLVM-only: codegen is separate.
    (a.out/'atomic.c').write_text(SOURCE+r'''
void selected_atomic(const struct source *s,struct report *d,word n) { d->value.begin=n ? __atomic_load_n(&s[0].begin,__ATOMIC_RELAXED) : s[1].begin; }
void atomic_source(const struct source *s,struct report *d) { d->value.begin=__atomic_load_n(&s->begin,__ATOMIC_RELAXED); }
void atomic_dest(const struct source *s,struct owned *d) { __atomic_store_n(&d->value.begin,s->begin,__ATOMIC_RELAXED); }
''')
    run('atomic-source',[*common,'-emit-llvm','-c',a.out/'atomic.c','-o',a.out/'atomic.bc'])
    run('atomic-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',
                        a.out/'atomic.bc','-o',a.out/'atomic-typed.bc'],env)
    atom=run('atomic-ir',['llvm-dis-18',a.out/'atomic-typed.bc','-o','-'])
    original_atom=run('atomic-original-ir',['llvm-dis-18',a.out/'atomic.bc','-o','-'])
    operations=[line.strip().split(', !')[0] for line in original_atom.splitlines() if ' atomic ' in line]
    assert len(operations)==3
    assert operations==[line.strip().split(', !')[0] for line in atom.splitlines() if ' atomic ' in line]
    # The required ABI is retained as a custom descriptor before read lowering.
    for name in ('atomic_source','atomic_dest','selected_atomic'):
        line=next(line for line in atom.splitlines() if line.startswith('define ') and '@'+name+'(' in line)
        assert 'ebpfos.record.writer.extent' not in line,line
    summary=dict(output_contracts=len(accepted),excluded_output_views=len(excluded),excluded_atomic_copies=3,
                 volatile_operations_retained=True,idempotent=True,llvm_nonnull_added=False,
                 stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
