// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the actual ABI/liveness eligibility predicate, not BPF acceptance. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <bpf/btf.h>
#include <linux/bpf.h>
typedef uint32_t u32;
typedef uint64_t u64;
typedef __s8 s8;
typedef __u8 u8;
#define MAX_BPF_FUNC_ARGS 12
#define BIT(i) (1U << (i))
#define BIT_ULL(i) (UINT64_C(1) << (i))
#define BPF_REG_ARG6 BPF_REG_12
struct bpf_func_info_aux {bool verified;uint64_t unused_arg_mask;};
struct bpf_prog_aux {struct btf *btf;struct bpf_func_info_aux *func_info_aux;
 bool ebpfos_component,native_frame;};
struct bpf_prog {unsigned type;struct bpf_prog_aux *aux;
 enum bpf_attach_type expected_attach_type;};
#include <linux/bpf_native_abi.h>
struct bpf_subprog_info {bool native_frame,is_cb,is_exception_cb;unsigned start;
 struct bpf_native_abi native_abi;};
struct bpf_insn_aux_data {uint16_t live_regs_before;};
struct bpf_verifier_env {struct bpf_prog *prog;struct bpf_insn_aux_data *insn_aux_data;};
#define btf_type_by_id btf__type_by_id
#define btf_type_is_type_tag btf_is_type_tag
#define btf_type_is_void btf_is_void
#define btf_type_is_fwd btf_is_fwd
#define btf_type_is_func_proto btf_is_func_proto
#define btf_type_is_struct btf_is_struct
#define btf_type_kflag btf_kflag
#define btf_str_by_offset btf__name_by_offset
#include "unused_functions.h"
int main(void) {
 struct btf *btf=btf__new_empty();assert(btf);
 int integer=btf__add_int(btf,"word",4,BTF_INT_SIGNED);assert(integer>0);
 int pointer=btf__add_ptr(btf,integer);assert(pointer>0);
 int constant=btf__add_const(btf,integer),cp=btf__add_ptr(btf,constant);assert(cp>0);
 int tag=btf__add_type_tag(btf,"rcu",integer),qualified=btf__add_ptr(btf,tag);assert(qualified>0);
 struct bpf_func_info_aux functions[2]={};
 struct bpf_prog_aux aux={.btf=btf,.func_info_aux=functions};
 struct bpf_prog prog={.type=BPF_PROG_TYPE_SYSCALL,.aux=&aux};
 struct bpf_insn_aux_data live[2]={};
 struct bpf_verifier_env env={.prog=&prog,.insn_aux_data=live};
 struct bpf_subprog_info sub={.start=1};
 const struct btf_type *p=btf__type_by_id(btf,pointer);
 assert(btf_global_pointer_arg_unused(&prog,1,&sub,&env,p,0));
 live[1].live_regs_before=BIT(BPF_REG_1);
 assert(!btf_global_pointer_arg_unused(&prog,1,&sub,&env,p,0));
 assert(btf_global_pointer_arg_unused(&prog,1,&sub,&env,p,1));
 live[1].live_regs_before=0;
 assert(btf_global_pointer_arg_unused(&prog,1,&sub,&env,btf__type_by_id(btf,cp),0));
 assert(!btf_global_pointer_arg_unused(&prog,1,&sub,&env,btf__type_by_id(btf,qualified),0));
 assert(!btf_global_pointer_arg_unused(&prog,0,&sub,&env,p,0));
 sub.is_cb=true;assert(!btf_global_pointer_arg_unused(&prog,1,&sub,&env,p,0));sub.is_cb=false;
 sub.is_exception_cb=true;assert(!btf_global_pointer_arg_unused(&prog,1,&sub,&env,p,0));sub.is_exception_cb=false;
 prog.type=BPF_PROG_TYPE_EXT;assert(!btf_global_pointer_arg_unused(&prog,1,&sub,&env,p,0));prog.type=BPF_PROG_TYPE_SYSCALL;
 sub.native_frame=true;sub.native_abi.result_buffer=true;
 sub.native_abi.args[1]=(struct bpf_native_arg){.reg=5,.size=8,.words=1};
 live[1].live_regs_before=BIT(BPF_REG_1);
 assert(btf_global_pointer_arg_unused(&prog,1,&sub,&env,p,0));
 live[1].live_regs_before=BIT(BPF_REG_ARG6);
 assert(!btf_global_pointer_arg_unused(&prog,1,&sub,&env,p,0));
 sub.native_abi.args[1].reg=-1;live[1].live_regs_before=0;
 assert(!btf_global_pointer_arg_unused(&prog,1,&sub,&env,p,0));
 sub.native_abi.args[1]=(struct bpf_native_arg){.reg=0,.size=16,.words=2};
 assert(!btf_global_pointer_arg_unused(&prog,1,&sub,&env,p,0));
 /* The ordinary native root is not an exception callback just because
  * its subprogram index is zero. Keep callback exclusions independent.
  */
 sub.native_frame=false;
 prog.type=BPF_PROG_TYPE_TRACING;prog.expected_attach_type=BPF_TRACE_REPLACE;
 aux.ebpfos_component=true;aux.native_frame=true;
 assert(btf_global_pointer_arg_unused(&prog,0,&sub,&env,p,0));
 sub.is_exception_cb=true;
 assert(!btf_global_pointer_arg_unused(&prog,0,&sub,&env,p,0));sub.is_exception_cb=false;
 aux.native_frame=false;assert(!btf_global_pointer_arg_unused(&prog,0,&sub,&env,p,0));
 functions[1].unused_arg_mask=BIT_ULL(0);
 assert(!btf_global_pointer_arg_unused(&prog,1,&sub,NULL,p,0));
 functions[1].verified=true;
 assert(btf_global_pointer_arg_unused(&prog,1,&sub,NULL,p,0));
 assert(!btf_global_pointer_arg_unused(&prog,1,&sub,NULL,p,1));
 int opaque=btf__add_fwd(btf,"opaque",BTF_FWD_STRUCT);
 sub.native_frame=true;
 assert(btf_native_opaque_arg(&sub,btf__type_by_id(btf,0)));
 assert(btf_native_opaque_arg(&sub,btf__type_by_id(btf,opaque)));
 assert(!btf_native_opaque_arg(&sub,btf__type_by_id(btf,integer)));
 assert(!btf_native_opaque_arg(&sub,p));
 int prototype=btf__add_func_proto(btf,integer);
 assert(btf_native_func_arg(&sub,btf__type_by_id(btf,prototype)));
 assert(!btf_native_func_arg(&sub,p));
 assert(!btf_native_func_arg(&sub,btf__type_by_id(btf,0)));
 sub.native_frame=false;
 assert(!btf_native_func_arg(&sub,btf__type_by_id(btf,prototype)));
 assert(!btf_native_opaque_arg(&sub,btf__type_by_id(btf,0)));
 assert(!btf_native_opaque_arg(&sub,btf__type_by_id(btf,opaque)));
 int dynptr=btf__add_struct(btf,"bpf_dynptr",16);
 int dynptr_pointer=btf__add_ptr(btf,dynptr);
 int dynptr_fwd=btf__add_fwd(btf,"bpf_dynptr",BTF_FWD_STRUCT);
 int dynptr_fwd_pointer=btf__add_ptr(btf,dynptr_fwd);
 sub.native_frame=false;
 assert(btf_is_dynptr_ptr(&sub,btf,btf__type_by_id(btf,dynptr_pointer)));
 assert(btf_is_dynptr_ptr(&sub,btf,btf__type_by_id(btf,dynptr_fwd_pointer)));
 assert(!btf_is_dynptr_ptr(&sub,btf,p));
 sub.native_frame=true;
 assert(!btf_is_dynptr_ptr(&sub,btf,btf__type_by_id(btf,dynptr_pointer)));
 assert(!btf_is_dynptr_ptr(&sub,btf,btf__type_by_id(btf,dynptr_fwd_pointer)));
 btf__free(btf);return 0;
}
