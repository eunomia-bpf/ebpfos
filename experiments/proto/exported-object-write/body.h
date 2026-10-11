/* SPDX-License-Identifier: GPL-2.0-only */
/* Caller-context verification keeps the actual owning reference at this call. */
static BODY_NOINLINE unsigned write_reference(struct counter_state *reference, __u64 delta) {
 struct answer *a = body_answer();
 __u64 before = __sync_fetch_and_add(&reference->value, delta), after = before + delta;
 a->before = before; a->after = after; a->selected_id = BODY_READ(reference->id);
 call_a(after); call_b(after + 1); a->calls++;
 object_drop(reference); return 0;
}
static BODY_NOINLINE unsigned entry_body(__u64 delta, unsigned operation) {
 struct answer *a = body_answer();
 if (operation == EO_INIT || operation == EO_COPY) { a->object_errors += object_publish(operation == EO_COPY); return 0; }
 if (operation == EO_SAMPLE) { a->object_errors += object_sample(); return 0; }
 if (operation == EO_CLEANUP) { a->object_errors += object_cleanup(); return 0; }
 if (operation == EO_CLOSE) { __sync_fetch_and_or(&a->gate, EO_CLOSED); a->close_calls++; return 0; }
 if (operation == EO_OPEN) {
  if (__sync_val_compare_and_swap(&a->gate, EO_CLOSED, 0) != EO_CLOSED) a->open_errors++;
  else a->open_calls++;
  return 0;
 }
 if (operation != EO_EXPORT && operation != EO_CONSUME && operation != EO_CALL) return 0;
 a->attempts++;
 __u64 seen = __sync_fetch_and_add(&a->gate, 0);
 if ((seen & EO_CLOSED) || seen >= 8 || __sync_val_compare_and_swap(&a->gate, seen, seen + 1) != seen) { a->denied++; return 0; }
 a->admitted++;
 if (operation == EO_EXPORT) {
  a->object_errors += object_export(); a->exports++; a->source_references++;
 } else if (operation == EO_CONSUME) {
  struct counter_state *reference = object_consume();
  if (reference) { a->consumes++; a->source_references++; write_reference(reference, delta); }
  else a->object_errors++;
 } else {
  struct counter_state *reference = object_acquire();
  if (reference) { a->source_references++; write_reference(reference, delta); }
  else a->object_errors++;
 }
 a->entries++; __sync_fetch_and_sub(&a->gate, 1); return 0;
}
