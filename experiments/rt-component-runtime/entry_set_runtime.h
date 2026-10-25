/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_ENTRY_SET_RUNTIME_H
#define RT_ENTRY_SET_RUNTIME_H
#include "../../runtime/link/compiled/program.h"
#ifdef RT_OWNER_EFFECTS
#include "../../runtime/link/compiled/program_effects.h"
#include "../../runtime/link/compiled/registered_entry.h"
/* Preserve the test transport's reference view of the owned registration. */
struct rt_runtime_registration {
 union {
  struct ebpfos_program_registration registration;
  struct {ebpfos_u64 handle;unsigned int fd,state;struct ebpfos_effect_ledger ledger;};
 };
};
#endif
#ifdef RT_OWNER_MIGRATION
#include "../../runtime/link/compiled/program_migration.h"
#endif
#ifdef RT_OWNER_ARRIVALS
#include "../../runtime/link/compiled/registered_arrival.h"
#ifdef RT_OWNER_ARRIVAL_TRIPLET
#include "../../runtime/link/compiled/arrival_triplet.h"
#endif
#endif
#define RT_RUNTIME_INSTRUCTIONS 8192
struct rt_runtime_owner {
 struct ebpfos_program_owner owner;
#ifdef RT_OWNER_EFFECTS
 struct rt_runtime_registration references[2];
 union {
  struct ebpfos_program_effect_domain domain;
  struct {struct ebpfos_execution_inventory inventory;struct ebpfos_entry_binding binding;};
 };
#ifdef RT_OWNER_MIGRATION
 /* The migration domain's exports are the actual entry registry. */
 union {
  struct ebpfos_program_migration migration;
  struct {struct ebpfos_migration_preparation migration_preparation;struct ebpfos_migration_cursor migration_cursor;struct ebpfos_effect_registry registry;struct ebpfos_effect_ledger migration_journal;};
 };
#else
 struct ebpfos_effect_registry registry;
#endif
#else
 struct ebpfos_program_reference references[2];
 struct ebpfos_execution_inventory inventory;
 struct ebpfos_entry_binding binding;
#endif
 struct ebpfos_execution_slot slots[2];
 struct ebpfos_drain_scan scan;
 struct ebpfos_link_scan selection;
 struct ebpfos_link_contract required,contracts[2];
#ifdef RT_OWNER_ARRIVALS
#ifdef RT_OWNER_ARRIVAL_TRIPLET
 struct ebpfos_arrival_triplet_record arrivals[2];
#else
 struct ebpfos_arrival_record arrivals[2];
#endif
#endif
 struct ebpfos_program_description description;
 struct bpf_insn instructions[RT_RUNTIME_INSTRUCTIONS];
 struct bpf_func_info functions[64];
 long long result;
};
/* Each invocation owns its reply; a concurrent command cannot overwrite it. */
struct rt_runtime_request {unsigned operation,index,from,to;ebpfos_u64 expected;long long response;
#ifdef RT_OWNER_ARRIVALS
 ebpfos_u64 operation_id,first,second;
#ifdef RT_OWNER_ARRIVAL_TRIPLET
 ebpfos_u64 third;
#endif
 struct ebpfos_registered_arrival_entry dispatch;
#endif
#ifdef RT_OWNER_HANDOVER
 unsigned before,after;
#endif
};
enum rt_runtime_operation { RT_RUNTIME_LOAD,RT_RUNTIME_SELECT,RT_RUNTIME_PUBLISH,
 RT_RUNTIME_GATE,RT_RUNTIME_SCAN,RT_RUNTIME_ENTER,RT_RUNTIME_CHANGE,RT_RUNTIME_RELEASE,RT_RUNTIME_REMOVE,RT_RUNTIME_REOPEN,
 RT_RUNTIME_MIG_BEGIN,RT_RUNTIME_MIG_COPY,RT_RUNTIME_MIG_ABORT,RT_RUNTIME_MIG_PUBLISH,
 RT_RUNTIME_ARR_ACCEPT,RT_RUNTIME_ARR_BEGIN,RT_RUNTIME_ARR_DEFER,RT_RUNTIME_ARR_COMPLETE };
#ifdef RT_OWNER_MIGRATION
/* Fixture supplies the complete, typed object inventory and generated copy. */
int rt_runtime_migrate_object(unsigned int destination
#ifdef RT_BINPRM_OBJECTS
 ,unsigned int object
#endif
 );
#endif
extern struct rt_runtime_owner rt_runtime_owner;
int rt_runtime_manager(struct rt_runtime_request *);
#ifdef RT_OWNER_REPLY_TEST
struct rt_owner_reply_hold {unsigned long long armed,entered,stop,timed_out;};
extern volatile struct rt_owner_reply_hold rt_owner_reply_hold;
#endif
struct rt_runtime_hold {unsigned long long entered,stop,turns,timed_out;};
extern volatile struct rt_runtime_hold rt_runtime_hold;
#endif
