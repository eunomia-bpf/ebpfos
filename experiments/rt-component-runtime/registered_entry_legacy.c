/* SPDX-License-Identifier: GPL-2.0-only */
/* Diagnostic of sampling a registration before bound execution reservation. */
#include "../../runtime/link/compiled/registered_entry.h"
#include <linux/errno.h>
long long ebpfos_execution_begin_registered(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_execution_slot *execution,struct ebpfos_entry_binding *binding,
 const struct ebpfos_effect_registry *registry,struct ebpfos_registered_entry *entry)
{
 if(!inventory || !execution || !binding || !registry || !entry || entry->slot>=EBPFOS_EFFECT_CAPACITY)return -EINVAL;
 entry->target=registry->cells[entry->slot].target;entry->registration=registry->cells[entry->slot].incarnation;
#ifdef EBPFOS_TEST_REGISTERED_ENTRY_HOLD
 ebpfos_test_registered_entry_hold();
#endif
 return ebpfos_execution_begin_bound(inventory,execution,binding,entry->kind);
}
