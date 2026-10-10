// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: individually valid inverses of dependent state changes.
 * The reverse-order control is confined to this fixture, not a kernel change. */
#include <linux/module.h>
#include <linux/notifier.h>
#include <linux/mutex.h>
#include <linux/ktime.h>
#define APPLY 10UL
#define UNDO 11UL
#define TRACE_SLOTS 5U
struct endpoint { struct notifier_block nb; unsigned slot; };
struct step { unsigned code; u64 before, after; int rc; };
struct sample {
 struct blocking_notifier_head blocking;
 struct raw_notifier_head raw;
 struct mutex raw_lock;
 struct endpoint endpoint[3];
 unsigned kind, effect, method, factor, quotient, steps, errors;
 unsigned applies[3], undoes[3];
 u64 initial, delta, value, failure_value, division_remainder;
 struct step trace[TRACE_SLOTS];
};
static struct sample s;
static int change_shared(struct notifier_block *nb, unsigned long action, void *data)
{
 struct endpoint *e = container_of(nb, struct endpoint, nb);
 unsigned i = e->slot, code;
 u64 before = s.value;
 int rc = NOTIFY_OK;
 if (data != &s || s.steps >= TRACE_SLOTS) { s.errors++; return NOTIFY_BAD; }
 if (action == APPLY) {
  code = i; s.applies[i]++;
  if (i == 0) s.value += s.delta;
  else if (i == 1) {
   if (s.effect) s.value *= s.factor;
   else s.value += s.factor;
  } else {
   s.failure_value = s.value; /* Veto has no partial state to undo. */
   rc = notifier_from_errno(-EIO);
  }
 } else if (action == UNDO) {
  code = 10+i; s.undoes[i]++;
  if (i == 0) s.value -= s.delta;
  else if (i == 1) {
   if (s.effect) {
    s.division_remainder = s.value % s.factor;
    s.value /= s.factor;
   } else s.value -= s.factor;
  } else { s.errors++; rc = NOTIFY_BAD; }
 } else { s.errors++; return NOTIFY_BAD; }
 s.trace[s.steps++] = (struct step){code, before, s.value, rc};
 return rc;
}
static int register_endpoint(unsigned i)
{
 int rc;
 if (!s.kind) return blocking_notifier_chain_register(&s.blocking, &s.endpoint[i].nb);
 mutex_lock(&s.raw_lock);
 rc = raw_notifier_chain_register(&s.raw, &s.endpoint[i].nb);
 mutex_unlock(&s.raw_lock);
 return rc;
}
static int unregister_endpoint(unsigned i)
{
 int rc;
 if (!s.kind) return blocking_notifier_chain_unregister(&s.blocking, &s.endpoint[i].nb);
 mutex_lock(&s.raw_lock);
 rc = raw_notifier_chain_unregister(&s.raw, &s.endpoint[i].nb);
 mutex_unlock(&s.raw_lock);
 return rc;
}
static int run_case(unsigned index, unsigned kind, unsigned effect, unsigned method, u64 initial, unsigned factor, unsigned quotient)
{
 const unsigned register_order[3] = {2,0,1};
 unsigned registered = 0, i, head_empty;
 u64 begin_ns, end_ns, expected;
 int rc = 0, undo_rc[2] = {0,0}, error = 0;
 memset(&s, 0, sizeof(s));
 s.kind = kind; s.effect = effect; s.method = method; s.factor = factor; s.quotient = quotient;
 s.initial = s.value = initial; s.delta = factor*quotient;
 BLOCKING_INIT_NOTIFIER_HEAD(&s.blocking); RAW_INIT_NOTIFIER_HEAD(&s.raw);
 mutex_init(&s.raw_lock);
 for (i = 0; i < 3; i++) {
  s.endpoint[i].slot = i; s.endpoint[i].nb.notifier_call = change_shared;
  s.endpoint[i].nb.priority = 30-10*i;
 }
 for (i = 0; i < 3; i++) {
  error = register_endpoint(register_order[i]);
  if (error) goto cleanup;
  registered++;
 }
 if (kind) mutex_lock(&s.raw_lock);
 begin_ns = ktime_get_ns();
 if (!method) {
  rc = kind ? raw_notifier_call_chain_robust(&s.raw, APPLY, UNDO, &s) :
   blocking_notifier_call_chain_robust(&s.blocking, APPLY, UNDO, &s);
 } else {
  rc = kind ? raw_notifier_call_chain(&s.raw, APPLY, &s) :
   blocking_notifier_call_chain(&s.blocking, APPLY, &s);
  /* Separate mathematical/control experiment: ordinary native forward call,
   * then exactly these two known successful callbacks in reverse order.
   * No generalized ledger, wrapper or changed native robust implementation. */
  undo_rc[0] = s.endpoint[1].nb.notifier_call(&s.endpoint[1].nb, UNDO, &s);
  undo_rc[1] = s.endpoint[0].nb.notifier_call(&s.endpoint[0].nb, UNDO, &s);
 }
 end_ns = ktime_get_ns();
 if (kind) mutex_unlock(&s.raw_lock);
cleanup:
 while (registered) {
  int cleanup_rc = unregister_endpoint(register_order[--registered]);
  if (cleanup_rc && !error) error = cleanup_rc;
 }
 if (error) return error;
 head_empty = kind ? !rcu_access_pointer(s.raw.head) : !rcu_access_pointer(s.blocking.head);
 expected = initial + (effect && !method ? (factor-1)*quotient : 0);
 if (s.value != expected || s.division_remainder || s.errors || !head_empty ||
     s.steps != 5 || rc != notifier_from_errno(-EIO) ||
     (method && (undo_rc[0] != NOTIFY_OK || undo_rc[1] != NOTIFY_OK))) return -EINVAL;
 for (i = 0; i < 3; i++) {
  if (s.applies[i] != 1 || s.undoes[i] != (i < 2)) return -EINVAL;
  if (s.trace[i].code != i) return -EINVAL;
 }
 if (s.trace[3].code != (method ? 11 : 10) || s.trace[4].code != (method ? 10 : 11) ||
     s.trace[3].rc != NOTIFY_OK || s.trace[4].rc != NOTIFY_OK) return -EINVAL;
 pr_info("PX1_ROW index=%u kind=%u effect=%u method=%u initial=%llu factor=%u quotient=%u delta=%llu final=%llu residual=%llu restored=%u failure_value=%llu division_remainder=%llu rc=%d decoded_errno=%d undo_rc0=%d undo_rc1=%d empty_head=%u errors=%u steps=%u apply0=%u apply1=%u apply2=%u undo0=%u undo1=%u undo2=%u code0=%u before0=%llu after0=%llu step_rc0=%d code1=%u before1=%llu after1=%llu step_rc1=%d code2=%u before2=%llu after2=%llu step_rc2=%d code3=%u before3=%llu after3=%llu step_rc3=%d code4=%u before4=%llu after4=%llu step_rc4=%d begin_ns=%llu end_ns=%llu call_ns=%llu\n",
  index, kind, effect, method, s.initial, factor, quotient, s.delta, s.value, s.value-s.initial,
  s.value == s.initial, s.failure_value, s.division_remainder, rc, notifier_to_errno(rc),
  undo_rc[0], undo_rc[1], head_empty, s.errors, s.steps,
  s.applies[0], s.applies[1], s.applies[2], s.undoes[0], s.undoes[1], s.undoes[2],
  s.trace[0].code, s.trace[0].before, s.trace[0].after, s.trace[0].rc,
  s.trace[1].code, s.trace[1].before, s.trace[1].after, s.trace[1].rc,
  s.trace[2].code, s.trace[2].before, s.trace[2].after, s.trace[2].rc,
  s.trace[3].code, s.trace[3].before, s.trace[3].after, s.trace[3].rc,
  s.trace[4].code, s.trace[4].before, s.trace[4].after, s.trace[4].rc,
  begin_ns, end_ns, end_ns-begin_ns);
 return 0;
}
static int __init probe_init(void)
{
 unsigned kind, effect, method, value_slot, factor_slot, quotient_slot, index = 0;
 int error;
 for (kind = 0; kind < 2; kind++) for (effect = 0; effect < 2; effect++) for (method = 0; method < 2; method++)
  for (value_slot = 0; value_slot < 2; value_slot++) for (factor_slot = 0; factor_slot < 2; factor_slot++)
   for (quotient_slot = 0; quotient_slot < 2; quotient_slot++, index++) {
    error = run_case(index, kind, effect, method, value_slot ? 17 : 0,
                     factor_slot ? 8 : 2, quotient_slot ? 7 : 1);
    if (error) { pr_err("PX1_FAIL index=%u error=%d\n", index, error); return error; }
   }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Shared notifier effects require their composition's correct inverse order");
