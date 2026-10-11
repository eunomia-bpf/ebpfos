/* SPDX-License-Identifier: GPL-2.0-only */
#include <string.h>
#include "abi.h"
#include "layout.h"
#include "step.h"
/* memcpy gives the C object its compiled layout without aliasing two types. */
__u64 NATIVE_ENTRY(void *storage, struct observations *r, __u64 delta) {
 struct shared_state s; memcpy(&s, storage, sizeof(s));
 __u64 result = step_effect(&s, r, delta);
 memcpy(storage, &s, sizeof(s)); return result;
}
