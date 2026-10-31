"""The compiler/JIT handoff retains exact x86 bytes and Linux patch records."""
import importlib.util
from pathlib import Path
import struct
import subprocess

from tools.aot.elf import ELF

FIXTURES = Path(__file__).with_name('fixtures')


def test_native_sequence_object(tmp_path):
    spec = importlib.util.spec_from_file_location('native_sequence_fixture',
                                                FIXTURES / 'native_sequence_object.py')
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    path = tmp_path / 'program.o'
    generator.build(path)
    assert path.read_bytes() == (FIXTURES / 'native-sequence-v1.bpf.elf').read_bytes()
    obj = ELF(path, machine=247)
    text = next(s.data for s in obj.sections if s.name == 'socket')
    assert struct.unpack_from('<BBhI', text) == (0x85, 0x50, 0, 0)
    section = next(s for s in obj.sections if s.name == '.bpf.native')
    assert section.header[2] == 0 and section.header[8] == 8
    data = section.data
    fields = struct.unpack_from('<IIHH7I4H4I', data)
    assert fields[:5] == (0x3151534e, len(data), 1, 64, 7)
    elf_offset, elf_size, bindings, binding_count, targets, target_count = fields[5:11]
    assert binding_count == target_count == 1
    assert struct.unpack_from('<HBBHH', data, bindings) == (0, 1, 64, 1, 0)
    assert struct.unpack_from('<Ii', data, targets) == (0, 1)
    nested = tmp_path / 'x86.o'
    nested.write_bytes(data[elf_offset:elf_offset + elf_size])
    native = ELF(nested)
    sections = {s.name: s for s in native.sections}
    assert sections['.text'].data.startswith(bytes.fromhex('4889f8'))  # RDI -> RAX
    assert bytes.fromhex('0faef0') in sections['.text'].data  # mfence
    assert sections['.altinstr_replacement'].data == bytes.fromhex('0faee8')
    assert len(sections['.altinstructions'].data) == 14
    assert len(sections['__jump_table'].data) == 16
    assert len(sections['__ex_table'].data) == 12
    names = {native.symbol_name(s) for s in native.symbols}
    assert {'__bpf_native_goto_0', 'native_sequence_test_key'} <= names
    for name in ('.text', '.altinstr_replacement', '.altinstructions', '__jump_table', '__ex_table'):
        assert name in sections
    for name in ('.altinstructions', '__jump_table', '__ex_table'):
        relocs = sections['.rela' + name]
        assert relocs.header[1] == 4 and len(relocs.data) >= 48
def test_native_entry_context_keeps_trust_and_helper_restrictions(tmp_path):
    """Exercise the real cold checker; the companion KVM test runs source code."""
    from tests.toolchain import ROOT, WORK, libbpf
    libbpf()
    # Keep the cold checker and native-entry predicate on their real headers.
    include = tmp_path/'linux'
    include.mkdir()
    (include/'bpf_native_abi.h').symlink_to(ROOT/'kernel/include/linux/bpf_native_abi.h')
    source = tmp_path/'context.c'
    source.write_text(r'''
#include <linux/bpf.h>
#include <stdbool.h>
#include <stdlib.h>
#include <assert.h>
typedef __u32 u32;
typedef __u8 u8;
typedef __s8 s8;
#define MAX_BPF_FUNC_ARGS 12
#define GFP_KERNEL 0
#define BPF_TAIL_CALL 0xf0
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define kvmalloc_array(n,s,f) calloc(n,s)
#define kvcalloc(n,s,f) calloc(n,s)
#define kvfree free
#define pr_warn(...) ((void)0)
struct bpf_prog;
struct bpf_prog_aux {
 struct bpf_prog **func; unsigned int func_cnt,real_func_cnt;
 bool exception_boundary,requires_rcu,tail_call_reachable,exception_cb,trusted_kernel;
 bool ebpfos_component,native_frame;
 void *priv_stack_ptr;
};
struct bpf_prog {struct bpf_prog_aux *aux; struct bpf_insn *insnsi;
 unsigned int len; bool jited; void (*bpf_func)(void);
 enum bpf_prog_type type; enum bpf_attach_type expected_attach_type;};
struct bpf_func_proto {void (*func)(void);};
static const struct bpf_func_proto *bpf_base_func_proto(enum bpf_func_id id, struct bpf_prog *p) {return NULL;}
static bool bpf_pseudo_func(const struct bpf_insn *p) {
 return p->code==(BPF_LD|BPF_IMM|BPF_DW)&&p->src_reg==BPF_PSEUDO_FUNC;
}
static void __bpf_call_base(void) {}
static void arch_bpf_timed_may_goto(void) {}
#include "kernel/kernel/ebpfos/function_native_context.h"
static void body(void) {}
int main(void) {
 struct bpf_insn insns[]={{.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_NATIVE_SEQ},
                         {.code=BPF_JMP|BPF_CALL,.imm=99}};
 struct bpf_prog_aux parent_aux={.func_cnt=2,.real_func_cnt=2,.trusted_kernel=true}, source_aux={};
 struct bpf_prog parent={.aux=&parent_aux}, source={.aux=&source_aux,.insnsi=insns,.len=1,.jited=true,.bpf_func=body};
 struct bpf_prog *functions[]={&parent,&source};parent_aux.func=functions;
 assert(entry_context(&parent,(unsigned long)body));
 assert(!entry_context_pure(&parent,(unsigned long)body));
 parent_aux.trusted_kernel=false;assert(!entry_context(&parent,(unsigned long)body));
 parent_aux.trusted_kernel=true;source_aux.requires_rcu=true;
 assert(!entry_context(&parent,(unsigned long)body));source_aux.requires_rcu=false;
 source.len=2;assert(!entry_context(&parent,(unsigned long)body));source.len=1;
 insns[0].src_reg=15;assert(!entry_context(&parent,(unsigned long)body));
 insns[0].src_reg=BPF_PSEUDO_NATIVE_SEQ;
 /* A native component is itself func_info[0], with no diagnostic caller. */
 struct bpf_prog *direct[]={&source};
 source_aux=(struct bpf_prog_aux){.func=direct,.func_cnt=1,.real_func_cnt=1,
  .trusted_kernel=true,.ebpfos_component=true,.native_frame=true};
 source.type=BPF_PROG_TYPE_TRACING;source.expected_attach_type=BPF_TRACE_REPLACE;
 assert(entry_context(&source,(unsigned long)body));
 assert(!entry_context_pure(&source,(unsigned long)body));
 source_aux.trusted_kernel=false;assert(!entry_context(&source,(unsigned long)body));
 return 0;
}
''')
    binary = tmp_path/'context'
    subprocess.run(['clang-18','-O2','-I'+str(tmp_path),'-I'+str(WORK/'uapi'),'-I'+str(ROOT),
                    source,'-o',binary],check=True)
    subprocess.run([binary],check=True)
