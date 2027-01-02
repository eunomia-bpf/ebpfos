/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef RT_CGROUP_RULE_H
#define RT_CGROUP_RULE_H
#include "kernel_rule.h"
/* The predicate uses the operation's cgroup ancestry. Creating its rule also
 * retains the FD's subtree as an enforced cold-resolution scope; versions
 * themselves remain unbound. */
int rt_cgroup_rule_program(int cgroup, uint32_t selection, char *log, uint32_t log_size);
int rt_cgroup_rule_create(int cgroup, const struct bpf_kernel_rule_version *,
                         uint32_t count, char *log, uint32_t log_size);
#endif
