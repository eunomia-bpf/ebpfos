/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef RT_KERNEL_RULE_H
#define RT_KERNEL_RULE_H
#include <stdint.h>
#include <linux/bpf.h>
#include <linux/bpf_kernel_rule.h>
/* The rule returns a prepared set ID: zero is empty, i selects versions[i-1]. */
int rt_kernel_rule_load(const struct bpf_insn *, uint32_t count,
                       char *log, uint32_t log_size, const char *name);
int rt_kernel_rule_query_program(const char *query, uint64_t root, uint32_t selection,
                                char *log, uint32_t log_size);
/* Select only object contexts; optional query further narrows that policy. */
int rt_object_rule_create(const char *query, uint64_t root,
 const struct bpf_kernel_rule_version *, uint32_t count, int cgroup,
 char *log, uint32_t log_size);
/* Select a process, all its threads and descendants using the existing
 * task ancestry query; cgroup optionally enforces a narrower publication scope. */
int rt_process_rule_create(uint64_t process, const struct bpf_kernel_rule_version *,
                           uint32_t count, int cgroup, char *log, uint32_t log_size);
/* cgroup is zero for a global rule, otherwise an open cgroup-v2 directory FD.
 * The kernel retains and enforces this scope across policy updates. */
int rt_kernel_rule_link(int program, const struct bpf_kernel_rule_version *, uint32_t count, int cgroup);
int rt_kernel_rule_update(int link, int program, int expected);
#endif
