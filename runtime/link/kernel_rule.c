// SPDX-License-Identifier: GPL-2.0-only
#include "kernel_rule.h"
#include <unistd.h>
#include <sys/syscall.h>
#include <string.h>
#include <errno.h>
#include <stdbool.h>
#include <stddef.h>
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
static int scope_program(const char *query, uint64_t root, uint32_t selection,
 bool objects, char *log, uint32_t log_size)
{
 struct btf *types = query ? btf__load_vmlinux_btf() : NULL;
 int error = libbpf_get_error(types), id = 0;
 if (query && (!types || error)) {if (error) errno = -error;return -1;}
 if (query) {
  id = btf__find_by_name_kind(types, query, BTF_KIND_FUNC);
  if (id <= 0) {btf__free(types);errno = EOPNOTSUPP;return -1;}
 }
 struct bpf_insn insns[8];uint32_t count = 0;
 /* This is the user's cold binding policy, not a method-call guard. Task
  * resolution has object zero; an actual owner supplies its object identity. */
 if (objects) {
  insns[count++] = (struct bpf_insn){.code=BPF_LDX|BPF_MEM|BPF_DW,
   .dst_reg=BPF_REG_0,.src_reg=BPF_REG_1,.off=offsetof(struct bpf_kernel_rule_ctx, object)};
  insns[count++] = (struct bpf_insn){.code=BPF_JMP|BPF_JNE|BPF_K,.dst_reg=BPF_REG_0,.off=1};
  insns[count++] = (struct bpf_insn){.code=BPF_JMP|BPF_EXIT};
 }
 if (query) {
  insns[count++] = (struct bpf_insn){.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_2,.imm=(uint32_t)root};
  insns[count++] = (struct bpf_insn){.imm=root >> 32};
  insns[count++] = (struct bpf_insn){.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_KFUNC_CALL,.imm=id};
  insns[count++] = (struct bpf_insn){.code=BPF_ALU64|BPF_MUL|BPF_K,.dst_reg=BPF_REG_0,.imm=selection};
 } else insns[count++] = (struct bpf_insn){.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=selection};
 insns[count++] = (struct bpf_insn){.code=BPF_JMP|BPF_EXIT};
 int program = rt_kernel_rule_load(insns, count, log, log_size, "scope_query");
 error = errno;btf__free(types);errno = error;return program;
}
int rt_kernel_rule_query_program(const char *query, uint64_t root, uint32_t selection,
 char *log, uint32_t log_size)
{ return scope_program(query, root, selection, false, log, log_size); }
int rt_object_rule_create(const char *query, uint64_t root,
 const struct bpf_kernel_rule_version *versions, uint32_t count, int cgroup,
 char *log, uint32_t log_size)
{
 int program = scope_program(query, root, 1, true, log, log_size);
 if (program < 0) return -1;
 int link = rt_kernel_rule_link(program, versions, count, cgroup), error = errno;
 close(program);errno = error;return link;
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
