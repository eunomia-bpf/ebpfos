#!/usr/bin/env python3
"""Forwarded record writers retain exact source subobjects and byte operations."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct child { word value; };
struct outer { void *unused; struct child child; word tail; };
struct array { struct child children[3]; };
struct deep { word prefix; struct outer nested; };
struct other { word value; };
struct qualified { const struct child child; };
struct tagged { struct child child __attribute__((btf_decl_tag("owner"))); };
struct indirect { struct child *child; };
union overlap { struct child child; void *pointer; };
struct union_outer { union overlap member; };
struct child *saved;
extern void unavailable(struct child *p);
__attribute__((noinline)) void writer(struct child *p,word n) { p->value=n; }
__attribute__((noinline)) void nullable_writer(struct child *p,word n) { if(p)p->value=n; }
__attribute__((noinline)) void escaping_writer(struct child *p,word n) { saved=p; p->value=n; }
__attribute__((noinline)) word reader(struct child *p) { return p->value; }
void nested(struct outer *p,word n) { writer(&p->child,n); }
void array_child(struct array *p,word n) { writer(&p->children[2],n); }
void deep_child(struct deep *p,word n) { writer(&p->nested.child,n); }
void own_and_child(struct outer *p,word n) { p->tail=n; writer(&p->child,n); }
void tagged_child(struct tagged *p,word n) { writer(&p->child,n); }
void const_child(struct qualified *p,word n) { writer((struct child *)&p->child,n); }
void pointer_child(struct indirect *p,word n) { writer(p->child,n); }
void union_child(struct union_outer *p,word n) { writer(&p->member.child,n); }
void different_layout(struct other *p,word n) { writer((struct child *)p,n); }
void interior(struct outer *p,word n) { writer((struct child *)((char *)&p->child+4),n); }
void one_past(struct array *p,word n) { writer(&p->children[3],n); }
void nullable_child(struct outer *p,word n) { nullable_writer(&p->child,n); }
void escaping_child(struct outer *p,word n) { escaping_writer(&p->child,n); }
void unknown_child(struct outer *p,word n) { unavailable(&p->child); }
word readonly_child(struct outer *p) { return reader(&p->child); }
word configuration=3;
__attribute__((noinline)) void config_writer(struct child *p,word n) { configuration=n; p->value=n; }
word callee_global_write(struct outer *p,word n) { word old=configuration;config_writer(&p->child,n);return old; }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--driver',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        commands.append(dict(argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g',
        '-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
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
    accepted=('nested','array_child','deep_child','own_and_child')
    excluded=('tagged_child','const_child','pointer_child','union_child','different_layout',
              'interior','one_past','nullable_child','escaping_child','unknown_child','readonly_child')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
    before=sections((a.out/'source.o').read_bytes())[1]
    for name in ('typed','twice'):
        after=sections((a.out/(name+'.o')).read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
    assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
    if a.driver:
        run('direct-unit',[a.driver.resolve(),'--input',a.out/'source.bc','--entry','nested',
            '--memory-input','--out',a.out/'unit.bc'])
        run('unit-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
            '-passes=ebpfos-btf-types,verify',a.out/'unit.bc','-o',a.out/'unit-typed.bc'],env)
        run('unit-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/'unit-typed.bc','-o',a.out/'unit.o'])
        unit_types=btf_types(a.out/'unit.o')
        root=next(i for i,t in unit_types.items() if t['kind']==12 and t['name']=='nested')
        assert any(t['kind']==17 and t['target']==root and t['name']=='arg:nonnull' and
            struct.unpack('<i',t['payload'])[0]==0 for t in unit_types.values())
        # A shared debug-type mapping must preserve the actual caller/helper
        # source identity; cloning must preserve both original bodies.
        for source,output in [('source','original-bodies'),('unit','cloned-bodies')]:
            run(output,['llvm-extract-18','--func=nested','--func=writer',
                a.out/(source+'.bc'),'-o',a.out/(output+'.bc')])
        run('unchanged-bodies',['llvm-diff-18',a.out/'original-bodies.bc',a.out/'cloned-bodies.bc'])
        for entry in ('callee_global_write','unknown_child'):
            argv=list(map(str,[a.driver.resolve(),'--input',a.out/'source.bc','--entry',entry,
                '--memory-input','--out',a.out/(entry+'.bc')]))
            r=subprocess.run(argv,capture_output=True,text=True)
            commands.append(dict(argv=argv,returncode=r.returncode))
            (a.out/(entry+'.log')).write_text(r.stdout+r.stderr)
            assert r.returncode==2 and not (a.out/(entry+'.bc')).exists(),entry
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    summary=dict(contracts=len(accepted),exclusions=len(excluded),
        instructions_and_executable_bytes_unchanged=True,idempotent=True,
        direct_callee_bodies_checked=bool(a.driver),
        stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
