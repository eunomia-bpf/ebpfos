/* SPDX-License-Identifier: GPL-2.0-only */
#include <string.h>
#include "abi.h"
#include "layout.h"
#include "step.h"
__u64 NATIVE_WRITE(void *storage, struct observations *r, __u64 delta) {
 struct shared_state s; memcpy(&s, storage, sizeof(s));
 __u64 result = step_write(&s, r, delta);
 memcpy(storage, &s, sizeof(s)); return result;
}
__u64 NATIVE_READ(const void *storage, struct observations *r, __u64 bias) {
 struct shared_state s; memcpy(&s, storage, sizeof(s));
 return step_read(&s, r, bias);
}
#ifndef REORDERED
#include "migration.h"
void native_migrate(void *storage, struct observations *r) {
 struct shared_state s; memcpy(&s, storage, sizeof(s));
 step_migrate(&s, r); memcpy(storage, &s, sizeof(s));
}
#endif
