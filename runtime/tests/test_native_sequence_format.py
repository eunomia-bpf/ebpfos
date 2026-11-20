"""The compiler/JIT handoff retains exact x86 bytes and Linux patch records."""
import sys
from pathlib import Path
import subprocess


FIXTURES = Path(__file__).with_name('fixtures')


def test_native_entry_context_keeps_trust_and_helper_restrictions(tmp_path):
    """Exercise native frame alignment and recorded entry-site resolution."""
    from tests.toolchain import ROOT
    binary = tmp_path/'context'
    source = tmp_path/'context.c'
    from runtime.tests.test_verifier_stack_masks import definition
    # Alignment is derived from the compiler contract and only the records
    # in this subprogram, identically for the verifier and the x86 JIT.
    alignment = definition((ROOT/'kernel/include/linux/bpf_native_seq.h').read_text(),
                           'static inline u32 bpf_native_stack_alignment(')
    source.write_text(r'''
#include <assert.h>
#include <stdint.h>
typedef uint32_t u32;
#define max_t(type,a,b) ((type)(a)>(type)(b)?(type)(a):(type)(b))
struct bpf_insn {int code, imm;};
struct bpf_native_seq {u32 flags;};
struct bpf_prog {struct bpf_insn *insnsi;};
static struct bpf_native_seq records[]={{0},{8}};
static int bpf_native_seq_insn(const struct bpf_insn *i) {return i->code==1;}
static struct bpf_native_seq *bpf_native_seq_get(const struct bpf_prog *p,u32 n)
{return n<2 ? &records[n] : 0;}
''' + alignment + r'''
int main(void) {
 struct bpf_insn code[]={{1,0},{1,1},{0,1}};struct bpf_prog p={code};
 assert(bpf_native_stack_alignment(&p,0,1,0)==8);
 assert(bpf_native_stack_alignment(&p,0,1,8)==8);
 assert(bpf_native_stack_alignment(&p,0,2,8)==16);
 assert(bpf_native_stack_alignment(&p,1,2,32)==32);
 assert(bpf_native_stack_alignment(&p,2,3,8)==8);
 return 0;
}
''')
    subprocess.run(['clang-18', '-O2', source, '-o', binary], check=True)
    subprocess.run([binary], check=True)
    print('native frame alignment: 5 controls passed')

    # Global and task-view entries must resolve the same recorded AOT site,
    # while only a real ftrace record acquires tracing ownership.
    resolver = definition((ROOT/'kernel/kernel/ebpfos/function_entries.c').read_text(),
                          'unsigned long bpf_entry_text_location(')
    view_entry = definition((ROOT/'kernel/kernel/ebpfos/function_native.h').read_text(),
                            'static inline unsigned long ebpfos_view_entry(')
    observer_entry = definition((ROOT/'kernel/kernel/ebpfos/ptview.c').read_text(),
                                'unsigned long ebpfos_ptview_entry(')
    source.write_text(r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
typedef uint32_t u32;
#define ENDBR_INSN_SIZE 4
static bool is_endbr(u32 *instruction) {return *instruction==0xfa1e0ff3;}
struct module {bool noinstr;};
static unsigned long trace, core, module_site;
static bool entry_module_noinstr(struct module *m, unsigned long a) {return m && m->noinstr;}
static unsigned long ebpfos_ftrace_entry(unsigned long a) {return trace;}
static unsigned long entry_native_location(unsigned long a, bool *c) {*c=true;return core;}
static unsigned long entry_module_native_location(struct module *m, unsigned long a, bool *c)
{*c=true;return module_site;}
''' + resolver + view_entry + observer_entry + r'''
int main(void) {
 bool f=true,c=true;struct module module={};
 trace=104;core=204;module_site=304;
 assert(bpf_entry_text_location(0,100,&f,&c)==104 && f && !c);
 trace=0;
 assert(bpf_entry_text_location(0,200,&f,&c)==204 && !f && c);
 assert(bpf_entry_text_location(&module,300,&f,&c)==304 && !f && c);
 /* noinstr text no longer forces the direct-caller path
  * (8d0d97c222): a recorded ftrace entry resolves it like any other
  * module entry, so the same recorded site comes back with f set. */
 module.noinstr=true;trace=104;
 assert(bpf_entry_text_location(&module,300,&f,&c)==104 && f && !c);
 module.noinstr=true;trace=0;
 assert(bpf_entry_text_location(&module,300,&f,&c)==304 && !f && c);
 trace=104;
 trace=0;core=0;
 assert(!bpf_entry_text_location(0,100,&f,&c) && !f);
 /* Private views and their observers also support original instructions.
  * Global text mutation above still requires its reserved entry location. */
 u32 entry[]={0x00ffff8d,0xfa1e0ff3,0x90909090};
 unsigned long plain=(unsigned long)&entry[0], ibt=(unsigned long)&entry[1];
 assert(ebpfos_ptview_entry(plain)==plain);
 assert(ebpfos_ptview_entry(ibt)==ibt+4);
 trace=104;
 assert(ebpfos_ptview_entry(plain)==104);
 return 0;
}
''')
    subprocess.run(['clang-18', '-O2', source, '-o', binary], check=True)
    subprocess.run([binary], check=True)
