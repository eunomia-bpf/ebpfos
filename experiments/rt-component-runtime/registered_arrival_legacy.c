/* SPDX-License-Identifier: GPL-2.0-only */
/* Diagnostic of separately claiming an input and reserving its registered entry. */
#include "../../runtime/link/compiled/registered_arrival.h"
#include <linux/errno.h>
long long ebpfos_arrival_begin_registered(struct ebpfos_program_effect_domain *domain,
 struct ebpfos_execution_slot *execution,const struct ebpfos_effect_registry *registry,
 struct ebpfos_arrival_record *record,struct ebpfos_registered_arrival_entry *entry)
{
 if(!domain || !execution || !registry || !record || !entry)return -EINVAL;
#ifdef EBPFOS_TEST_REGISTERED_ENTRY_HOLD
 ebpfos_test_registered_entry_hold();
#endif
 long long permission=ebpfos_execution_begin_registered(&domain->inventory,execution,&domain->binding,registry,&entry->selection);
 if(permission<0)return permission;
 long long claimant=ebpfos_arrival_claim(&domain->inventory,record,entry->acceptance);
 if(claimant<0)return claimant;
 /* These two positive tickets cannot be one bound-completion ticket. */
 return permission;
}
