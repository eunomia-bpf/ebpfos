/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SHA_MANAGER_H
#define RT_SHA_MANAGER_H
#include "../../../runtime/compiled/load.h"
struct rt_sha_manager_state {
 struct ebpfos_link_contract required,candidate;
 struct ebpfos_link_scan selection;
 struct ebpfos_program_description description;
 struct ebpfos_program_attachment attachment;
 struct bpf_insn instructions[8192];
 struct bpf_func_info functions[64];
 unsigned int target_fd,target_btf_id;
 int program_fd,link_fd;
};
struct rt_sha_command {unsigned int operation;int result;};
extern struct rt_sha_manager_state rt_sha_manager_state;
int rt_sha_manager(struct rt_sha_command *);
#endif
