/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SHA_MANAGER_H
#define RT_SHA_MANAGER_H
#include "../../../runtime/link/compiled/load.h"
#ifdef RT_SHA_SWITCH
#include "../../../runtime/link/compiled/extension.h"
#ifdef RT_SHA_LAYOUT
#include "../../../runtime/link/compiled/extension_layout.h"
#include "layout_types.h"
#endif
#endif
struct rt_sha_manager_state {
 struct ebpfos_link_contract required,candidate;
 struct ebpfos_link_scan selection;
 union {
  struct {struct ebpfos_program_description description;struct ebpfos_program_attachment attachment;};
#ifdef RT_SHA_SWITCH
  struct ebpfos_attached_program_description image;
#endif
 };
 struct bpf_insn instructions[8192];
 struct bpf_func_info functions[64];
 unsigned int target_fd,target_btf_id;
 int program_fd,link_fd;
#ifdef RT_SHA_SWITCH
 struct ebpfos_program_owner owner;
#ifdef RT_SHA_EFFECTS
 union {
  struct ebpfos_extension_registration registration;
  struct {struct ebpfos_program_reference candidate_reference;struct ebpfos_effect_ledger ledger;};
 };
#else
 struct ebpfos_program_reference candidate_reference;
#endif
 struct ebpfos_extension_domain domain;
 struct ebpfos_execution_slot slots[2];
 struct ebpfos_drain_scan scan;
#ifdef RT_SHA_LAYOUT
 struct ebpfos_extension_layout layout;
#endif
#endif
};
struct rt_sha_command {unsigned int operation;int result;
#ifdef RT_SHA_SWITCH
 unsigned slot,from,to;unsigned long long expected;long long ticket;
#endif
};
extern struct rt_sha_manager_state rt_sha_manager_state;
int rt_sha_manager(struct rt_sha_command *);
#endif
