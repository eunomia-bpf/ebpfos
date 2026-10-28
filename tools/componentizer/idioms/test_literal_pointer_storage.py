from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Literal pointer markers require complete mutable slots, not pointer authority."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types

SOURCE=r'''
typedef unsigned long word;
struct record { char *marker; word state; };
struct owned { char *marker __attribute__((btf_decl_tag("owner"))); };
struct frozen { char *const marker; };
union mixed { char *marker; word state; };
char object;
extern void note(word);
void literal(struct record *p) { p->marker=(char *)0x100; }
void selected(struct record *p,word n) { p->marker=n ? (char *)1 : 0; }
void joined(struct record *p,word n) {
    char *bits;
    if(n) {note(n);bits=(char *)0x100;} else {note(0);bits=(char *)0x200;}
    p->marker=bits;
}
void volatile_marker(volatile struct record *p,word n) { p->marker=n ? (char *)1 : 0; }
void integer_marker(struct record *p) { *(word *)&p->marker=0x100; }
void flag_from_slot(struct record *p) { p->marker=p->marker ? (char *)1 : 0; }
void incoming(struct record *p,char *v) { p->marker=v; }
void arbitrary_integer(struct record *p,word n) { p->marker=(char *)n; }
void selected_live(struct record *p,char *v,word n) { p->marker=n ? v : (char *)1; }
void global_address(struct record *p) { p->marker=&object; }
void partial(struct record *p) { *(unsigned *)&p->marker=1; }
void misaligned(struct record *p) { *(char **)((char *)&p->marker+1)=(char *)1; }
void qualified(struct frozen *p) { *(char **)p=(char *)1; }
void tagged(struct owned *p) { p->marker=(char *)1; }
void overlapping(union mixed *p) { p->marker=(char *)1; }
void optional(struct record *p) { if(p)p->marker=(char *)1; }
struct opaque {word words[2];};
struct owned_numeric {word bits __attribute__((btf_decl_tag("owner")));};
struct frozen_numeric {const word bits;};
struct short_numeric {unsigned bits;};
void scalar_marker(struct opaque *p) { *(char **)p=(char *)1; }
void scalar_selected(struct opaque *p,word n) { *(char **)&p->words[1]=n ? (char *)1 : 0; }
void scalar_volatile(struct opaque *p) { *(char *volatile *)p=(char *)0x100; }
void scalar_owned(struct owned_numeric *p) { *(char **)p=(char *)1; }
void scalar_frozen(struct frozen_numeric *p) { *(char **)p=(char *)1; }
void scalar_short(struct short_numeric *p) { *(char **)p=(char *)1; }
void scalar_outside(struct opaque *p) { *(char **)(p+1)=(char *)1; }
void scalar_unknown(struct opaque *p,word n) { *(char **)p=(char *)n; }
void scalar_global(struct opaque *p) { *(char **)p=&object; }
void scalar_optional(struct opaque *p) { if(p)*(char **)p=(char *)1; }
'''

def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    common=['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks']
    run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    run('source-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'source.bc','-o',a.out/'source.o'])
    (a.out/'image.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    run('image',[*common,'-c',a.out/'image.c','-o',a.out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',
                   a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
        run(after+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(after+'.bc'),'-o',a.out/(after+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    accepted=('literal','selected','joined','volatile_marker','integer_marker','flag_from_slot','incoming',
              'scalar_marker','scalar_selected','scalar_volatile')
    excluded=('arbitrary_integer','selected_live','global_address','partial','misaligned',
              'qualified','tagged','overlapping','optional','scalar_owned','scalar_frozen','scalar_short',
              'scalar_outside','scalar_unknown','scalar_global','scalar_optional')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
    original=run('source-ir',['llvm-dis-18',a.out/'source.bc','-o','-'])
    typed=run('typed-ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
    stores=lambda ir:[line.strip().split(', !')[0] for line in ir.splitlines() if line.strip().startswith('store ')]
    assert stores(original)==stores(typed)
    assert 'store volatile' in typed
    for line in typed.splitlines():
        if line.startswith('define ') and any('@'+name+'(' in line for name in accepted):
            assert 'nonnull' not in line and 'dereferenceable' not in line,line
    assert assert_same_ir(a.out/'typed.bc', a.out/'twice.bc') is None
    # Exercise both matching-image BTF and the source-layout fallback. The
    # latter used the unrelated image above; neither may erase storage tags.
    matching_env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'source.o').resolve()))
    run('matching-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',
                         a.out/'source.bc','-o',a.out/'matching.bc'],matching_env)
    run('matching-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'matching.bc','-o',a.out/'matching.o'])
    matched=btf_types(a.out/'matching.o');matched_functions={t['name']:i for i,t in matched.items() if t['kind']==12}
    matched_tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in matched.values() if t['kind']==17}
    for name in accepted:assert (matched_functions[name],'arg:nonnull',0) in matched_tags,name
    for name in excluded:assert (matched_functions[name],'arg:nonnull',0) not in matched_tags,name
    # An atomic marker store needs the atomic effect proof; no byte ABI is
    # supplied by this rule. Keep these controls explicitly at the LLVM level.
    (a.out/'atomic.c').write_text(SOURCE+'\nvoid atomic_marker(struct record *p) { __atomic_store_n(&p->marker,(char *)1,__ATOMIC_RELAXED); }\n')
    run('atomic-source',[*common,'-emit-llvm','-c',a.out/'atomic.c','-o',a.out/'atomic.bc'])
    run('atomic-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',
                        a.out/'atomic.bc','-o',a.out/'atomic-typed.bc'],env)
    atom=run('atomic-ir',['llvm-dis-18',a.out/'atomic-typed.bc','-o','-'])
    line=next(line for line in atom.splitlines() if line.startswith('define ') and '@atomic_marker(' in line)
    assert 'ebpfos.record.writer.extent' not in line
    original_atom=run('atomic-original-ir',['llvm-dis-18',a.out/'atomic.bc','-o','-'])
    operations=lambda ir:[line.strip().split(', !')[0] for line in ir.splitlines() if 'store atomic ' in line]
    assert len(operations(original_atom))==1 and operations(original_atom)==operations(atom)
    summary=dict(output_contracts=len(accepted),excluded_output_views=len(excluded),excluded_atomic_markers=1,
                 layouts=['source','matching_image'],stores_unchanged=True,volatile_operations_retained=True,idempotent=True,llvm_nonnull_added=False,
                 stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
