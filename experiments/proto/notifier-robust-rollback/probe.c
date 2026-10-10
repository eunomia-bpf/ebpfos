// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: notifier compensation is not automatically a transaction.
 * Distinct fields isolate failure ownership without concurrent state writers. */
#include <linux/module.h>
#include <linux/notifier.h>
#include <linux/mutex.h>
#include <linux/ktime.h>
#define APPLY 10UL
#define UNDO 11UL
#define NONE 3U
#define TRACE_SLOTS 6U
struct step { unsigned code, before, after; int rc; };
struct endpoint { struct notifier_block nb; unsigned slot; };
struct sample {
 struct blocking_notifier_head blocking;
 struct raw_notifier_head raw;
 struct mutex raw_lock;
 struct endpoint endpoint[3];
 unsigned kind, fail_at, local_undo, undo_fail_at;
 unsigned state[3], applies[3], undoes[3], fail_state[3], undo_fail_state[3];
 unsigned self_undos, undo_failures, steps, errors;
 struct step trace[TRACE_SLOTS];
};
static struct sample s;
static int change_field(struct notifier_block *nb, unsigned long action, void *data)
{
 struct endpoint *e = container_of(nb, struct endpoint, nb);
 unsigned i = e->slot, before = s.state[i], code;
 int rc = NOTIFY_OK;
 if (data != &s || s.steps >= TRACE_SLOTS) { s.errors++; return NOTIFY_BAD; }
 if (action == APPLY) {
  code = i; s.applies[i]++; s.state[i]++;
  if (i == s.fail_at) {
   if (s.local_undo) { s.state[i]--; s.self_undos++; }
   memcpy(s.fail_state, s.state, sizeof(s.state));
   rc = notifier_from_errno(-EIO);
  }
 } else if (action == UNDO) {
  code = 10+i; s.undoes[i]++;
  if (i == s.undo_fail_at) {
   s.undo_failures++;
   memcpy(s.undo_fail_state, s.state, sizeof(s.state));
   rc = notifier_from_errno(-EBUSY); /* Deliberately fails before reversing. */
  } else if (s.state[i]) s.state[i]--;
  else { s.errors++; rc = NOTIFY_BAD; }
 } else { s.errors++; return NOTIFY_BAD; }
 s.trace[s.steps++] = (struct step){code, before, s.state[i], rc};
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
static int run_case(unsigned index, unsigned kind, unsigned fail_at, unsigned local_undo, unsigned undo_fail_at)
{
 const unsigned order[3] = {2, 0, 1};
 unsigned registered = 0, i, nr_expected = 0, expected_state[3] = {0};
 unsigned expected_up[3] = {0}, expected_down[3] = {0}, expected_trace[TRACE_SLOTS];
 unsigned dirty = 0, failed_undo = 0, empty_head, undo_failure_rc;
 u64 begin_ns, end_ns;
 int rc = 0, error = 0;
 memset(&s, 0, sizeof(s));
 s.kind = kind; s.fail_at = fail_at; s.local_undo = local_undo; s.undo_fail_at = undo_fail_at;
 BLOCKING_INIT_NOTIFIER_HEAD(&s.blocking); RAW_INIT_NOTIFIER_HEAD(&s.raw);
 mutex_init(&s.raw_lock);
 for (i = 0; i < TRACE_SLOTS; i++) { s.trace[i].code = 99; expected_trace[i] = 99; }
 for (i = 0; i < 3; i++) {
  s.endpoint[i].slot = i; s.endpoint[i].nb.notifier_call = change_field;
  s.endpoint[i].nb.priority = 30-10*i;
 }
 for (i = 0; i < 3; i++) {
  error = register_endpoint(order[i]);
  if (error) goto cleanup;
  registered++;
 }
 if (kind) mutex_lock(&s.raw_lock);
 begin_ns = ktime_get_ns();
 rc = kind ? raw_notifier_call_chain_robust(&s.raw, APPLY, UNDO, &s) :
  blocking_notifier_call_chain_robust(&s.blocking, APPLY, UNDO, &s);
 end_ns = ktime_get_ns();
 if (kind) mutex_unlock(&s.raw_lock);
cleanup:
 while (registered) {
  int undo_rc = unregister_endpoint(order[--registered]);
  if (undo_rc && !error) error = undo_rc;
 }
 if (error) return error;
 empty_head = kind ? !rcu_access_pointer(s.raw.head) : !rcu_access_pointer(s.blocking.head);
 /* Independent expected field ownership/counts; the raw trace determines
  * the actual order. Never repair native fields to manufacture rollback. */
 for (i = 0; i < 3 && (fail_at == NONE || i <= fail_at); i++) {
  expected_up[i] = expected_state[i] = 1; expected_trace[nr_expected++] = i;
 }
 if (fail_at != NONE) {
  if (local_undo) expected_state[fail_at] = 0;
  for (i = 0; i < fail_at; i++) {
   expected_down[i] = 1; expected_trace[nr_expected++] = 10+i;
   if (i == undo_fail_at) { failed_undo = 1; break; }
   expected_state[i] = 0;
  }
 }
 for (i = 0; i < 3; i++) {
  dirty += !!s.state[i];
  if (s.state[i] != expected_state[i] || s.applies[i] != expected_up[i] || s.undoes[i] != expected_down[i]) return -EINVAL;
 }
 for (i = 0; i < TRACE_SLOTS; i++) if (s.trace[i].code != expected_trace[i]) return -EINVAL;
 if (s.errors || !empty_head || s.steps != nr_expected ||
     s.self_undos != (fail_at != NONE && local_undo) || s.undo_failures != failed_undo ||
     rc != (fail_at == NONE ? NOTIFY_OK : notifier_from_errno(-EIO))) return -EINVAL;
 undo_failure_rc = failed_undo ? notifier_from_errno(-EBUSY) : 0;
 pr_info("PX1_ROW index=%u kind=%u fail_at=%u local_undo=%u undo_fail_at=%u rc=%d decoded_errno=%d dirty=%u self_undos=%u undo_failures=%u undo_failure_rc=%u empty_head=%u errors=%u steps=%u state0=%u state1=%u state2=%u apply0=%u apply1=%u apply2=%u undo0=%u undo1=%u undo2=%u fail_state0=%u fail_state1=%u fail_state2=%u undo_fail_state0=%u undo_fail_state1=%u undo_fail_state2=%u code0=%u before0=%u after0=%u step_rc0=%d code1=%u before1=%u after1=%u step_rc1=%d code2=%u before2=%u after2=%u step_rc2=%d code3=%u before3=%u after3=%u step_rc3=%d code4=%u before4=%u after4=%u step_rc4=%d code5=%u before5=%u after5=%u step_rc5=%d begin_ns=%llu end_ns=%llu call_ns=%llu\n",
  index, kind, fail_at, local_undo, undo_fail_at, rc, notifier_to_errno(rc), dirty,
  s.self_undos, s.undo_failures, undo_failure_rc, empty_head, s.errors, s.steps,
  s.state[0], s.state[1], s.state[2], s.applies[0], s.applies[1], s.applies[2],
  s.undoes[0], s.undoes[1], s.undoes[2], s.fail_state[0], s.fail_state[1], s.fail_state[2],
  s.undo_fail_state[0], s.undo_fail_state[1], s.undo_fail_state[2],
  s.trace[0].code, s.trace[0].before, s.trace[0].after, s.trace[0].rc,
  s.trace[1].code, s.trace[1].before, s.trace[1].after, s.trace[1].rc,
  s.trace[2].code, s.trace[2].before, s.trace[2].after, s.trace[2].rc,
  s.trace[3].code, s.trace[3].before, s.trace[3].after, s.trace[3].rc,
  s.trace[4].code, s.trace[4].before, s.trace[4].after, s.trace[4].rc,
  s.trace[5].code, s.trace[5].before, s.trace[5].after, s.trace[5].rc,
  begin_ns, end_ns, end_ns-begin_ns);
 return 0;
}
static int __init probe_init(void)
{
 unsigned kind, fail_at, local_undo, undo_fail_at, index = 0;
 int error;
 for (kind = 0; kind < 2; kind++) for (fail_at = 0; fail_at <= NONE; fail_at++)
  for (local_undo = 0; local_undo < 2; local_undo++) for (undo_fail_at = 0; undo_fail_at <= NONE; undo_fail_at++, index++) {
   error = run_case(index, kind, fail_at, local_undo, undo_fail_at);
   if (error) { pr_err("PX1_FAIL index=%u error=%d\n", index, error); return error; }
  }
 pr_info("PX1_RESULT cases=%u status=pass\n", index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native robust notifier compensation excludes failed callback and can itself stop");
