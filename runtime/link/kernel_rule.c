// SPDX-License-Identifier: GPL-2.0-only
#include "kernel_rule.h"
#include <unistd.h>
#include <sys/syscall.h>
#include <string.h>
static int command(enum bpf_cmd command, union bpf_attr *attr)
{ return syscall(__NR_bpf, command, attr, sizeof(*attr)); }
int rt_kernel_rule_load(const struct bpf_insn *insns, uint32_t count,
 char *log, uint32_t log_size, const char *name)
{
 union bpf_attr attr = {};
 attr.prog_type = BPF_PROG_TYPE_KERNEL_RULE;attr.expected_attach_type = BPF_KERNEL_RULE;
 attr.insns = (uintptr_t)insns;attr.insn_cnt = count;attr.license = (uintptr_t)"GPL";
 attr.log_buf = (uintptr_t)log;attr.log_size = log_size;attr.log_level = log ? 1 : 0;
 if (name) strncpy(attr.prog_name, name, sizeof(attr.prog_name) - 1);
 return command(BPF_PROG_LOAD, &attr);
}
int rt_kernel_rule_link(int program, const struct bpf_kernel_rule_version *versions, uint32_t count, int cgroup)
{
 union bpf_attr attr = {};
 attr.link_create.prog_fd = program;attr.link_create.attach_type = BPF_KERNEL_RULE;
 attr.link_create.target_fd = cgroup;
 attr.link_create.kernel_rule.count = count;attr.link_create.kernel_rule.versions = (uintptr_t)versions;
 return command(BPF_LINK_CREATE, &attr);
}
int rt_kernel_rule_update(int link, int program, int expected)
{
 union bpf_attr attr = {};
 attr.link_update.link_fd = link;attr.link_update.new_prog_fd = program;
 if (expected >= 0) {attr.link_update.flags = BPF_F_REPLACE;attr.link_update.old_prog_fd = expected;}
 return command(BPF_LINK_UPDATE, &attr);
}
