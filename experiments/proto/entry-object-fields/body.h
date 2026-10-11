/* SPDX-License-Identifier: GPL-2.0-only */
static BODY_NOINLINE unsigned entry_body(__u64 seed, unsigned operation, unsigned pause) {
 struct answer *a = body_answer();
 if (operation == ED_INIT) { a->object_errors += object_publish(0, 0); return 0; }
 if (operation == ED_REPLACE || operation == ED_REPLACE_MUTATE) {
  a->object_errors += object_publish(1, operation == ED_REPLACE_MUTATE); return 0;
 }
 if (operation == ED_CLEANUP) { a->object_errors += object_cleanup(); return 0; }
 if (operation == ED_CLOSE) {
  __sync_fetch_and_or(&a->gate, ED_CLOSED); a->close_calls++; return 0;
 }
 if (operation == ED_OPEN) {
  if (__sync_val_compare_and_swap(&a->gate, ED_CLOSED, 0) != ED_CLOSED) a->open_errors++;
  else a->open_calls++;
  return 0;
 }
 if (operation != ED_CALL_AFTER && operation != ED_CALL_SPLIT) return 0;
 a->attempts++;
 __u64 seen = __sync_fetch_and_add(&a->gate, 0); a->seen_gate = seen;
 if ((seen & ED_CLOSED) || seen >= 8) { a->denied++; return 0; }
 struct pair_state *reference = object_acquire();
 if (!reference) { a->object_errors++; return 0; }
 a->acquires++;
 volatile __u64 locals[4]; unsigned errors = 0;
 BODY_UNROLL
 for (unsigned i = 0; i < 4; i++) locals[i] = seed + i;
 __u64 left = 0;
 if (operation == ED_CALL_SPLIT) { left = BODY_READ(reference->left); a->left = left; }
 if (pause) entry_fields_pause();
 __u64 observed = __sync_val_compare_and_swap(&a->gate, seen, seen + 1);
 a->cas_observed = observed; a->cas_attempts++;
 BODY_UNROLL
 for (unsigned i = 0; i < 4; i++) errors += locals[i] != seed + i;
 a->local_errors += errors;
 if (observed != seen) { a->denied++; object_drop(reference); return 0; }
 a->admitted++;
 if (operation == ED_CALL_AFTER) left = BODY_READ(reference->left);
 __u64 right = BODY_READ(reference->right);
 a->left = left; a->right = right; a->selected_id = BODY_READ(reference->id);
 call_a(seed ^ left); call_b((seed + 1) ^ right); a->calls++;
 object_drop(reference); __sync_fetch_and_sub(&a->gate, 1); return 0;
}
