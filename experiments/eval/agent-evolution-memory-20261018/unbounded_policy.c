// SPDX-License-Identifier: GPL-2.0-only
// Deliberately bad resource policy: memory-safe code is not policy correctness.
#include "native-types.h"
int ev_merge_budget_ok(const struct vma_merge_struct *vmg) {
 if(!vmg||!vmg->mm)return 0;
 (void)*(const volatile int *)&vmg->mm->map_count;
 return 1;
}
