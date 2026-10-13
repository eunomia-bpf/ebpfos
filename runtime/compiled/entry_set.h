/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_ENTRY_SET_H
#define EBPFOS_COMPILED_ENTRY_SET_H
#include "program.h"
enum ebpfos_entry_set_state { EBPFOS_SET_EMPTY, EBPFOS_SET_LOADING,
 EBPFOS_SET_READY, EBPFOS_SET_PUBLISHED, EBPFOS_SET_CLOSING, EBPFOS_SET_MIGRATING };
struct ebpfos_entry_set {
 ebpfos_u64 handle,expected,loaded;
 unsigned int state;
 int error;
};
struct ebpfos_entry_set_loader { struct ebpfos_program_owner owner; struct ebpfos_entry_set set; };
struct ebpfos_entry_set_member {
 struct ebpfos_program_reference program;
 ebpfos_u64 set_handle,ordinal;
};
/* The serialized cold owner supplies the complete immutable entry list of one
 * prepared component object. Members and buffers are disjoint, exclusively
 * owned and stable; member references are used only through this interface.
 * Entries are loaded in list order and closed in reverse order. A failed load
 * closes admission to the candidate; every successful earlier load must be
 * discarded before the loader can be reused. Neither counts nor BTF metadata
 * replace stock admission. There is no product entry-count limit.
 * After publication the owner may move the whole set and its members to stable
 * active storage, preserving every handle, before clearing only loader.set.
 * All affected typed links, contexts, producers and execution records must be
 * complete. External registrations use their existing effect journals and must
 * be removed before retirement. Ordinary source calls invoke none of this. */
int ebpfos_entry_set_begin(struct ebpfos_entry_set_loader *,ebpfos_u64 entries);
int ebpfos_entry_set_load(struct ebpfos_entry_set_loader *,struct ebpfos_entry_set_member *,
 const struct ebpfos_program_description *,const struct bpf_insn *,const struct bpf_func_info *);
int ebpfos_entry_set_finish(struct ebpfos_entry_set *,ebpfos_u64 handle);
int ebpfos_entry_set_publish(struct ebpfos_entry_set *,struct ebpfos_execution_inventory *,
 struct ebpfos_entry_binding *,const struct ebpfos_drain_scan *,const struct ebpfos_link_scan *);
/* Retirement closes/unbinds a current completely drained set, or checks a
 * detached set's fresh complete zero scan. Closing entries then needs no live
 * binding: no new holder can enter that set. Unpublished sets may be discarded
 * immediately. A failed close retains the member and ordinal for retry. */
int ebpfos_entry_set_retire(struct ebpfos_entry_set *,struct ebpfos_execution_inventory *,
 struct ebpfos_entry_binding *,const struct ebpfos_drain_scan *,ebpfos_u64 handle);
int ebpfos_entry_set_close(struct ebpfos_entry_set *,struct ebpfos_entry_set_member *,ebpfos_u64 handle);
int ebpfos_entry_set_clear(struct ebpfos_entry_set *,ebpfos_u64 handle);
#endif
