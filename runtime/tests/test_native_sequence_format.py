"""The compiler/JIT handoff retains exact x86 bytes and Linux patch records."""
from pathlib import Path
import subprocess


FIXTURES = Path(__file__).with_name('fixtures')


def test_native_entry_context_keeps_trust_and_helper_restrictions(tmp_path):
    """Exercise the real cold checker; the companion KVM test runs source code."""
    from tests.toolchain import ROOT, WORK, libbpf, kernel_headers
    libbpf()
    include = kernel_headers(tmp_path/'include', 'linux/bpf_native_abi.h')
    binary = tmp_path/'context'
    subprocess.run(['clang++-18', '-std=c++17', '-O2', '-I'+str(include),
                    '-I'+str(WORK/'uapi'),
                    ROOT/'tools/componentizer/component_link/test_native_entry_context.cpp',
                    '-o', binary], check=True)
    subprocess.run([binary], check=True)
    # Global and task-view entries must resolve the same recorded AOT site,
    # while only a real ftrace record acquires tracing ownership.
    from runtime.tests.test_verifier_stack_masks import definition
    resolver = definition((ROOT/'kernel/kernel/ebpfos/function_entries.c').read_text(),
                          'unsigned long bpf_entry_text_location(')
    source = tmp_path/'context.c'
    source.write_text(r'''
#include <assert.h>
#include <stdbool.h>
struct module {bool noinstr;};
static unsigned long trace, core, module_site;
static bool entry_module_noinstr(struct module *m, unsigned long a) {return m->noinstr;}
static unsigned long ebpfos_ftrace_entry(unsigned long a) {return trace;}
static unsigned long entry_native_location(unsigned long a, bool *c) {*c=true;return core;}
static unsigned long entry_module_native_location(struct module *m, unsigned long a, bool *c)
{*c=true;return module_site;}
''' + resolver + r'''
int main(void) {
 bool f=true,c=true;struct module module={};
 trace=104;core=204;module_site=304;
 assert(bpf_entry_text_location(0,100,&f,&c)==104 && f && !c);
 trace=0;
 assert(bpf_entry_text_location(0,200,&f,&c)==204 && !f && c);
 assert(bpf_entry_text_location(&module,300,&f,&c)==304 && !f && c);
 module.noinstr=true;trace=104;
 assert(!bpf_entry_text_location(&module,300,&f,&c) && !f && !c);
 trace=0;core=0;
 assert(!bpf_entry_text_location(0,100,&f,&c) && !f);
 return 0;
}
''')
    subprocess.run(['clang-18', '-O2', source, '-o', binary], check=True)
    subprocess.run([binary], check=True)
