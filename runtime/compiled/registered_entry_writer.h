/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_REGISTERED_ENTRY_WRITER_H
#define EBPFOS_REGISTERED_ENTRY_WRITER_H
#include "registered_entry.h"
#include <linux/errno.h>
/* Caller owns the associated inventory writer and checked/retained the slot
 * index before any mutable call. Registry and binding share that inventory. */
static inline __attribute__((always_inline)) int select_registered_target(
 const struct ebpfos_entry_binding *binding,const struct ebpfos_effect_registry *registry,
 unsigned int slot,struct ebpfos_effect_cell *selected)
{
 const struct ebpfos_effect_cell *cell=&registry->cells[slot];
 if(!cell->target || cell->owner!=binding->code_version || cell->incarnation!=binding->incarnation)return -ESTALE;
 *selected=*cell;return 0;
}
#endif
