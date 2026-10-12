/* SPDX-License-Identifier: GPL-2.0-only */
#include "migration.h"
#include "execution_writer.h"
static int selection_ready(const struct ebpfos_link_scan *selection)
{
 if (selection->error) return selection->error;
 if (!selection->finished || selection->remaining || selection->matches!=1 || !selection->selected) return -EINVAL;
 return 0;
}
long long ebpfos_migration_begin(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_entry_binding *binding, const struct ebpfos_drain_scan *drain,
 const struct ebpfos_link_scan *selection)
{
 if (!inventory || !binding || !drain || !selection) return -EINVAL;
 ebpfos_u64 generation;
 int error=claim(inventory,&generation);
 if (error) return error;
 error=drained(binding,drain,generation);
 if (!error) error=selection_ready(selection);
 if (!error && selection->selected==binding->code_version) error=-EALREADY;
 if (error) {release(inventory,generation);return error;}
 return generation+1;
}
int ebpfos_migration_advance(struct ebpfos_migration_cursor *cursor, ebpfos_u64 token, ebpfos_u64 index)
{
 if (!cursor) return -EINVAL;
 if (!token || cursor->token!=token || cursor->phase!=EBPFOS_MIGRATION_COPYING) return -ESTALE;
 if (index!=cursor->completed || cursor->completed>=cursor->expected) return -EINVAL;
 ++cursor->completed;return 0;
}
static int owned(struct ebpfos_execution_inventory *inventory, struct ebpfos_entry_binding *binding,
                  struct ebpfos_migration_cursor *cursor)
{
 if (!cursor->token || !(cursor->token&1) || cursor->token>(~0ULL>>1) ||
     __sync_val_compare_and_swap(&inventory->generation,0,0)!=cursor->token ||
     cursor->phase!=EBPFOS_MIGRATION_COPYING || cursor->retiring_version!=binding->code_version)
  return -ESTALE;
 if (!__sync_val_compare_and_swap(&binding->closed,0,0)) return -EBUSY;
 return 0;
}
int ebpfos_migration_abort(struct ebpfos_execution_inventory *inventory, struct ebpfos_entry_binding *binding,
 struct ebpfos_effect_ledger *ledger, struct ebpfos_migration_domain *domain, int error)
{
 if (!inventory || !binding || !ledger || !domain) return -EINVAL;
 struct ebpfos_migration_cursor *cursor=&domain->cursor;
 int status=owned(inventory,binding,cursor);
 if (status) return status;
 /* Never release exclusion with a partially changed export table. A previous
  * publication failure may already have reversed this exact ledger. */
 if (ledger->state!=EBPFOS_EFFECT_ROLLED_BACK || ledger->applied) {
  status=ebpfos_effect_rollback(ledger,&domain->exports);
  if (status) return status;
 }
 cursor->phase=EBPFOS_MIGRATION_ABORTED;cursor->error=error;
 release(inventory,cursor->token-1);
 return error;
}
int ebpfos_migration_publish(struct ebpfos_execution_inventory *inventory, struct ebpfos_entry_binding *binding,
 const struct ebpfos_link_scan *selection, struct ebpfos_effect_ledger *ledger,
 struct ebpfos_migration_domain *domain)
{
 if (!inventory || !binding || !selection || !ledger || !domain) return -EINVAL;
 struct ebpfos_migration_cursor *cursor=&domain->cursor;
 struct ebpfos_effect_registry *registry=&domain->exports;
 int error=owned(inventory,binding,cursor);
 if (error) return error;
 if (!cursor->expected || cursor->completed!=cursor->expected) error=-EAGAIN;
 if (!error) error=selection_ready(selection);
 if (!error && (selection->selected==binding->code_version || ledger->owner!=selection->selected)) error=-ESTALE;
 if (error) return error; /* Owner may finish missing copies, or abort. */
 error=ebpfos_effect_apply(ledger,registry);
 if (!error) error=ebpfos_effect_commit(ledger);
 if (error) return ebpfos_migration_abort(inventory,binding,ledger,domain,error);
 binding->code_version=selection->selected;
 cursor->phase=EBPFOS_MIGRATION_PUBLISHED;cursor->error=0;
 __sync_val_compare_and_swap(&binding->closed,1,0);
 release(inventory,cursor->token-1);
 return 0;
}
