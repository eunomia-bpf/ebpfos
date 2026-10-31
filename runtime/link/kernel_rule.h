/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_KERNEL_RULE_H
#define RT_KERNEL_RULE_H
#include <stdint.h>
#include <linux/bpf.h>
#include <linux/bpf_kernel_rule.h>
/* The rule returns a prepared set ID: zero is empty, i selects versions[i-1]. */
int rt_kernel_rule_load(const struct bpf_insn *, uint32_t count,
                       char *log, uint32_t log_size, const char *name);
/* cgroup is zero for a global rule, otherwise an open cgroup-v2 directory FD.
 * The kernel retains and enforces this scope across policy updates. */
int rt_kernel_rule_link(int program, const struct bpf_kernel_rule_version *, uint32_t count, int cgroup);
int rt_kernel_rule_update(int link, int program, int expected);
#endif
