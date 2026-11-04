/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_CONTEXT_ADMISSION_H
#define RT_CONTEXT_ADMISSION_H
#include "context_contract.h"
#include "../../../runtime/link/entry_bpf.h"
#include "../../../runtime/link/kernel_rule.h"
/* The owner has already compiled and loaded every proposed program. These
 * calls check the composition before publication; they decide no code tier. */
int rt_entry_link_context(int btf_fd,const uint32_t *targets,const int *programs,uint32_t count,
 const struct rt_context_program *,struct rt_context_error *);
int rt_kernel_rule_link_context(int program,const struct bpf_kernel_rule_version *,uint32_t count,
 const struct rt_context_program *,struct rt_context_error *);
#endif
