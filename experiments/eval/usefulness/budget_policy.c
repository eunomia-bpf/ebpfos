// SPDX-License-Identifier: GPL-2.0-only
// Proposed ordinary kernel policy, compiled as C against native-image types.
#include "native-types.h"
extern int sysctl_max_map_count;
int ev_merge_budget_ok(const struct vma_merge_struct *vmg) {
 if(!vmg||!vmg->mm)return 0;
 int count=vmg->mm->map_count;
 if(count<0||count>=128)return 0;
 int limit=*(const volatile int *)&sysctl_max_map_count;
 return limit>count&&limit-count>16;
}
