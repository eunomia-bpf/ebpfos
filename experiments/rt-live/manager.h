/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_LIVE_MANAGER_H
#define EBPFOS_LIVE_MANAGER_H
/* Generated once from the cohort's ELF sizes, never a hand-written function
 * configuration. All candidates use this same prepared-buffer layout. */
#include "live_limits.h"
#include "../../runtime/link/compiled/native_function.h"
#include "../../runtime/link/compiled/program_batch.h"
enum { LIVE_LOAD=3,LIVE_RELEASE=4,LIVE_TAKE=5,LIVE_CLOSE=6 };
struct live_prepared {
 struct ebpfos_program_description description;
 struct ebpfos_program_attachment attachment;
 unsigned field_count;
 struct bpf_insn instructions[EBPFOS_LIVE_MAX_INSNS];
 struct bpf_func_info functions[EBPFOS_LIVE_MAX_FUNCTIONS];
 struct bpf_ebpfos_field_access fields[EBPFOS_LIVE_MAX_FIELDS];
};
extern struct live_prepared live_prepared;
extern struct ebpfos_tracing_binding live_binding;
extern struct ebpfos_program_batch live_programs;
struct live_code_owner { ebpfos_u64 epoch;unsigned fd,owned; };
extern struct live_code_owner live_code[2];
int live_manager(struct ebpfos_native_function_request *);
#endif
