/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_MODULE_MANAGER_H
#define RT_MODULE_MANAGER_H
/* The selected module has 129 functions. Reserve the candidate journal for
 * that complete set, even though admission and entry preparation are separate. */
#define EBPFOS_PROGRAM_BATCH_CAPACITY 129
#include "../../../runtime/compiled/program_batch.h"
struct module_input {
 struct ebpfos_program_description description;
 struct ebpfos_program_attachment attachment;
 struct bpf_insn instructions[2];
 struct bpf_func_info function;
};
struct module_request { unsigned operation; ebpfos_u64 epoch; int result; };
extern struct module_input module_input;
extern struct ebpfos_program_batch module_candidates;
int module_prepare(struct module_request *);
#endif
