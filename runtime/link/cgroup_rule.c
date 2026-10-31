// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "cgroup_rule.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <linux/magic.h>
#include <errno.h>
#include <sys/stat.h>
#include <sys/vfs.h>
#include <unistd.h>

int rt_cgroup_rule_program(int cgroup, uint32_t selection, char *log, uint32_t log_size)
{
 struct stat status;
 struct statfs filesystem;
 struct btf *types;
 int query, program, error;
 if (fstat(cgroup, &status) || fstatfs(cgroup, &filesystem)) return -1;
 if (!S_ISDIR(status.st_mode) || filesystem.f_type != CGROUP2_SUPER_MAGIC) {
  errno = EINVAL;return -1;
 }
 types = btf__load_vmlinux_btf();error = libbpf_get_error(types);
 if (!types || error) {if (error) errno = -error;return -1;}
 query = btf__find_by_name_kind(types, "bpf_kernel_rule_cgroup_under", BTF_KIND_FUNC);
 if (query <= 0) {btf__free(types);errno = EOPNOTSUPP;return -1;}
 struct bpf_insn insns[] = {
  {.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_2,.imm=(uint32_t)status.st_ino},
  {.imm=(uint64_t)status.st_ino >> 32},
  {.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_KFUNC_CALL,.imm=query},
  {.code=BPF_ALU64|BPF_MUL|BPF_K,.dst_reg=BPF_REG_0,.imm=selection},
  {.code=BPF_JMP|BPF_EXIT},
 };
 program = rt_kernel_rule_load(insns, sizeof(insns)/sizeof(insns[0]), log, log_size, "cgroup_rule");
 error = errno;btf__free(types);errno = error;return program;
}
int rt_cgroup_rule_create(int cgroup, const struct bpf_kernel_rule_version *versions,
 uint32_t count, char *log, uint32_t log_size)
{
 int program = rt_cgroup_rule_program(cgroup, 1, log, log_size), link, error;
 if (program < 0) return -1;
 link = rt_kernel_rule_link(program, versions, count, cgroup);error = errno;
 close(program);errno = error;return link;
}
