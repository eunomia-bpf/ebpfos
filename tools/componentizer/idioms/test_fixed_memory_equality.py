#!/usr/bin/env python3
"""Equality libcall semantics and closed unowned representation readers."""
import argparse, json, os, struct, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types

SIZES = (0, 1, 2, 3, 7, 8, 9, 15, 88, 1024)
HARNESS = r'''
#include "idioms/fixed_memory_equality.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
int main(int argc,char **argv) {
 llvm::LLVMContext c;llvm::SMDiagnostic e;auto m=llvm::parseIRFile(argv[1],e,c);
 if(!m)return 1;m->setModuleIdentifier("fixed-memory-equality");
 llvm::errs()<<"FIXED_EQUALITIES "<<ebpfos::lowerFixedMemoryEquality(*m)<<'\n';
 if(llvm::verifyModule(*m,&llvm::errs()))return 2;
 std::error_code ec;llvm::raw_fd_ostream s(argv[2],ec);if(ec)return 3;
 llvm::WriteBitcodeToFile(*m,s);return 0;
}
'''
CONTROLS = r'''
typedef unsigned long word;
extern int bcmp(const void *,const void *,word);
extern int memcmp(const void *,const void *,word);
extern void consume(word);
struct record { void *link; word value; };
struct owned { void *link __attribute__((btf_decl_tag("owner"))); word value; };
void compared_writer(struct record *p,const struct record *q) { if(bcmp(p,q,16))p->value=7; }
void full_word(struct record *p) { if(*(word *)&p->link)p->value=1; }
void partial_word(struct record *p) { if(*(unsigned *)&p->link)p->value=1; }
void owned_word(struct owned *p) { if(*(word *)&p->link)p->value=1; }
void address_word(struct record *p) { if(*(unsigned *)*(word *)&p->link)p->value=1; }
void escaped_word(struct record *p) { consume(*(word *)&p->link);p->value=1; }
void atomic_word(struct record *p) { if(__atomic_load_n((word *)&p->link,__ATOMIC_SEQ_CST))p->value=1; }
int ordered(const void *p,const void *q) { return memcmp(p,q,16)<0; }
int magnitude(const void *p,const void *q) { return bcmp(p,q,16); }
int dynamic(const void *p,const void *q,word n) { return bcmp(p,q,n)==0; }
int oversized(const void *p,const void *q) { return bcmp(p,q,1025)==0; }
__attribute__((no_builtin("bcmp"))) int disabled(const void *p,const void *q) { return bcmp(p,q,16)==0; }
'''

def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    commands = []
    def run(label, args, env=None):
        args = list(map(str, args)); r = subprocess.run(args, capture_output=True, text=True, env=env)
        commands.append(dict(argv=args, returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr); r.check_returncode()
        return r.stdout+r.stderr
    (a.out/'lower.cpp').write_text(HARNESS)
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs',
        'core', 'analysis', 'irreader', 'bitwriter'], text=True).split()
    run('build', ['clang++-18', '-O2', *flags, '-std=c++17', '-I'+str(Path(__file__).resolve().parents[1]),
        a.out/'lower.cpp', '-o', a.out/'lower'])
    declarations = 'typedef unsigned long word; extern int bcmp(const void *,const void *,word);\n'
    declarations += 'extern int memcmp(const void *,const void *,word);\n'
    definitions = '\n'.join(f'int equal_{n}(const void *a,const void *b){{return bcmp(a,b,{n})==0;}}' for n in SIZES)
    definitions += '\nint unequal(const void *a,const void *b){return memcmp(a,b,15)!=0;}\n'
    (a.out/'source.c').write_text(declarations+definitions)
    common = ['clang-18', '-O1', '-Xclang', '-disable-llvm-passes', '-g', '-fno-delete-null-pointer-checks', '-emit-llvm', '-c']
    run('source', [*common, a.out/'source.c', '-o', a.out/'raw.bc'])
    run('promote', ['opt-18', '-passes=mem2reg,verify', a.out/'raw.bc', '-o', a.out/'source.bc'])
    run('lower', [a.out.resolve()/'lower', a.out/'source.bc', a.out/'lowered.bc'])
    run('twice', [a.out.resolve()/'lower', a.out/'lowered.bc', a.out/'twice.bc'])
    run('idempotence', ['llvm-diff-18', a.out/'lowered.bc', a.out/'twice.bc'])
    assert 'FIXED_EQUALITIES 0' in (a.out/'twice.log').read_text()
    # Compare ordinary host executions only as a lowering diagnostic. Real
    # KVM execution of the cohort representative is reported separately.
    main_source = '#include <string.h>\n#include <stdio.h>\n' + '\n'.join(
        f'extern int equal_{n}(const void *,const void *);' for n in SIZES)
    main_source += '\nextern int unequal(const void *,const void *);\nint main(void){unsigned char a[1088],b[1088];unsigned checks=0;\n'
    main_source += 'for(unsigned align=0;align<8;++align)for(unsigned seed=0;seed<32;++seed){for(unsigned i=0;i<sizeof(a);++i)a[i]=b[i]=(i*17+seed)&255;\n'
    for n in SIZES:
        main_source += f'if(!equal_{n}(a+align,b+align))return 1;++checks;\n'
        if n:
            main_source += f'b[align+{n-1}]^=1;if(equal_{n}(a+align,b+align))return 2;++checks;b[align+{n-1}]^=1;\n'
    main_source += 'if(unequal(a+align,b+align))return 3;b[align+14]^=1;if(!unequal(a+align,b+align))return 4;checks+=2;}printf("checks=%u\\n",checks);return 0;}\n'
    (a.out/'main.c').write_text(main_source)
    for variant in ('source', 'lowered'):
        run(variant+'-build', ['clang-18', '-O2', a.out/(variant+'.bc'), a.out/'main.c', '-o', a.out/variant])
        run(variant+'-execute', [a.out.resolve()/variant])
    assert (a.out/'source-execute.log').read_text() == (a.out/'lowered-execute.log').read_text()
    # Native Linux can carry a real libc-named definition in the linked image.
    # The same enabled builtin rule must expose equality reads before a later
    # memory-argument ABI rewrite, while respecting explicit exclusions.
    builtin = '''
__attribute__((noinline,used)) int bcmp(const void *p,const void *q,word n) {
 const unsigned char *a=p,*b=q;
 for(word i=0;i<n;++i)if(a[i]!=b[i])return 1;
 return 0;
}
__attribute__((no_builtin("bcmp"))) int disabled_defined(const void *p,const void *q) {
 return bcmp(p,q,16)==0;
}
'''
    (a.out/'defined.c').write_text(declarations+builtin+definitions)
    run('defined-source', [*common, a.out/'defined.c', '-o', a.out/'defined-raw.bc'])
    run('defined-promote', ['opt-18', '-passes=mem2reg,verify', a.out/'defined-raw.bc',
        '-o', a.out/'defined-source.bc'])
    run('defined-lower', [a.out.resolve()/'lower', a.out/'defined-source.bc', a.out/'defined-lowered.bc'])
    defined_ir = run('defined-ir', ['llvm-dis-18', a.out/'defined-lowered.bc', '-o', '-'])
    for n in SIZES:
        assert '@bcmp(' not in defined_ir.split('@equal_'+str(n)+'(',1)[1].split('\n}',1)[0]
    assert '@bcmp(' in defined_ir.split('@disabled_defined(',1)[1].split('\n}',1)[0]
    for variant in ('source', 'lowered'):
        run('defined-'+variant+'-build', ['clang-18', '-O2', a.out/('defined-'+variant+'.bc'),
            a.out/'main.c', '-o', a.out/('defined-'+variant)])
        run('defined-'+variant+'-execute', [a.out.resolve()/('defined-'+variant)])
    assert (a.out/'defined-source-execute.log').read_text() == (a.out/'defined-lowered-execute.log').read_text()
    (a.out/'controls.c').write_text(CONTROLS)
    run('controls-source', [*common, '-target', 'bpf', '-mcpu=v3', a.out/'controls.c', '-o', a.out/'controls-raw.bc'])
    run('controls-promote', ['opt-18', '-passes=mem2reg,verify', a.out/'controls-raw.bc', '-o', a.out/'controls.bc'])
    (a.out/'image.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    run('image', ['clang-18', '-target', 'bpf', '-g', '-O2', '-c', a.out/'image.c', '-o', a.out/'image.o'])
    run('controls-types', ['opt-18', '-load-pass-plugin='+str(a.plugin.resolve()), '-passes=ebpfos-btf-types,verify',
        a.out/'controls.bc', '-o', a.out/'typed.bc'], dict(os.environ, EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve())))
    text = run('controls-ir', ['llvm-dis-18', a.out/'typed.bc', '-o', '-'])
    # LLVM BPF cannot select this deliberately excluded atomic load. Check
    # its untouched IR and lack of an argument contract before serializing
    # the other controls to BTF.
    atomic = next(line for line in text.splitlines() if line.startswith('define ') and '@atomic_word(' in line)
    debug = atomic.split('!dbg ',1)[1].split()[0]
    description = next(line for line in text.splitlines() if line.startswith(debug+' = '))
    assert 'annotations:' not in description
    assert 'load atomic i64' in text.split('@atomic_word(',1)[1].split('\n}',1)[0]
    run('controls-without-atomic', ['llvm-extract-18', '--delete', '--func=atomic_word', a.out/'typed.bc', '-o', a.out/'serializable.bc'])
    run('controls-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', a.out/'serializable.bc', '-o', a.out/'typed.o'])
    types = btf_types(a.out/'typed.o'); functions = {t['name']:i for i,t in types.items() if t['kind']==12}
    tags = {(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    for name in ('compared_writer', 'full_word'):
        assert (functions[name], 'arg:nonnull', 0) in tags, name
    for name in ('partial_word', 'owned_word', 'address_word', 'escaped_word'):
        assert (functions[name], 'arg:nonnull', 0) not in tags, name
    for name in ('ordered', 'magnitude', 'dynamic', 'oversized', 'disabled'):
        body = text.split('@'+name+'(',1)[1].split('\n}',1)[0]
        assert '@bcmp(' in body or '@memcmp(' in body, name
    for line in text.splitlines():
        if line.startswith('define ') and any('@'+n+'(' in line for n in ('compared_writer', 'full_word')):
            assert 'nonnull' not in line and 'dereferenceable' not in line
    summary = dict(equality_lengths=list(SIZES), host_checks=5376, defined_host_checks=5376,
        defined_builtin_lowered=True, disabled_defined_preserved=True, idempotent=True,
        writer_contracts=2, excluded_storage_views=5, excluded_result_forms=5,
        llvm_nonnull_added=False, stock_admission_claim=False, kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n'); print(json.dumps(summary))

if __name__ == '__main__': main()
