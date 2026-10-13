/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_ENTRY_SET_FIXTURE_H
#define RT_ENTRY_SET_FIXTURE_H
#include "../../runtime/compiled/entry_set.h"
#define RT_SET_INSTRUCTIONS 4096
/* Transport capacity only; preparation refuses larger roots. */
struct rt_entry_set_data {
 struct ebpfos_entry_set_loader loader;
 struct ebpfos_entry_set active;
 struct ebpfos_entry_set_member members[2],active_members[2];
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
 struct ebpfos_execution_slot slots[2];
 struct ebpfos_drain_scan scan;
 struct ebpfos_link_contract contract;
 struct ebpfos_link_scan selection;
 struct ebpfos_program_description description;
 struct bpf_insn instructions[RT_SET_INSTRUCTIONS];
 struct bpf_func_info functions[32];
 long long result;
};
enum rt_entry_set_operation { RT_SET_BEGIN,RT_SET_LOAD,RT_SET_FINISH,RT_SET_SELECT,
 RT_SET_PUBLISH,RT_SET_SAVE,RT_SET_CLOSE,RT_SET_CLEAR,RT_SET_GATE,RT_SET_REOPEN,
 RT_SET_SCAN,RT_SET_RETIRE,RT_SET_ENTER,RT_SET_CHANGE };
struct rt_entry_set_request { unsigned int operation,index,active,from,to;ebpfos_u64 expected; };
extern struct rt_entry_set_data rt_entry_set_data;
int rt_entry_set_manager(const struct rt_entry_set_request *);
#endif
