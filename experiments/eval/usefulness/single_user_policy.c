// SPDX-License-Identifier: GPL-2.0-only
// Revise the measured policy: avoid retained merges in shared address spaces.
#include "native-types.h"
extern int sysctl_max_map_count;
#ifndef EV_MERGE_MAP_LIMIT
#define EV_MERGE_MAP_LIMIT 128
#endif
int ev_merge_budget_ok(const struct vma_merge_struct *vmg) {
 if(!vmg||!vmg->mm)return 0;
 // This is a conservative policy predicate, not a lifetime/locking proof.
 if(*(const volatile int *)&vmg->mm->mm_users.counter!=1)return 0;
 int count=vmg->mm->map_count;
 if(count<0||count>=EV_MERGE_MAP_LIMIT)return 0;
 int limit=*(const volatile int *)&sysctl_max_map_count;
 return limit>count&&limit-count>16;
}
