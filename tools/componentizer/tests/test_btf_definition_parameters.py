#!/usr/bin/env python3
"""Native input descriptions survive unused-return elimination and WK naming."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
from tools.componentizer.tests.test_abi_frame_types import btf_types
from tools.componentizer.tests.test_elf_types import sections

SOURCE = r'''
char control_license[] __attribute__((section("license"),used)) = "GPL";
typedef unsigned long word;
struct list_head { struct list_head *next, *prev; };
struct request { word argument[5], result; };
#ifdef __BPF__
extern void *bpf_rdonly_cast(const void *,unsigned int) __attribute__((section(".ksyms")));
static const struct list_head *borrow(const struct list_head *p) {
 return bpf_rdonly_cast(p,__builtin_btf_type_id(*(struct list_head *)0,1));
}
#else
static const struct list_head *borrow(const struct list_head *p) { return p; }
#endif
__attribute__((noinline)) word observed_input(const struct list_head *head,word *out) {
 *out=(head->next==head) + 3*(head->prev==0);
 return *out ^ 19;
}
__attribute__((noinline,section("syscall"))) int __v_scalar_driver(struct request *r) {
 struct list_head head,other;
 word seed=r->argument[0],salt=r->argument[1],value;
 other.next=&head; other.prev=0;
 head.next=(seed&1)? &head : &other;
 struct list_head *volatile chosen=0;
 if(salt&1) chosen=&other;
 head.prev=chosen;
 observed_input(borrow(&head),&value);
 r->result=value+seed*17+salt;
 head.next=0;
 observed_input(borrow(&head),&value);
 r->argument[0]=value;
 head.next=&head;head.prev=0;
 observed_input(borrow(&head),&value);
 r->argument[1]=value;
 return 0;
}
'''

PREPARE = r'''
#include "whole_kernel/btf_function_names.h"
#include "component_link/value_debug.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
using namespace llvm;
int main(int argc,char **argv) {
 LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 1;
 for(Function&f:*m)if(!f.isDeclaration()) {
  f.setLinkage(GlobalValue::ExternalLinkage);f.setDSOLocal(true);
  ebpfos::normalizeDebugLinkage(f);component_link::normalizeVoidResultABI(f);
 }
 StringRef mode=argc>3?argv[3]:"encoded";
 if(mode!="plain")wk::nameBtfFunctions(*m);
 auto*f=m->getFunction("observed_input");
 if(mode=="missing")f->setSubprogram(nullptr);
 if(mode=="scope" || mode=="linkage") {
  auto*s=f->getSubprogram();std::string n=mode=="scope"?wk::btfFunctionName("unrelated"):s->getName().str();
  auto*r=DISubprogram::getDistinct(c,s->getScope(),n,mode=="scope"?n:"unrelated",s->getFile(),s->getLine(),s->getType(),s->getScopeLine(),s->getContainingType(),s->getVirtualIndex(),s->getThisAdjustment(),s->getFlags(),s->getSPFlags(),s->getUnit(),s->getTemplateParams(),s->getDeclaration(),nullptr,s->getThrownTypes(),s->getAnnotations(),s->getTargetFuncName());
  ebpfos::rebaseDebugSubprogram(*f,r);
 }
 if(mode=="source") {
  auto*s=f->getSubprogram();SmallVector<Metadata*,4> types;
  for(auto*x:s->getType()->getTypeArray())types.push_back(x);
  DIBuilder d(*m,true);types[1]=d.createPointerType(nullptr,64);
  auto*r=MDNode::replaceWithDistinct(s->clone());ebpfos::rebaseDebugSubprogram(*f,r);
  r->replaceType(DISubroutineType::get(c,r->getType()->getFlags(),r->getType()->getCC(),d.getOrCreateTypeArray(types).get()));d.finalize();
 }
 if(verifyModule(*m,&errs()))return 2;
 std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 3;WriteBitcodeToFile(*m,out);
}
'''

def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--baseline-plugin', type=Path)
    parser.add_argument('--abi-plugin', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True, env=env)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    source = a.out / 'control.c'
    source.write_text(SOURCE)
    run('source', ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-delete-null-pointer-checks',
                   '-emit-llvm', '-c', source, '-o', a.out / 'control.bc'])
    run('reference', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                      a.out / 'control.bc', '-o', a.out / 'reference.o'])
    # This actual LLVM transformation drops the unobserved result only; the
    # separate native oracle uses the original source and observes output data.
    run('dead-result', ['opt-18', '-internalize-public-api-list=__v_scalar_driver',
                        '-passes=internalize,deadargelim,verify', a.out / 'control.bc',
                        '-o', a.out / 'void-control.bc'])
    text = run('dead-result-ir', ['llvm-dis-18', a.out / 'void-control.bc', '-o', '-'])
    assert 'define internal void @observed_input(' in text
    helper = a.out / 'prepare-control.cpp'
    helper.write_text(PREPARE)
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
                                      '--libs', 'core', 'irreader', 'bitwriter'], text=True).split()
    root = Path(__file__).resolve().parents[1]
    run('helper', ['clang++-18', *flags, '-std=c++17', '-O2', '-I' + str(root),
                    helper, '-o', a.out / 'prepare-control'])
    env = dict(os.environ, EBPFOS_TYPE_BTF=str((a.out / 'reference.o').resolve()))
    reports = []
    for mode in ('plain', 'encoded', 'missing', 'scope', 'linkage', 'source'):
        target = a.out / (mode + '.bc')
        run(mode + '-prepare', [a.out / 'prepare-control', a.out / 'void-control.bc', target, mode])
        stats = json.loads(run(mode + '-types', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                          '-passes=ebpfos-btf-call-types,verify', target, '-o', a.out / (mode + '-typed.bc')], env))
        run(mode + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                               a.out / (mode + '-typed.bc'), '-o', a.out / (mode + '.o')])
        types = btf_types(a.out / (mode + '.o'))
        funcs = {i:t['name'] for i,t in types.items() if t['kind']==12}
        name = 'observed_input' if mode=='plain' else '__wk_btf_' + 'observed_input'.encode().hex()
        if mode=='scope': name = '__wk_btf_' + 'unrelated'.encode().hex()
        found = {(t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values()
                 if t['kind']==17 and funcs.get(t['target'])==name}
        described = ('arg:untrusted',0) in found or ('arg:nonnull',0) in found
        if mode in ('plain','encoded'):
            assert described, (mode,found,stats)
        else:
            assert ('arg:untrusted',0) not in found, (mode,found,stats)
        assert not any(n=='arg:trusted' for n,_ in found)
        repeat = json.loads(run(mode + '-repeat', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                              '-passes=ebpfos-btf-call-types,verify', a.out / (mode + '-typed.bc'),
                              '-o', a.out / (mode + '-twice.bc')], env))
        assert repeat['call_parameters']==0, (mode,repeat)
        run(mode + '-before', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                               target, '-o', a.out / (mode + '-before.o')])
        before = sections((a.out / (mode + '-before.o')).read_bytes())[1]
        after = sections((a.out / (mode + '.o')).read_bytes())[1]
        bytes_unchanged = all(data==after[n][1] for n,(h,data) in before.items() if h[2]&4)
        if mode in ('plain','encoded'):
            assert bytes_unchanged, mode
        if a.baseline_plugin and mode in ('plain','encoded'):
            old = a.out / (mode + '-baseline.bc')
            run(mode + '-baseline', ['opt-18', '-load-pass-plugin=' + str(a.baseline_plugin.resolve()),
                                    '-passes=ebpfos-btf-call-types,verify', target, '-o', old], env)
            run(mode + '-baseline-object', ['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
                                           old,'-o',a.out/(mode+'-baseline.o')])
            previous = btf_types(a.out/(mode+'-baseline.o'))
            previous_names = {i:t['name'] for i,t in previous.items() if t['kind']==12}
            assert not any(t['kind']==17 and t['name']=='arg:untrusted' and
                           previous_names.get(t['target'])==name and
                           struct.unpack('<i',t['payload'])[0]==0 for t in previous.values())
        reports.append(dict(case=mode, native_input_tag=described, executable_bytes_unchanged=bytes_unchanged))
    if a.abi_plugin:
        # Native kfunc imports keep their actual pointer ABI. Ordinary compiled
        # declarations still use the independently checked scalar result ABI.
        abi_source = a.out/'imports.c'
        abi_source.write_text('extern void *native_pointer(unsigned long) __attribute__((section(".ksyms")));\n'
                              'extern void *compiled_pointer(unsigned long);\n'
                              'unsigned long uses(unsigned long n) { return (unsigned long)native_pointer(n)+(unsigned long)compiled_pointer(n); }\n')
        run('imports-source',['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',abi_source,'-o',a.out/'imports.bc'])
        run('imports-abi',['opt-18','-load-pass-plugin='+str(a.abi_plugin.resolve()),
                           '-passes=ebpfos-abi-debug,verify',a.out/'imports.bc','-o',a.out/'imports-abi.bc'])
        run('imports-instructions',['llvm-diff-18',a.out/'imports.bc',a.out/'imports-abi.bc'])
        run('imports-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'imports-abi.bc','-o',a.out/'imports.o'])
        ts=btf_types(a.out/'imports.o')
        for name,kind in [('native_pointer',2),('compiled_pointer',1)]:
            f=next(t for t in ts.values() if t['kind']==12 and t['name']==name)
            assert ts[ts[f['target']]['target']]['kind']==kind, (name,ts)
        reports.append(dict(case='native-versus-compiled-import', native_pointer_return_preserved=True, compiled_scalar_return_preserved=True))
    # A scalar read after a pointer PHI/select preserves each source field's
    # layout independently. Pointer cells and escapes supply no such
    # read-only nominal contract.
    shape = 'struct item { long value; struct item *next; };\n'
    (a.out/'choice-image.c').write_text(shape+'long item_type(struct item *p){return p->value;}\n')
    run('choice-image',['clang-18','-target','bpf','-O1','-g','-c',a.out/'choice-image.c','-o',a.out/'choice-image.o'])
    choice_env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'choice-image.o').resolve()))
    choice_env.pop('EBPFOS_NATIVE_SET',None)
    choices=[
        ('select', 'struct item *next=*(struct item *volatile *)&p->next; long *slot=which ? &next->value : other; return *slot;', True),
        ('phi', 'long *slot; if(which){left();slot=&p->next->value;}else{right();slot=other;} return *slot;', True),
        ('pointer-cell', 'long *slot=which ? (long *)&p->next : other; return *slot;', False),
        ('escape', 'long *slot=which ? &p->next->value : other; return unknown(slot);', False),
    ]
    for label,body,expected in choices:
        folder=a.out/('choice-'+label);folder.mkdir(exist_ok=True)
        (folder/'source.c').write_text(shape+'extern void left(void),right(void); extern long unknown(long *);\n'
            'long choice_root(struct item *p __attribute__((btf_decl_tag("arg:nonnull"))),long *other,int which){'+body+'}\n')
        run(label+'-source',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',folder/'source.c','-o',folder/'before.bc'])
        ir=run(label+'-ir',['llvm-dis-18',folder/'before.bc','-o','-'])
        assert ('select i1' in ir if label=='select' else 'phi ptr' in ir or 'select i1' in ir),(label,ir)
        run(label+'-type',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-object-types,verify',folder/'before.bc','-o',folder/'after.bc'],choice_env)
        run(label+'-body',['llvm-diff-18',folder/'before.bc',folder/'after.bc','choice_root'])
        for arm in ('before','after'):
            run(label+'-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/(arm+'.bc'),'-o',folder/(arm+'.o')])
        types=btf_types(folder/'after.o');names={i:t['name'] for i,t in types.items() if t['kind']==12}
        described=any(t['kind']==17 and t['name']=='arg:untrusted' and names.get(t['target'])=='choice_root'
            and struct.unpack('<i',t['payload'])[0]==0 for t in types.values())
        assert described==expected,(label,described)
        before=sections((folder/'before.o').read_bytes())[1];after=sections((folder/'after.o').read_bytes())[1]
        assert {n:d for n,(h,d) in before.items() if h[2]&4}=={n:d for n,(h,d) in after.items() if h[2]&4},label
        reports.append(dict(case='scalar-address-'+label, native_input_tag=described, executable_bytes_unchanged=True))
    (a.out / 'summary.json').write_text(json.dumps(dict(cases=reports, stock_admission_claim=False),indent=2)+'\n')
    print(json.dumps(reports))
