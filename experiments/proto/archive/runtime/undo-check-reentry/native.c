/* SPDX-License-Identifier: GPL-2.0-only */
#include "abi.h"
#include "steps.h"
void native_call(struct shared_state *s, struct observations *r, __u64 delta) { step_call(s, r, delta); }
void native_migrate(struct shared_state *s, struct undo_record *j, struct observations *r) { step_migrate(s, j, r); }
void native_check(struct shared_state *s, struct undo_record *j, struct observations *r) { step_check(s, j, r); }
void native_apply(struct shared_state *s, struct undo_record *j, struct observations *r, unsigned recheck) { step_apply(s, j, r, recheck); }
