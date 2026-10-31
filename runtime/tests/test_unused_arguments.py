"""Actual verifier helper keeps ABI mappings and cached proof facts distinct."""
from pathlib import Path
import subprocess
from tests.toolchain import libbpf, kernel_headers
from runtime.tests.test_verifier_stack_masks import definition
ROOT=Path(__file__).resolve().parents[2]

def test_unused_argument_predicate(tmp_path):
    text=(ROOT/'kernel/kernel/bpf/btf.c').read_text()
    helper=definition(text,'static bool btf_type_is_modifier(')
    helper+=definition((ROOT/'kernel/include/linux/filter.h').read_text(),'static inline u32 bpf_arg_regno(')
    helper+=definition(text,'static bool btf_global_pointer_arg_unused(')
    (tmp_path/'unused_functions.h').write_text(helper)
    library=libbpf();executable=tmp_path/'unused'
    include=kernel_headers(tmp_path/'include', 'linux/bpf_native_abi.h')
    subprocess.run(['cc','-std=gnu11','-O2','-Wall','-Werror',
        '-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(include),'-I'+str(tmp_path),ROOT/'runtime/tests/unused_arguments_unit.c',library,
        '-lelf','-lz','-lzstd','-o',executable],check=True,capture_output=True,text=True)
    subprocess.run([executable],check=True)


def test_native_function_pointer_identity(tmp_path):
    """A symbol retains its FUNC; a field prototype cannot acquire that identity."""
    helper=definition((ROOT/'kernel/kernel/bpf/verifier.c').read_text(),
                      'static const struct btf_type *native_callable_proto(')
    source=tmp_path/'callable.c'
    source.write_text(r'''
#include <linux/btf.h>
#include <bpf/btf.h>
#include <assert.h>
#include <stdbool.h>
typedef __u32 u32;
#define btf_type_by_id btf__type_by_id
#define btf_type_is_func btf_is_func
#define btf_type_is_func_proto btf_is_func_proto
'''+helper+r'''
int main(void) {
 struct btf *btf=btf__new_empty();assert(btf);
 int word=btf__add_int(btf,"unsigned long",8,0);
 int proto=btf__add_func_proto(btf,word);btf__add_func_param(btf,"x",word);
 int first=btf__add_func(btf,"first",BTF_FUNC_GLOBAL,proto);
 int second=btf__add_func(btf,"second",BTF_FUNC_GLOBAL,proto);
 const struct btf_type *declaration,*type;
 type=native_callable_proto(btf,first,&declaration);
 assert(type==btf__type_by_id(btf,proto)&&declaration==btf__type_by_id(btf,first));
 type=native_callable_proto(btf,second,&declaration);
 assert(type==btf__type_by_id(btf,proto)&&declaration==btf__type_by_id(btf,second));
 type=native_callable_proto(btf,proto,&declaration);
 assert(type==btf__type_by_id(btf,proto)&&!declaration);
 assert(!native_callable_proto(btf,word,&declaration)&&!declaration);
 assert(!native_callable_proto(btf,9999,&declaration)&&!declaration);
 btf__free(btf);return 0;
}
''')
    library=libbpf();executable=tmp_path/'callable'
    subprocess.run(['clang-18','-O2','-Wall','-Werror',
                    '-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
                    source,library,'-lelf','-lz','-lzstd','-o',executable],check=True)
    subprocess.run([executable],check=True)


def test_native_scalar_tail_layout(tmp_path):
    header=(ROOT/'kernel/include/linux/bpf_native_abi.h').read_text()
    types=header[header.index('enum bpf_native_class'):header.index('struct bpf_native_arg bpf_native_tail_arg(')]
    source=(ROOT/'kernel/kernel/bpf/native_abi.h').read_text()
    functions=definition(source,'struct bpf_native_arg bpf_native_tail_arg(')
    functions+=definition(source,'int bpf_native_abi_tail(')
    test=tmp_path/'tail.c'
    test.write_text(r'''
#include <bpf/btf.h>
#include <assert.h>
#include <stdint.h>
#include <errno.h>
#include <stdbool.h>
typedef uint32_t u32;typedef uint8_t u8;typedef int8_t s8;
#define MAX_BPF_FUNC_ARGS 12
#define MAX_BPF_NATIVE_REG_ARGS 6
#define MAX_BPF_STACK 32768
#include "kernel/kernel/ebpfos/function_layout.h"
'''+types+functions+r'''
int main(void) {
 struct btf *btf=btf__new_empty();assert(btf);
 int word=btf__add_int(btf,"unsigned long",8,0);
 int proto=btf__add_func_proto(btf,word);btf__add_func_param(btf,"x",word);
 btf__add_func_param(btf,"",0);
 int full=btf__add_func(btf,"full",BTF_FUNC_GLOBAL,proto);
 btf__add_decl_tag(btf,"native:variadic_scalar_tail:u64,s64,u64",full,-1);
 struct bpf_native_abi abi={.next_reg=5,.stack_size=16,.tail_stack_start=16};
 assert(!bpf_native_abi_tail(btf,btf__type_by_id(btf,full),&abi));
 assert(abi.tail_count==3&&abi.stack_size==32&&abi.next_reg==5);
 struct bpf_native_arg arg=bpf_native_tail_arg(&abi,0);assert(arg.reg==5&&arg.size==8);
 arg=bpf_native_tail_arg(&abi,1);assert(arg.reg==-1&&arg.stack_offset==16&&arg.size==8);
 arg=bpf_native_tail_arg(&abi,2);assert(arg.reg==-1&&arg.stack_offset==24&&arg.size==8);
 abi=(struct bpf_native_abi){.next_reg=6,.stack_size=16,.tail_stack_start=16};
 assert(!bpf_native_abi_tail(btf,btf__type_by_id(btf,full),&abi)&&abi.stack_size==40);
 arg=bpf_native_tail_arg(&abi,0);assert(arg.reg==-1&&arg.stack_offset==16);
 abi=(struct bpf_native_abi){.next_reg=6,.stack_size=MAX_BPF_STACK};
 assert(bpf_native_abi_tail(btf,btf__type_by_id(btf,full),&abi)==-E2BIG);
 abi=(struct bpf_native_abi){.next_reg=1};
 assert(!bpf_native_abi_tail(btf,btf__type_by_id(btf,proto),&abi)&&!abi.tail_count);
 int narrow=btf__add_func(btf,"narrow",BTF_FUNC_GLOBAL,proto);
 btf__add_decl_tag(btf,"native:variadic_scalar_tail:s32,u64",narrow,-1);
 abi=(struct bpf_native_abi){.next_reg=5};
 assert(!bpf_native_abi_tail(btf,btf__type_by_id(btf,narrow),&abi));
 arg=bpf_native_tail_arg(&abi,0);assert(arg.reg==5&&arg.size==4);
 arg=bpf_native_tail_arg(&abi,1);assert(arg.reg==-1&&arg.size==8&&arg.stack_offset==0);
 btf__free(btf);return 0;
}
''')
    library=libbpf();binary=tmp_path/'tail'
    subprocess.run(['clang-18','-O2','-Wall','-Werror','-I'+str(ROOT),
                    '-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
                    test,library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_native_input_read_width(tmp_path):
    """Run the kernel's actual opcode classifier and register read check."""
    text=(ROOT/'kernel/kernel/bpf/verifier.c').read_text()
    helpers=definition(text,'bool bpf_is_reg64(')+definition(text,'static int __check_reg_arg(')
    source=tmp_path/'width.c'
    source.write_text(r'''
#include <linux/bpf.h>
#include <stdbool.h>
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
typedef uint32_t u32;typedef uint8_t u8;
#define BPF_REG_FP 10
#define BPF_REG_ARG_SP 11
#define BPF_REG_ARG_FP 14
#define NOT_INIT 0
#define SCALAR_VALUE 1
#define DEF_NOT_SUBREG 0
#define verbose(...) ((void)0)
enum bpf_reg_arg_type { SRC_OP, DST_OP, DST_OP_NO_MARK };
struct bpf_reg_state {int type,subreg_def;u8 native_input_bits;};
struct bpf_prog {struct bpf_insn *insnsi;};
struct bpf_verifier_env {struct bpf_prog *prog;int insn_idx;};
static void mark_reg_scratched(struct bpf_verifier_env *e,u32 n){}
static void mark_insn_zext(struct bpf_verifier_env *e,struct bpf_reg_state *r){}
static void mark_reg_unknown(struct bpf_verifier_env *e,struct bpf_reg_state *r,u32 n){r[n]=(struct bpf_reg_state){.type=SCALAR_VALUE};}
'''+helpers+r'''
int main(void) {
 struct bpf_insn insn={.code=BPF_ALU|BPF_MOV|BPF_X,.src_reg=2};
 struct bpf_prog prog={.insnsi=&insn};struct bpf_verifier_env env={.prog=&prog};
 struct bpf_reg_state regs[16]={[2]={.type=SCALAR_VALUE,.native_input_bits=32}};
 assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
 insn.code=BPF_ALU64|BPF_MOV|BPF_X;
 assert(__check_reg_arg(&env,regs,2,SRC_OP,0)==-EACCES);
 insn.off=32;assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
 insn.off=16;assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
 insn.off=0;insn.code=BPF_STX|BPF_MEM|BPF_W;
 assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
 insn.code=BPF_STX|BPF_MEM|BPF_DW;
 assert(__check_reg_arg(&env,regs,2,SRC_OP,0)==-EACCES);
 insn.code=BPF_JMP|BPF_CALL;insn.src_reg=BPF_PSEUDO_CALL;
 assert(__check_reg_arg(&env,regs,2,SRC_OP,0)==-EACCES);
 assert(!__check_reg_arg(&env,regs,2,SRC_OP,4));
 assert(__check_reg_arg(&env,regs,2,SRC_OP,8)==-EACCES);
 insn.src_reg=BPF_PSEUDO_KFUNC_CALL;
 assert(__check_reg_arg(&env,regs,2,SRC_OP,0)==-EACCES);
 assert(!__check_reg_arg(&env,regs,2,SRC_OP,4));
 assert(__check_reg_arg(&env,regs,2,SRC_OP,8)==-EACCES);
 regs[2].type=NOT_INIT;assert(__check_reg_arg(&env,regs,2,SRC_OP,4)==-EACCES);
 regs[2]=(struct bpf_reg_state){.type=SCALAR_VALUE};
 assert(!__check_reg_arg(&env,regs,2,SRC_OP,8));
 return 0;
}
''')
    binary=tmp_path/'width'
    library=libbpf()
    subprocess.run(['clang-18','-O2','-Wall','-Werror','-I'+str(library.parent.parent/'uapi'),
                    source,'-o',binary],check=True)
    subprocess.run([binary],check=True)
