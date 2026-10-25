/* SPDX-License-Identifier: GPL-2.0-only */
#include "effects.h"
#include "execution_writer.h"
int ebpfos_execution_publish_effects(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_entry_binding *binding, const struct ebpfos_drain_scan *drain,
 const struct ebpfos_link_scan *selection, struct ebpfos_effect_ledger *ledger,
 struct ebpfos_effect_registry *registry)
{
 if (!inventory || !binding || !drain || !selection || !ledger || !registry) return -EINVAL;
 ebpfos_u64 generation;
 int error=claim(inventory,&generation);
 if (error) return error;
 error=drained(binding,drain,generation);
 if (!error) {
  if (selection->error) error=selection->error;
  else if (!selection->finished || selection->remaining || selection->matches!=1 || !selection->selected)
   error=-EINVAL;
  else if (ledger->owner!=selection->selected) error=-ESTALE;
 }
 if (!error) {
  error=ebpfos_effect_apply(ledger,registry,generation+1);
  if (!error) error=ebpfos_effect_commit(ledger);
  if (error) {
   int rollback=ebpfos_effect_rollback(ledger,registry);
   /* An unrepresentable inverse leaves admission closed. It is never hidden
    * by the original failure or permission to execute a partially bound graph. */
   if (rollback) error=rollback;
  } else {
   binding->code_version=selection->selected;
   binding->incarnation=generation+1;
   __sync_val_compare_and_swap(&binding->closed,1,0);
  }
 }
 release(inventory,generation);
 return error;
}
int ebpfos_execution_remove_effects(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_entry_binding *binding, const struct ebpfos_drain_scan *drain,
 struct ebpfos_effect_ledger *ledger, struct ebpfos_effect_registry *registry)
{
 if (!inventory || !binding || !drain || !ledger || !registry) return -EINVAL;
 ebpfos_u64 generation;
 int error=claim(inventory,&generation);
 if (error) return error;
 error=drained(binding,drain,generation);
 if (!error) error=ebpfos_effect_remove(ledger,registry);
 if (!error && binding->code_version==ledger->owner && binding->incarnation==ledger->incarnation) {
  binding->code_version=0;binding->incarnation=0;
 }
 release(inventory,generation);
 return error;
}
