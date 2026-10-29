/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_CGROUP_RULE_H
#define RT_CGROUP_RULE_H
#include "kernel_rule.h"
/* A verified predicate over the operation's cgroup ancestry. The cgroup FD
 * supplies a scalar context key; it is never a version attachment target. */
int rt_cgroup_rule_program(int cgroup, uint32_t selection, char *log, uint32_t log_size);
int rt_cgroup_rule_create(int cgroup, const struct bpf_kernel_rule_version *,
                         uint32_t count, char *log, uint32_t log_size);
#endif
