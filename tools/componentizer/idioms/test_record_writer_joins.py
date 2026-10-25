#!/usr/bin/env python3
"""Joined writable addresses retain the original object, layout and branches."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct record { word words[4]; };
struct other_layout { word words[4]; };
struct nested { struct record children[2]; };
struct mixed { word first; void *pointer; word last; };
struct tagged { word words[4] __attribute__((btf_decl_tag("owner"))); };
struct slots { void *pointers[2]; };
extern word arm_one(word);
extern word arm_two(word);
word *saved;
void select_write(struct record *p,word n) { word *q=n&1 ? p->words:p->words+2;*q=n; }
void select_read_write(struct record *p,word n) { word *q=n&1 ? p->words+1:p->words+3;*q+=n; }
void nested_write(struct nested *p,word n) { word *q=n&1 ? p->children[0].words+3:p->children[1].words;*q=n; }
void phi_write(struct record *p,word n) { word *q;if(n&1){q=p->words;n=arm_one(n);}else{q=p->words+2;n=arm_two(n);}*q=n; }
void volatile_write(struct record *p,word n) { volatile word *q=n&1 ? p->words:p->words+2;*q=n; }
void atomic_write(struct record *p,word n) { word *q=n&1 ? p->words:p->words+2;__atomic_fetch_add(q,n,__ATOMIC_RELAXED); }
void bounded_write(struct record *p,word n) { word *q=n&1 ? p->words+(n&3):p->words+2;*q=n; }
void null_arm(struct record *p,word n) { word *q=n&1 ? p->words:0;*q=n; }
void mixed_objects(struct record *p,struct record *other,word n) { word *q=n&1 ? p->words:other->words;*q=n; }
void mixed_offsets(struct record *p,struct record *other,word n) { word *q=n&1 ? p->words+1:other->words+3;*q=n; }
void mixed_volatile(struct record *p,struct record *other,word n) { volatile word *q=n&1 ? p->words:other->words;*q=n; }
void mixed_atomic(struct record *p,struct record *other,word n) { word *q=n&1 ? p->words:other->words;__atomic_fetch_add(q,n,__ATOMIC_RELAXED); }
void narrow_choices(struct record *p,struct record *other,unsigned char n,_Bool choose) { word *q=choose ? p->words:other->words;*q=n; }
void other_escape(struct record *p,struct record *other,word n) { saved=other->words;word *q=n&1 ? p->words:other->words;*q=n; }
void other_const(struct record *p,const struct record *other,word n) { word *q=n&1 ? p->words:(word *)other->words;*q=n; }
void other_layout(struct record *p,struct other_layout *other,word n) { word *q=n&1 ? p->words:other->words;*q=n; }
void other_nullable(struct record *p,struct record *other,word n) { if(other){word *q=n&1 ? p->words:other->words;*q=n;} }
void other_owned(struct record *p,struct tagged *other,word n) { word *q=n&1 ? p->words:other->words;*q=n; }
void other_outside(struct record *p,struct record *other,word n) { other->words[4]=n;word *q=n&1 ? p->words:other->words;*q=n; }
void outside(struct record *p,word n) { word *q=n&1 ? p->words:p->words+4;*q=n; }
void negative(struct record *p,word n) { word *q=n&1 ? p->words:p->words-1;*q=n; }
void unknown_index(struct record *p,word n) { word *q=n&1 ? p->words:p->words+n;*q=n; }
void escape(struct record *p,word n) { word *q=n&1 ? p->words:p->words+2;saved=q;*q=n; }
void const_view(const struct record *p,word n) { word *q=n&1 ? (word *)p->words:(word *)p->words+2;*q=n; }
void owned_view(struct tagged *p,word n) { word *q=n&1 ? p->words:p->words+2;*q=n; }
void crossed_pointer(struct mixed *p,word n) { word *q=n&1 ? &p->first:&p->last;*q=n; }
void pointer_slots(struct slots *p,word n) { void **q=n&1 ? p->pointers:p->pointers+1;*q=0; }
void nullable_root(struct record *p,word n) { if(p){word *q=n&1 ? p->words:p->words+2;*q=n;} }
void cyclic(struct record *p,word n) { word *q=p->words;do{*q++=n;}while(n--); }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--driver',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv,env=None,success=True):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env)
        commands.append(dict(argv=argv,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
        if success:r.check_returncode()
        else:assert r.returncode==2 and not (a.out/(label+'.bc')).exists(),label
        return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    # Preserve the actual PHI addresses emitted by Clang for these controls.
    # Ordinary InstCombine can first turn them into integer GEP indices, which
    # exercises the older bounded-index rule instead of this join rule.
    run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g',
        '-Xclang','-disable-llvm-passes','-fno-delete-null-pointer-checks',
        '-emit-llvm','-c',a.out/'source.c','-o',a.out/'unpromoted.bc'])
    run('promote',['opt-18','-passes=sroa,mem2reg,verify',a.out/'unpromoted.bc','-o',a.out/'source.bc'])
    (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    run('image',['clang-18','-target','bpf','-g','-c',a.out/'unrelated.c','-o',a.out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
            '-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
    run('unchanged-instructions',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
    for name in ('source','typed','twice'):
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    accepted=('select_write','select_read_write','nested_write','phi_write','volatile_write','atomic_write','bounded_write','pointer_slots',
        'mixed_objects','mixed_offsets','mixed_volatile','mixed_atomic','narrow_choices','crossed_pointer')
    excluded=('null_arm','outside','negative','unknown_index','escape','const_view',
        'owned_view','nullable_root','cyclic','other_escape','other_const','other_layout','other_nullable','other_owned','other_outside')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in ('mixed_objects','mixed_offsets','mixed_volatile','mixed_atomic','narrow_choices'):
        assert (functions[name],'arg:nonnull',1) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
    before=sections((a.out/'source.o').read_bytes())[1]
    for name in ('typed','twice'):
        after=sections((a.out/(name+'.o')).read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
    assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
    observed={}
    for name,fields in [('select_write',2),('select_read_write',2),('nested_write',2),('volatile_write',2),('pointer_slots',2),('mixed_objects',2),('narrow_choices',2),('nullable_root',2)]:
        log=run(name,[a.driver.resolve(),'--input',a.out/'source.bc','--entry',name,
            '--memory-input','--observation-start','0','--out',a.out/(name+'.bc')])
        assert 'WRITER_OBSERVATIONS fields='+str(fields)+' ' in (a.out/(name+'.log')).read_text(),name
        observed[name]=fields
        run(name+'-unit',['llvm-extract-18','--func='+name,a.out/(name+'.bc'),'-o',a.out/(name+'-cloned.bc')])
        run(name+'-original',['llvm-extract-18','--func='+name,a.out/'source.bc','-o',a.out/(name+'-original.bc')])
        run(name+'-unchanged',['llvm-diff-18',a.out/(name+'-original.bc'),a.out/(name+'-cloned.bc')])
    # A private non-NULL diagnostic domain does not confer a product contract
    # on nullable_root; its original guard and the exclusion above remain.
    for name in ('null_arm','outside','negative','unknown_index','escape','cyclic'):
        run(name,[a.driver.resolve(),'--input',a.out/'source.bc','--entry',name,
            '--memory-input','--out',a.out/(name+'.bc')],success=False)
    summary=dict(contracts=len(accepted),exclusions=len(excluded),exact_observations=observed,
        instructions_and_executable_bytes_unchanged=True,idempotent=True,
        stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
