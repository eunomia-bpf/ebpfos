"""Actual verifier helper keeps ABI mappings and cached proof facts distinct."""
from pathlib import Path
import subprocess
from tests.toolchain import libbpf, kernel_headers
from runtime.tests.test_verifier_stack_masks import definition
ROOT=Path(__file__).resolve().parents[2]

def test_unused_argument_predicate(tmp_path):
    text=(ROOT/'kernel/kernel/bpf/btf.c').read_text()
    helper=definition(text,'static bool btf_type_is_modifier(')
    helper+=definition(text,'static bool btf_is_dynptr_ptr(')
    helper+=definition((ROOT/'kernel/include/linux/filter.h').read_text(),'static inline u32 bpf_arg_regno(')
    helper+=definition(text,'static bool btf_global_pointer_arg_unused(')
    helper+=definition(text,'static bool btf_native_opaque_arg(')
    helper+=definition(text,'static bool btf_native_func_arg(')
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
    functions+=definition(source,'u32 bpf_native_result_bytes(')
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
#define BIT(n) (1U << (n))
#define min(a,b) ((a)<(b)?(a):(b))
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
 abi=(struct bpf_native_abi){.result_words=2,.result_word_mask=3};
 assert(bpf_native_result_bytes(&abi,11,0)==8);
 assert(bpf_native_result_bytes(&abi,11,1)==3);
 assert(!bpf_native_result_bytes(&abi,11,2));
 abi=(struct bpf_native_abi){.result_words=1,.result_word_mask=2};
 assert(bpf_native_result_bytes(&abi,12,0)==4);
 abi=(struct bpf_native_abi){.result_words=1,.result_word_mask=1};
 assert(bpf_native_result_bytes(&abi,3,0)==3);
 abi.result_buffer=true;assert(!bpf_native_result_bytes(&abi,24,0));
 abi=(struct bpf_native_abi){};assert(!bpf_native_result_bytes(&abi,0,0));
 btf__free(btf);return 0;
}
''')
    library=libbpf();binary=tmp_path/'tail'
    subprocess.run(['clang-18','-O2','-Wall','-Werror','-I'+str(ROOT),
                    '-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
                    test,library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


    # Exercise the actual scalar-record call checker with one NO_CLASS word.
    # The surrounding verifier services supply storage, not another checker.
    record_helper=definition((ROOT/'kernel/kernel/bpf/verifier.c').read_text(),
                             'static int native_scalar_record_arg(')
    source=tmp_path/'record.c'
    source.write_text(r"""
#include <stdbool.h>
#include <stdint.h>
#include <assert.h>
#include <errno.h>
#include <string.h>
typedef uint32_t u32;typedef uint8_t u8;typedef int8_t s8;typedef int64_t s64;
#define MAX_BPF_FUNC_ARGS 12
#define BPF_REG_ARG_SP 11
#define BIT(n) (1U << (n))
#define PTR_TO_STACK 2
#define SCALAR_VALUE 1
#define STACK_MISC 1
#define STACK_ZERO 2
#define STACK_SPILL 3
#define STACK_NATIVE_PADDING 4
struct btf;
struct tnum {uint64_t value,mask;};
struct bpf_reg_state {unsigned type;struct tnum var_off;};
struct bpf_stack_state {unsigned char slot_type[8];struct bpf_reg_state spilled_ptr;};
struct bpf_func_state {unsigned subprogno;struct bpf_reg_state regs[16];struct bpf_stack_state stack[4];};
struct bpf_subprog_info {bool native_frame;u32 native_arg_out;};
struct bpf_verifier_env {struct bpf_subprog_info subprog_info[1];struct bpf_func_state frame;};
static struct bpf_func_state *cur_func(struct bpf_verifier_env *env) {return &env->frame;}
static struct bpf_reg_state *cur_regs(struct bpf_verifier_env *env) {return env->frame.regs;}
static struct bpf_func_state *bpf_func(struct bpf_verifier_env *env,struct bpf_reg_state *reg) {(void)reg;return &env->frame;}
static bool tnum_is_const(struct tnum value) {return !value.mask;}
static int check_stack_access_within_bounds(struct bpf_verifier_env *env,u32 reg,u32 off,u32 size,int access) {
 (void)env;(void)reg;(void)off;(void)size;(void)access;return 0;
}
#define BPF_READ 0
"""+types+r"""
static int native_record_arg(struct bpf_verifier_env *env,struct btf *btf,const struct bpf_native_arg *arg,bool global,bool checked_entry) {
 (void)env;(void)btf;(void)arg;(void)global;(void)checked_entry;return -ENOSYS;
}
"""+record_helper+r"""
int main(void) {
 struct bpf_verifier_env env={.subprog_info={{.native_frame=true,.native_arg_out=24}}};
 struct bpf_native_arg arg={.reg=-1,.size=16,.words=1,.word_mask=2,.stack_offset=8};
 env.frame.regs[11]=(struct bpf_reg_state){.type=PTR_TO_STACK,.var_off={.value=(uint64_t)-24}};
 memset(env.frame.stack[0].slot_type,STACK_MISC,8);
 memset(env.frame.stack[1].slot_type,STACK_NATIVE_PADDING,8);
 assert(!native_scalar_record_arg(&env,0,&arg,true));
 assert(native_scalar_record_arg(&env,0,&arg,false)==-EACCES);
 arg.word_mask=1;assert(native_scalar_record_arg(&env,0,&arg,true)==-EACCES);
 arg.word_mask=0;assert(native_scalar_record_arg(&env,0,&arg,true)==-EACCES);
 arg.word_mask=2;env.frame.stack[0].slot_type[0]=STACK_SPILL;
 env.frame.stack[0].spilled_ptr.type=PTR_TO_STACK;
 assert(native_scalar_record_arg(&env,0,&arg,true)==-EACCES);
 env.frame.stack[0].spilled_ptr.type=SCALAR_VALUE;
 assert(!native_scalar_record_arg(&env,0,&arg,true));
 arg.stack_offset=16;assert(native_scalar_record_arg(&env,0,&arg,true)==-EINVAL);
 return 0;
}
""")
    executable=tmp_path/'record'
    subprocess.run(['clang-18','-O2','-Wall','-Werror',source,'-o',executable],check=True)
    subprocess.run([executable],check=True)


def test_native_input_read_width(tmp_path):
    """Run the kernel's actual opcode classifier and register read check."""
    text=(ROOT/'kernel/kernel/bpf/verifier.c').read_text()
    filter_header=(ROOT/'kernel/include/linux/filter.h').read_text()
    size_macro=filter_header[filter_header.index('#define bpf_size_to_bytes('):filter_header.index('#define BPF_SIZEOF(')]
    helpers=size_macro+definition(text,'bool bpf_is_reg64(')+definition(text,'static bool native_input_normalizes(')+definition(text,'static u32 native_input_transport_bits(')+definition(text,'static int __check_reg_arg(')
    source=tmp_path/'width.c'
    source.write_text(r'''
#include <linux/bpf.h>
#include <stdbool.h>
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
typedef uint32_t u32;typedef uint8_t u8;typedef uint16_t u16;typedef uint64_t u64;typedef int64_t s64;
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
 assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
 assert(regs[2].native_input_bits==32);
 assert(__check_reg_arg(&env,regs,2,SRC_OP,8)==-EACCES);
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
 for(unsigned bits=8;bits<=16;bits*=2) {
  regs[2].native_input_bits=bits;
  insn=(struct bpf_insn){.code=BPF_ALU|BPF_MOV|BPF_X,.src_reg=2};
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
  assert(regs[2].native_input_bits==bits);
  assert(native_input_transport_bits(&insn,2,bits)==bits);
  insn.code=BPF_ALU64|BPF_MOV|BPF_X;insn.off=bits;
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
  insn.off=32;assert(__check_reg_arg(&env,regs,2,SRC_OP,0)==-EACCES);
  insn.code=BPF_ALU|BPF_MOV|BPF_X;insn.off=bits;
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
  insn=(struct bpf_insn){.code=BPF_STX|BPF_MEM|(bits==8?BPF_B:BPF_H),.src_reg=2};
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
  insn.code=BPF_STX|BPF_MEM|BPF_W;
  assert(__check_reg_arg(&env,regs,2,SRC_OP,0)==-EACCES);
  insn=(struct bpf_insn){.code=BPF_ALU64|BPF_AND|BPF_K,.dst_reg=2,.imm=(1U<<bits)-1};
  assert(native_input_normalizes(&insn,2,bits));
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
  assert(regs[2].native_input_bits==bits);
  assert(!native_input_normalizes(&insn,3,bits));
  insn.imm=-1;assert(__check_reg_arg(&env,regs,2,SRC_OP,0)==-EACCES);
  insn.code=BPF_ALU|BPF_AND|BPF_K;insn.imm=(1U<<bits)-1;
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
  insn.imm=(1U<<(bits+1))-1;assert(__check_reg_arg(&env,regs,2,SRC_OP,0)==-EACCES);
  insn.code=BPF_ALU64|BPF_LSH|BPF_K;insn.imm=64-bits;
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
  insn.imm--;assert(__check_reg_arg(&env,regs,2,SRC_OP,0)==-EACCES);
  insn.imm=-1;assert(!native_input_normalizes(&insn,2,bits));
  insn.imm=64;assert(!native_input_normalizes(&insn,2,bits));
  regs[2].native_input_bits=24;insn=(struct bpf_insn){.code=BPF_ALU64|BPF_MOV|BPF_X,.src_reg=2};
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,3));
  assert(__check_reg_arg(&env,regs,2,SRC_OP,4)==-EACCES);
  regs[2].native_input_bits=bits;
  insn=(struct bpf_insn){.code=BPF_ALU|BPF_RSH|BPF_K,.dst_reg=2,.imm=bits-1};
  assert(native_input_transport_bits(&insn,2,bits)==1);
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
  insn.imm=bits;assert(!native_input_transport_bits(&insn,2,bits));
  assert(__check_reg_arg(&env,regs,2,SRC_OP,0)==-EACCES);
  insn=(struct bpf_insn){.code=BPF_ALU|BPF_END|BPF_TO_LE,.dst_reg=2,.imm=bits};
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,0));
  assert(!__check_reg_arg(&env,regs,2,SRC_OP,bits/8));
  assert(__check_reg_arg(&env,regs,2,SRC_OP,4)==-EACCES);
 }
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


def test_native_named_word_width(tmp_path):
    """The actual native-width reader follows BTF, including qualifiers."""
    text=(ROOT/'kernel/kernel/bpf/verifier.c').read_text()
    header=(ROOT/'kernel/include/linux/bpf_native_abi.h').read_text()
    arg=header[header.index('struct bpf_native_arg {'):header.index('struct bpf_native_abi {')]
    scalar=definition((ROOT/'kernel/include/linux/btf.h').read_text(),'static inline bool btf_type_is_scalar(')
    helper=definition(text,'static u32 native_scalar_bits(')+definition(text,'static u32 native_named_input_bytes(')+definition(text,'static u32 native_scalar_result_bytes(')
    source=tmp_path/'named.c'
    source.write_text(r'''
#include <bpf/btf.h>
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
typedef uint32_t u32;typedef uint8_t u8;typedef int8_t s8;
#define btf_type_is_int btf_is_int
#define btf_type_is_enum btf_is_any_enum
#define btf_type_kflag btf_kflag
static const struct btf_type *btf_type_skip_modifiers(const struct btf *b,u32 id,void *unused) {
 int resolved=btf__resolve_type(b,id);return resolved>0?btf__type_by_id(b,resolved):0;
}
'''+arg+scalar+helper+r'''
int main(void) {
 struct btf *b=btf__new_empty();assert(b);
 int word=btf__add_int(b,"unsigned long",8,0);
 int integer=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 int tiny=btf__add_int(b,"short",2,BTF_INT_SIGNED);
 int byte=btf__add_int(b,"signed char",1,BTF_INT_SIGNED),boolean=btf__add_int(b,"_Bool",1,BTF_INT_BOOL);
 int packed_enum=btf__add_enum(b,"packed_tag",1);btf__add_enum_value(b,"one",1);
 int alias=btf__add_typedef(b,"alias",integer),qualified=btf__add_const(b,alias);
 int enumeration=btf__add_enum(b,"tag",4);btf__add_enum_value(b,"value",1);
 int bit7=btf__add_int(b,"bit7",1,BTF_INT_SIGNED);
 int pointer=btf__add_ptr(b,integer),record=btf__add_struct(b,"record",4);
 btf__add_field(b,"field",integer,0,0);
 struct bpf_native_arg arg={.type_id=integer};
 assert(native_named_input_bytes(b,&arg)==4);
 assert(native_scalar_result_bytes(btf__type_by_id(b,integer))==4);
 assert(native_scalar_result_bytes(btf_type_skip_modifiers(b,qualified,0))==4);
 assert(native_scalar_result_bytes(btf__type_by_id(b,enumeration))==4);
 assert(native_scalar_result_bytes(btf__type_by_id(b,word))==8);
 assert(native_scalar_result_bytes(btf__type_by_id(b,boolean))==1);
 assert(native_scalar_result_bytes(btf__type_by_id(b,byte))==1);
 assert(native_scalar_result_bytes(btf__type_by_id(b,tiny))==2);
 assert(native_scalar_result_bytes(btf__type_by_id(b,packed_enum))==1);
 assert(native_scalar_result_bytes(btf__type_by_id(b,pointer))==8);
 assert(native_scalar_result_bytes(btf__type_by_id(b,record))==8);
 arg.type_id=qualified;assert(native_named_input_bytes(b,&arg)==4);
 arg.type_id=enumeration;assert(native_named_input_bytes(b,&arg)==4);
 arg.type_id=word;assert(native_named_input_bytes(b,&arg)==8);
 arg.type_id=tiny;assert(native_named_input_bytes(b,&arg)==4);
 arg.type_id=byte;assert(native_named_input_bytes(b,&arg)==4);
 arg.type_id=boolean;assert(native_named_input_bytes(b,&arg)==4);
 arg.type_id=packed_enum;assert(native_named_input_bytes(b,&arg)==4);
 bool sign;assert(native_scalar_bits(btf__type_by_id(b,byte),&sign)==8&&sign);
 assert(native_scalar_bits(btf__type_by_id(b,boolean),&sign)==1&&!sign);
 arg.type_id=pointer;assert(native_named_input_bytes(b,&arg)==8);
 arg.type_id=record;assert(native_named_input_bytes(b,&arg)==8);
 *(__u32 *)(btf__type_by_id(b,bit7)+1)=(BTF_INT_SIGNED<<24)|7;
 arg.type_id=bit7;assert(native_named_input_bytes(b,&arg)==8);
 assert(native_scalar_result_bytes(btf__type_by_id(b,bit7))==8);
 btf__free(b);return 0;
}
''')
    library=libbpf();binary=tmp_path/'named'
    subprocess.run(['clang-18','-O2','-Wall','-Werror','-I'+str(library.parent.parent/'uapi'),
                    '-I'+str(ROOT/'kernel/tools/lib'),source,library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_linked_values_preserve_native_input_permission(tmp_path):
    """Run actual value propagation; numeric-range helpers are inert here."""
    text=(ROOT/'kernel/kernel/bpf/verifier.c').read_text()
    helpers=definition(text,'static void copy_register_state(')
    helpers+=definition(text,'static void zext_32_to_64(')
    helpers+=definition(text,'static void sync_linked_regs(')
    source=tmp_path/'linked.c'
    source.write_text(r'''
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <assert.h>
typedef uint8_t u8;typedef uint32_t u32;typedef int32_t s32;typedef int64_t s64;
#define SCALAR_VALUE 1
#define BPF_ADD_CONST64 (1U<<31)
#define BPF_ADD_CONST32 (1U<<30)
#define BPF_ADD_CONST (BPF_ADD_CONST64|BPF_ADD_CONST32)
struct tnum {uint64_t value,mask;};
struct bpf_reg_state {int type;u32 id;s32 delta,subreg_def;u8 native_input_bits;struct tnum var_off;};
struct bpf_stack_state {struct bpf_reg_state spilled_ptr;};
struct bpf_func_state {struct bpf_reg_state regs[16];struct bpf_stack_state stack[1];};
struct bpf_verifier_state {struct bpf_func_state *frame[1];};
struct bpf_verifier_env {};
struct linked_reg {unsigned frameno,regno,spi;bool is_reg;};
struct linked_regs {int cnt;struct linked_reg entries[1];};
static struct tnum tnum_subreg(struct tnum v){return v;}
static struct tnum tnum_add(struct tnum a,struct tnum b){return a;}
static void __reg_assign_32_into_64(struct bpf_reg_state *r){}
static void scalar32_min_max_add(struct bpf_reg_state *a,struct bpf_reg_state *b){}
static void scalar_min_max_add(struct bpf_reg_state *a,struct bpf_reg_state *b){}
static void reg_bounds_sync(struct bpf_reg_state *r){}
static void mark_reg_scratched(struct bpf_verifier_env *e,unsigned n){}
static void mark_stack_slot_scratched(struct bpf_verifier_env *e,unsigned n){}
static void __mark_reg_known(struct bpf_reg_state *r,s64 v){memset(r,0,sizeof(*r));r->var_off.value=v;}
'''+helpers+r'''
int main(void){
 struct bpf_verifier_env env={};struct bpf_func_state frame={};
 struct bpf_verifier_state state={.frame={&frame}};
 for(unsigned bits=8;bits<=32;bits*=2)for(unsigned stack=0;stack<2;stack++)for(unsigned delta=0;delta<2;delta++){
  struct bpf_reg_state known={.type=SCALAR_VALUE,.id=7};
  struct bpf_reg_state *target=stack?&frame.stack[0].spilled_ptr:&frame.regs[2];
  *target=(struct bpf_reg_state){.type=SCALAR_VALUE,.id=7|(delta?BPF_ADD_CONST32:0),
   .delta=delta,.subreg_def=23,.native_input_bits=bits};
  struct linked_regs linked={.cnt=1,.entries={{.is_reg=!stack,.regno=2}}};
  sync_linked_regs(&env,&state,&known,&linked);
  assert(target->native_input_bits==bits&&target->subreg_def==23);
 }
 struct bpf_reg_state known={.type=SCALAR_VALUE,.id=7,.native_input_bits=32};
 frame.regs[2]=(struct bpf_reg_state){.type=SCALAR_VALUE,.id=7};
 struct linked_regs linked={.cnt=1,.entries={{.is_reg=true,.regno=2}}};
 sync_linked_regs(&env,&state,&known,&linked);
 assert(!frame.regs[2].native_input_bits);
 return 0;
}
''')
    binary=tmp_path/'linked'
    subprocess.run(['clang-18','-O2','-Wall','-Werror',source,'-o',binary],check=True)
    subprocess.run([binary],check=True)
