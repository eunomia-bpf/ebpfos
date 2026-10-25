/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_LOAD_FIXTURE_H
#define RT_LOAD_FIXTURE_H
#include "../../runtime/link/compiled/load.h"
#include <linux/bpf.h>
/* Test transport capacity; oversized preparation refuses, never truncates.
 * The product load API imposes no corresponding size limit. */
struct rt_load_data {
 struct ebpfos_program_description description;
 struct bpf_insn instructions[1024];
 struct bpf_func_info functions[32];
 int result;
};
struct rt_load_request { unsigned int operation,fd; };
extern struct rt_load_data rt_load_data;
int rt_load_manager(const struct rt_load_request *);
#endif
