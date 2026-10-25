/* SPDX-License-Identifier: GPL-2.0-only */
#include "effects.h"
#include <linux/errno.h>
static int same(const struct ebpfos_effect_cell *a, const struct ebpfos_effect_cell *b)
{ return a->owner == b->owner && a->target == b->target && a->incarnation == b->incarnation; }
int ebpfos_effect_begin(struct ebpfos_effect_ledger *ledger, ebpfos_u64 owner, unsigned int count)
{
 if (!ledger) return -EINVAL;
 if (!owner || !count) return -EINVAL;
 if (count > EBPFOS_EFFECT_CAPACITY) return -ENOSPC;
 if (ledger->state == EBPFOS_EFFECT_PUBLISHED || ledger->applied) return -EBUSY;
 for (unsigned int i=0; i<EBPFOS_EFFECT_CAPACITY; ++i) {
  ledger->records[i].before.owner=0; ledger->records[i].before.target=0; ledger->records[i].before.incarnation=0;
  ledger->records[i].after.owner=0; ledger->records[i].after.target=0; ledger->records[i].after.incarnation=0;
  ledger->records[i].slot=0; ledger->records[i].state=EBPFOS_EFFECT_PENDING;
 }
 ledger->owner=owner; ledger->incarnation=0; ledger->expected=count; ledger->recorded=0; ledger->applied=0;
 ledger->state=EBPFOS_EFFECT_PREPARED;
 return 0;
}
int ebpfos_effect_record(struct ebpfos_effect_ledger *ledger, const struct ebpfos_effect_registry *registry,
                           unsigned int slot, ebpfos_u64 target)
{
 if (!ledger || !registry) return -EINVAL;
 if (slot>=EBPFOS_EFFECT_CAPACITY || !target || !ledger->owner) return -EINVAL;
 if (ledger->state!=EBPFOS_EFFECT_PREPARED || ledger->applied) return -EBUSY;
 if (ledger->recorded>=ledger->expected || ledger->recorded>=EBPFOS_EFFECT_CAPACITY) return -ENOSPC;
 for (unsigned int i=0; i<EBPFOS_EFFECT_CAPACITY; ++i)
  if (i<ledger->recorded && ledger->records[i].slot==slot) return -EEXIST;
 const struct ebpfos_effect_cell *cell=&registry->cells[slot];
 if ((!cell->owner)!=(!cell->target) || (!cell->owner)!=(!cell->incarnation)) return -EINVAL;
 struct ebpfos_effect_record *record=&ledger->records[ledger->recorded];
 record->before=*cell; record->after.owner=ledger->owner; record->after.target=target; record->after.incarnation=0;
 record->slot=slot; record->state=EBPFOS_EFFECT_PENDING;
 ++ledger->recorded;
 return 0;
}
int ebpfos_effect_apply(struct ebpfos_effect_ledger *ledger, struct ebpfos_effect_registry *registry, ebpfos_u64 incarnation)
{
 if (!ledger || !registry) return -EINVAL;
 if (ledger->state!=EBPFOS_EFFECT_PREPARED || ledger->applied) return -EBUSY;
 if (!incarnation || !(incarnation&1) || incarnation>(~0ULL>>1)) return -EINVAL;
 if (!ledger->expected || ledger->recorded!=ledger->expected || ledger->recorded>EBPFOS_EFFECT_CAPACITY)
  return -EINVAL;
 ledger->incarnation=incarnation;
 for (unsigned int i=0; i<EBPFOS_EFFECT_CAPACITY; ++i) {
  if (i>=ledger->recorded) break;
  struct ebpfos_effect_record *record=&ledger->records[i];
  if (record->slot>=EBPFOS_EFFECT_CAPACITY || record->state!=EBPFOS_EFFECT_PENDING ||
      record->after.owner!=ledger->owner || !record->after.target) return -EINVAL;
  struct ebpfos_effect_cell *cell=&registry->cells[record->slot];
  if (!same(cell,&record->before)) return -ESTALE;
  record->after.incarnation=incarnation;
  *cell=record->after; record->state=EBPFOS_EFFECT_APPLIED; ++ledger->applied;
 }
 return 0;
}
int ebpfos_effect_rollback(struct ebpfos_effect_ledger *ledger, struct ebpfos_effect_registry *registry)
{
 if (!ledger || !registry) return -EINVAL;
 if (ledger->state!=EBPFOS_EFFECT_PREPARED || ledger->applied>EBPFOS_EFFECT_CAPACITY) return -EINVAL;
 /* Validate every inverse before changing anything. Exclusion held by the
  * caller prevents a third party from invalidating these comparisons. */
 for (unsigned int i=0; i<EBPFOS_EFFECT_CAPACITY; ++i) {
  if (i>=ledger->applied) break;
  struct ebpfos_effect_record *record=&ledger->records[i];
  if (record->slot>=EBPFOS_EFFECT_CAPACITY || record->state!=EBPFOS_EFFECT_APPLIED ||
      !same(&registry->cells[record->slot],&record->after)) return -ESTALE;
 }
 for (unsigned int n=0; n<EBPFOS_EFFECT_CAPACITY; ++n) {
  if (!ledger->applied) break;
  unsigned int i=ledger->applied-1;
  if (i>=EBPFOS_EFFECT_CAPACITY) return -EINVAL;
  struct ebpfos_effect_record *record=&ledger->records[i];
  if (record->slot>=EBPFOS_EFFECT_CAPACITY) return -EINVAL;
  registry->cells[record->slot]=record->before;
  record->state=EBPFOS_EFFECT_REVERSED; --ledger->applied;
 }
 ledger->state=EBPFOS_EFFECT_ROLLED_BACK;
 return 0;
}
int ebpfos_effect_commit(struct ebpfos_effect_ledger *ledger)
{
 if (!ledger) return -EINVAL;
 if (ledger->state!=EBPFOS_EFFECT_PREPARED || !ledger->incarnation || !ledger->expected ||
     ledger->recorded!=ledger->expected || ledger->applied!=ledger->recorded ||
     ledger->recorded>EBPFOS_EFFECT_CAPACITY) return -EINVAL;
 /* Abort inverses name the post-drain predecessor. Once published, removal
  * unregisters these bindings; it must not resurrect a removed predecessor. */
 for (unsigned int i=0; i<EBPFOS_EFFECT_CAPACITY; ++i) {
  if (i>=ledger->recorded) break;
  ledger->records[i].before.owner=0; ledger->records[i].before.target=0; ledger->records[i].before.incarnation=0;
  ledger->records[i].state=EBPFOS_EFFECT_COMMITTED;
 }
 ledger->state=EBPFOS_EFFECT_PUBLISHED;
 return 0;
}
int ebpfos_effect_remove(struct ebpfos_effect_ledger *ledger, struct ebpfos_effect_registry *registry)
{
 if (!ledger || !registry) return -EINVAL;
 if (ledger->state==EBPFOS_EFFECT_REMOVED) return -EALREADY;
 if (ledger->state!=EBPFOS_EFFECT_PUBLISHED || !ledger->incarnation || ledger->recorded>EBPFOS_EFFECT_CAPACITY) return -EINVAL;
 for (unsigned int i=0; i<EBPFOS_EFFECT_CAPACITY; ++i) {
  if (i>=ledger->recorded) break;
  struct ebpfos_effect_record *record=&ledger->records[i];
  if (record->slot>=EBPFOS_EFFECT_CAPACITY || record->state!=EBPFOS_EFFECT_COMMITTED) return -EINVAL;
  struct ebpfos_effect_cell *cell=&registry->cells[record->slot];
  if (cell->owner==ledger->owner && cell->incarnation==ledger->incarnation && !same(cell,&record->after)) return -ESTALE;
 }
 for (unsigned int i=0; i<EBPFOS_EFFECT_CAPACITY; ++i) {
  if (i>=ledger->recorded) break;
  struct ebpfos_effect_record *record=&ledger->records[i];
  if (record->slot>=EBPFOS_EFFECT_CAPACITY) return -EINVAL;
  struct ebpfos_effect_cell *cell=&registry->cells[record->slot];
  if (cell->owner==ledger->owner && cell->incarnation==ledger->incarnation) { cell->target=0; cell->owner=0; cell->incarnation=0; }
  record->state=EBPFOS_EFFECT_REVERSED;
 }
 ledger->applied=0; ledger->state=EBPFOS_EFFECT_REMOVED;
 return 0;
}
