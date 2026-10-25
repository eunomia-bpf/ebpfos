/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_RSEQ_MANAGER_H
#define RT_RSEQ_MANAGER_H
#include "../../../runtime/link/compiled/load.h"
struct rt_rseq_manager_state {
 struct ebpfos_program_description description;
 struct ebpfos_program_attachment attachment;
 struct bpf_insn instructions[1024];
 struct bpf_func_info functions[64];
};
struct rt_rseq_manager_request {unsigned int operation,fd,type;int result;};
extern struct rt_rseq_manager_state rt_rseq_manager_state;
int rt_rseq_manager(struct rt_rseq_manager_request *);
#endif
