#!/usr/bin/env python3
"""Retained writer requirements survive extraction without granting effects."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct child { word value; };
struct outer { void *unused; struct child child; word tail; };
struct pointer_slot { void *value; };
struct qualified { const struct child child; };
struct tagged { struct child child __attribute__((btf_decl_tag("owner"))); };
struct child *saved;
extern void unavailable(word *p,word n);
__attribute__((noinline)) void scalar_writer(word *p,word n) { if(n&1)*p=n; }
__attribute__((noinline)) void record_writer(struct child *p,word n) { if(n&1)p->value=n; }
__attribute__((noinline)) void nullable_writer(struct child *p,word n) { if(p)p->value=n; }
void scalar_forward(word *p,word n) { scalar_writer(p,n); }
void record_forward(struct child *p,word n) { record_writer(p,n); }
void member_scalar(struct outer *p,word n) { scalar_writer(&p->tail,n); }
void member_record(struct outer *p,word n) { record_writer(&p->child,n); }
void pointer_bytes(struct pointer_slot *p,word n) { scalar_writer((word *)&p->value,n); }
void const_member(struct qualified *p,word n) { record_writer((struct child *)&p->child,n); }
void tagged_member(struct tagged *p,word n) { record_writer(&p->child,n); }
void oversized(struct child *p,word n) { record_writer((struct child *)((char *)p+4),n); }
void scalar_interior(word *p,word n) { scalar_writer((word *)((char *)p+1),n); }
void optional(struct child *p,word n) { if(p)record_writer(p,n); }
void optional_callee(struct child *p,word n) { nullable_writer(p,n); }
void unknown(word *p,word n) { unavailable(p,n); }
void escape(struct child *p,word n) { saved=p; record_writer(p,n); }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        commands.append(dict(argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
    root=Path(__file__).resolve().parents[1]
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs',
                                  '--libs','core','analysis','irreader','bitwriter','transformutils'],text=True).split()
    run('helper-build',['clang++-18',*flags,'-std=c++17','-O2',root/'idioms/writer_unit_test.cpp',
                        '-I'+str(root.parents[1]/'kernel/tools/lib'),'-l:libbpf.so.1',
                        '-lelf','-lz','-lzstd','-o',a.out/'helper'])
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks',
                  '-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    run('image',['clang-18','-target','bpf','-g','-c',a.out/'unrelated.c','-o',a.out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    accepted=('scalar_forward','record_forward','member_scalar','member_record')
    excluded=('pointer_bytes','const_member','tagged_member','oversized','scalar_interior',
              'optional','optional_callee','unknown','escape')
    for name in (*accepted,*excluded):
        directory=a.out/name;directory.mkdir(exist_ok=True)
        run(name+'-split',[a.out.resolve()/'helper','split',a.out/'source.bc',name,
                           directory/'full.bc',directory/'unit.bc'])
        run(name+'-typed',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
                           '-passes=ebpfos-btf-types,verify',directory/'unit.bc','-o',directory/'typed.bc'],env)
        for stem in ('unit','typed'):
            run(name+'-'+stem+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
                                        directory/(stem+'.bc'),'-o',directory/(stem+'.o')])
        run(name+'-instructions',['llvm-diff-18',directory/'unit.bc',directory/'typed.bc'])
        before=sections((directory/'unit.o').read_bytes())[1]
        after=sections((directory/'typed.o').read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
        types=btf_types(directory/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
        tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
        assert ((functions[name],'arg:nonnull',0) in tags)==(name in accepted),name
        ir=run(name+'-ir',['llvm-dis-18',directory/'typed.bc','-o','-'])
        definition=next(line for line in ir.splitlines() if line.startswith('define ') and '@'+name+'(' in line)
        assert 'nonnull' not in definition and 'dereferenceable' not in definition,definition
    # Malformed/inconsistent extents and interposable declarations supply none.
    unit=run('extent-source',['llvm-dis-18',a.out/'scalar_forward/unit.bc','-o','-'])
    assert '"ebpfos.scalar.writer.extent"="8"' in unit
    variants={'zero':unit.replace('"ebpfos.scalar.writer.extent"="8"','"ebpfos.scalar.writer.extent"="0"'),
              'wrong':unit.replace('"ebpfos.scalar.writer.extent"="8"','"ebpfos.scalar.writer.extent"="7"'),
              'overflow':unit.replace('"ebpfos.scalar.writer.extent"="8"','"ebpfos.scalar.writer.extent"="18446744073709551616"'),
              'conflict':unit.replace('"ebpfos.scalar.writer.extent"="8"','"ebpfos.scalar.writer.extent"="8" "ebpfos.record.writer.extent"="4"'),
              'interposable':unit.replace('declare dso_local','declare extern_weak')}
    for name,ir in variants.items():
        (a.out/(name+'.ll')).write_text(ir)
        run(name+'-variant',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
                            '-passes=ebpfos-btf-types,verify',a.out/(name+'.ll'),'-o',a.out/(name+'.bc')],env)
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
        types=btf_types(a.out/(name+'.o'));function=next(i for i,t in types.items() if t['kind']==12 and t['name']=='scalar_forward')
        assert not any(t['kind']==17 and t['target']==function and t['name']=='arg:nonnull' for t in types.values()),name
    summary=dict(contracts=len(accepted),excluded_views=len(excluded),excluded_descriptors=len(variants),
                 original_instructions_and_executable_bytes_retained=True,llvm_nonnull_added=False,
                 stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
