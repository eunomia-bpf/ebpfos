// SPDX-License-Identifier: GPL-2.0-only
#include "kernel_rule.h"
#include <unistd.h>
#include <sys/syscall.h>
#include <string.h>
#include <errno.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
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
int rt_kernel_rule_query_program(const char *query, uint64_t root, uint32_t selection,
 char *log, uint32_t log_size)
{
 struct btf *types = btf__load_vmlinux_btf();
 int error = libbpf_get_error(types);
 if (!types || error) {if (error) errno = -error;return -1;}
 int id = btf__find_by_name_kind(types, query, BTF_KIND_FUNC);
 if (id <= 0) {btf__free(types);errno = EOPNOTSUPP;return -1;}
 struct bpf_insn insns[] = {
  {.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_2,.imm=(uint32_t)root},
  {.imm=root >> 32},
  {.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_KFUNC_CALL,.imm=id},
  {.code=BPF_ALU64|BPF_MUL|BPF_K,.dst_reg=BPF_REG_0,.imm=selection},
  {.code=BPF_JMP|BPF_EXIT},
 };
 int program = rt_kernel_rule_load(insns, sizeof(insns)/sizeof(insns[0]), log, log_size, "scope_query");
 error = errno;btf__free(types);errno = error;return program;
}
int rt_process_rule_create(uint64_t process, const struct bpf_kernel_rule_version *versions,
 uint32_t count, int cgroup, char *log, uint32_t log_size)
{
 int program = rt_kernel_rule_query_program("bpf_kernel_rule_task_under", process, 1, log, log_size);
 if (program < 0) return -1;
 int link = rt_kernel_rule_link(program, versions, count, cgroup), error = errno;
 close(program);errno = error;return link;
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
