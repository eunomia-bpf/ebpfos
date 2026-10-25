#!/usr/bin/env python3
"""Numeric address writes preserve bodies without granting pointer authority."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct record { word parent; void *left; void *right; word state[2]; };
struct owned { word parent __attribute__((btf_decl_tag("owner"))); };
struct constant { const word parent; };
union mixed { word parent; void *link; };
struct union_record { union mixed u; };
void self_parent(struct record *p) { p->parent=(word)p; p->left=&p->parent;p->right=&p->parent; }
void offset_parent(struct record *p) { p->parent=(word)&p->state[0];p->left=0; }
void flag_parent(struct record *p,word flag) { p->parent=(word)p|(flag&3); }
void masked_parent(struct record *p) { p->parent=(word)p&3; }
void compared_parent(struct record *p) { p->parent=(word)p!=0; }
void indexed_parent(struct record *p,word n) { p->state[n&1]=(word)p; }
void truncated_parent(struct record *p) { p->parent=(unsigned)(word)p; }
void other_record(struct record *p,struct record *q) { q->parent=(word)p;p->parent=0; }
void external(struct record *p) { extern void consume(word);consume((word)p);p->parent=0; }
void rebuild(struct record *p) { *(word *)((word)p^8)=1;p->parent=0; }
void indexed_address(struct record *p) { p->state[(word)p&1]=(word)p; }
void foreign_address(struct record *p,void *q) { p->parent=(word)q; }
void outside(struct record *p) { *(word *)(p+1)=(word)p; }
void unknown(struct record *p,word n) { *((word *)p+n)=(word)p; }
void owned(struct owned *p) { p->parent=(word)p; }
void immutable(struct constant *p) { *(word *)p=(word)p; }
void readonly(const struct record *p) { *(word *)p=(word)p; }
void union_slot(struct union_record *p) { p->u.parent=(word)p; }
void pointer_slot(struct record *p) { *(word *)&p->left=(word)p; }
void partial_pointer_slot(struct record *p) { *(unsigned *)&p->left=(word)p; }
void nullable(struct record *p) { if(p)p->parent=(word)p; }
'''


def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--memory-plugin',type=Path,required=True)
    p.add_argument('--driver',type=Path,required=True)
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
    # The baseline source object supplies the matching BTF layouts/prototypes.
    # No generated memory contract is present in this image.
    run('source-memory',['opt-18','-load-pass-plugin='+str(a.memory_plugin.resolve()),
        '-passes=ebpfos-memory-loops,verify',a.out/'source.bc','-o',a.out/'source-memory.bc'])
    run('source-image',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
        a.out/'source-memory.bc','-o',a.out/'source.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'source.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
            '-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
    run('unchanged-instructions',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
    for name in ('source','typed','twice'):
        # Equal ordinary LLVM memory lowering; no verifier claim here.
        run(name+'-memory',['opt-18','-load-pass-plugin='+str(a.memory_plugin.resolve()),
            '-passes=ebpfos-memory-loops,verify',a.out/(name+'.bc'),'-o',a.out/(name+'-memory.bc')])
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/(name+'-memory.bc'),'-o',a.out/(name+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    accepted=('self_parent','offset_parent','flag_parent','masked_parent','indexed_parent','truncated_parent','foreign_address')
    excluded=('other_record','external','rebuild','indexed_address','compared_parent','outside','unknown','owned','immutable','readonly','union_slot','pointer_slot','partial_pointer_slot','nullable')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
    before=sections((a.out/'source.o').read_bytes())[1]
    for name in ('typed','twice'):
        after=sections((a.out/(name+'.o')).read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
    assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
    # The same source proof must work without a corresponding image record.
    source_env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    run('source-layout',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
        '-passes=ebpfos-btf-types,verify',a.out/'source.bc','-o',a.out/'source-layout.bc'],source_env)
    run('source-layout-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
        a.out/'source-layout.bc','-o',a.out/'source-layout.o'])
    source_types=btf_types(a.out/'source-layout.o')
    source_functions={t['name']:i for i,t in source_types.items() if t['kind']==12}
    source_tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in source_types.values() if t['kind']==17}
    for name in accepted:assert (source_functions[name],'arg:nonnull',0) in source_tags,name
    for name in excluded:assert (source_functions[name],'arg:nonnull',0) not in source_tags,name
    run('source-layout-instructions',['llvm-diff-18',a.out/'source.bc',a.out/'source-layout.bc'])
    source_sections=sections((a.out/'source-layout.o').read_bytes())[1]
    assert all(data==source_sections[section][1] for section,(header,data) in before.items() if header[2]&4)
    (a.out/'atomic.c').write_text(SOURCE+'\nvoid atomic_parent(struct record *p) { __atomic_store_n(&p->parent,(word)p,__ATOMIC_SEQ_CST); }\n')
    run('atomic-source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks',
        '-emit-llvm','-c',a.out/'atomic.c','-o',a.out/'atomic.bc'])
    run('atomic-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
        '-passes=ebpfos-btf-types,verify',a.out/'atomic.bc','-o',a.out/'atomic-typed.bc'],source_env)
    (a.out/'check.cpp').write_text(r'''
#include "idioms/writable_source_record_arguments.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  llvm::LLVMContext context;llvm::SMDiagnostic error;
  auto module=llvm::parseIRFile(argv[1],error,context);if(!module)return 1;
  auto *function=module->getFunction("atomic_parent");if(!function)return 2;
  auto &argument=*function->getArg(0);
  return ebpfos::writableSourceRecordArgument(argument,ebpfos::scalarArgumentSource(argument)) ? 3 : 0;
}
''')
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs',
        '--libs','core','irreader','analysis'],text=True).split()
    run('check-build',['clang++-18',*flags,'-std=c++17',
        '-I'+str(Path(__file__).resolve().parents[1]),'-Ikernel/tools/lib','-Ikernel/tools/include',
        a.out/'check.cpp','-l:libbpf.so.1','-o',a.out/'check'])
    run('check',[a.out.resolve()/'check',a.out/'atomic.bc'])
    observations={}
    for name,fields in [('self_parent',3),('offset_parent',2)]:
        log=run(name,[a.driver.resolve(),'--input',a.out/'source.bc','--entry',name,
            '--memory-input','--out',a.out/(name+'.bc')])
        # run() returns stdout; diagnostics are saved in its log.
        assert 'WRITER_OBSERVATIONS fields='+str(fields)+' ' in (a.out/(name+'.log')).read_text(),name
        observations[name]=fields
        for source,target in [('source',name+'-original'),(name,name+'-cloned')]:
            run(target,['llvm-extract-18','--func='+name,a.out/(source+'.bc'),'-o',a.out/(target+'.bc')])
        run(name+'-unchanged',['llvm-diff-18',a.out/(name+'-original.bc'),a.out/(name+'-cloned.bc')])
    summary=dict(contracts=len(accepted),exclusions=len(excluded),source_contracts=len(accepted),source_exclusions=len(excluded),atomic_address_store_excluded_in_llvm=True,
        instructions_and_executable_bytes_unchanged=True,idempotent=True,
        observations=observations,stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
