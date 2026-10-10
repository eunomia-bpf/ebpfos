// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: sleepable notifier unlinking and callback-return joins.
 * Module text, notifier blocks, chain heads and state remain resident. */
#include <linux/module.h>
#include <linux/notifier.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/delay.h>

struct sample {
 struct blocking_notifier_head blocking;
 struct srcu_notifier_head srcu;
 struct notifier_block nb;
 struct completion entered, gate, caller_done[2], late_started, unregister_started, unregister_done;
 struct hrtimer timer;
 atomic_t entries, active, completed, value, errors;
 unsigned kind, before_value, after_value, wake_value, wake_active, wake_unregistered;
 int caller_rc[2], unregister_rc;
 u64 entry_ns, body_end_ns, caller_begin_ns[2], caller_end_ns[2];
 u64 unregister_begin_ns, unregister_end_ns, wake_ns;
};
static struct sample s;
static bool empty(void)
{
 return s.kind ? !rcu_access_pointer(s.srcu.head) : !rcu_access_pointer(s.blocking.head);
}
static int callback(struct notifier_block *nb, unsigned long event, void *data)
{
 unsigned ordinal = atomic_inc_return(&s.entries);
 if (ordinal != 1) { atomic_inc(&s.errors); return NOTIFY_BAD; }
 s.entry_ns = ktime_get_ns();
 s.before_value = atomic_inc_return(&s.value);
 atomic_set(&s.active, 1);
 complete(&s.entered);
 wait_for_completion(&s.gate);
 s.after_value = atomic_inc_return(&s.value);
 s.body_end_ns = ktime_get_ns();
 atomic_set(&s.active, 0);
 atomic_inc(&s.completed);
 return NOTIFY_OK;
}
static int caller(void *arg)
{
 unsigned slot = (unsigned long)arg;
 s.caller_begin_ns[slot] = ktime_get_ns();
 if (slot) complete(&s.late_started);
 s.caller_rc[slot] = s.kind ? srcu_notifier_call_chain(&s.srcu, slot, NULL) :
  blocking_notifier_call_chain(&s.blocking, slot, NULL);
 s.caller_end_ns[slot] = ktime_get_ns();
 complete(&s.caller_done[slot]);
 return 0;
}
static int unregisterer(void *arg)
{
 s.unregister_begin_ns = ktime_get_ns();
 complete(&s.unregister_started);
 s.unregister_rc = s.kind ? srcu_notifier_chain_unregister(&s.srcu, &s.nb) :
  blocking_notifier_chain_unregister(&s.blocking, &s.nb);
 s.unregister_end_ns = ktime_get_ns();
 complete(&s.unregister_done);
 return 0;
}
static enum hrtimer_restart wake_callback(struct hrtimer *timer)
{
 s.wake_ns = ktime_get_ns();
 s.wake_value = atomic_read(&s.value);
 s.wake_active = atomic_read(&s.active);
 s.wake_unregistered = completion_done(&s.unregister_done);
 complete_all(&s.gate);
 return HRTIMER_NORESTART;
}
static struct task_struct *px1_start_kthread(int (*fn)(void *), void *arg, const char *name)
{
 struct task_struct *task = kthread_create(fn, arg, "%s", name);
 if (IS_ERR(task)) return task;
 get_task_struct(task);
 wake_up_process(task);
 return task;
}
static int run_case(unsigned index, unsigned kind, unsigned hold_ms, unsigned repeat)
{
 struct task_struct *first = NULL, *unregister = NULL, *late = NULL;
 u64 phase_begin_ns, phase_end_ns, observe_begin_ns, observe_end_ns, staged_ns, arm_ns, final_begin_ns, final_end_ns;
 unsigned phase_empty, writer_waiting, held_active, held_entries, held_value, held_unregistered;
 unsigned late_returned, observed_empty, observed_active, observed_value, observed_unregistered;
 unsigned final_entries, final_completed, final_active, final_value, final_empty, callback_stored;
 unsigned long deadline;
 int error = 0, final_rc = -1;
 bool registered = false;
 const char *stage = "register";
 memset(&s, 0, sizeof(s));
 s.kind = kind;
 BLOCKING_INIT_NOTIFIER_HEAD(&s.blocking);
 if (kind) srcu_init_notifier_head(&s.srcu);
 init_completion(&s.entered); init_completion(&s.gate);
 init_completion(&s.caller_done[0]); init_completion(&s.caller_done[1]);
 init_completion(&s.late_started); init_completion(&s.unregister_started); init_completion(&s.unregister_done);
 hrtimer_setup(&s.timer, wake_callback, CLOCK_MONOTONIC, HRTIMER_MODE_REL_HARD);
 s.nb.notifier_call = callback;
 error = kind ? srcu_notifier_chain_register(&s.srcu, &s.nb) :
  blocking_notifier_chain_register(&s.blocking, &s.nb);
 if (error) goto cleanup;
 registered = true;
 stage = "first-entry";
 first = px1_start_kthread(caller, NULL, "px1-notify-old");
 if (IS_ERR(first)) { error = PTR_ERR(first); first = NULL; goto cleanup; }
 if (!wait_for_completion_timeout(&s.entered, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 stage = "unregister-start";
 unregister = px1_start_kthread(unregisterer, NULL, "px1-notify-remove");
 if (IS_ERR(unregister)) { error = PTR_ERR(unregister); unregister = NULL; goto cleanup; }
 if (!wait_for_completion_timeout(&s.unregister_started, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 stage = "unlink-or-writer";
 phase_begin_ns = ktime_get_ns();
 deadline = jiffies + HZ;
 /* Observe actual unlink (SRCU) or the writer waiting behind the callback's
  * reader (blocking). A thread-start marker alone does not establish either. */
 while (!(kind ? empty() : rwsem_is_contended(&s.blocking.rwsem))) {
  if (time_after(jiffies, deadline)) { error = -ETIMEDOUT; goto cleanup; }
  usleep_range(50, 100);
 }
 phase_end_ns = ktime_get_ns();
 phase_empty = empty(); writer_waiting = rwsem_is_contended(&s.blocking.rwsem);
 held_active = atomic_read(&s.active); held_entries = atomic_read(&s.entries);
 held_value = atomic_read(&s.value); held_unregistered = completion_done(&s.unregister_done);
 stage = "late-start";
 late = px1_start_kthread(caller, (void *)1UL, "px1-notify-late");
 if (IS_ERR(late)) { error = PTR_ERR(late); late = NULL; goto cleanup; }
 if (!wait_for_completion_timeout(&s.late_started, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 stage = "late-return";
 observe_begin_ns = ktime_get_ns();
 late_returned = !!wait_for_completion_timeout(&s.caller_done[1], kind ? HZ : msecs_to_jiffies(5));
 observe_end_ns = ktime_get_ns();
 observed_empty = empty(); observed_active = atomic_read(&s.active);
 observed_value = atomic_read(&s.value); observed_unregistered = completion_done(&s.unregister_done);
 /* A stand-in for a caller's premature state change. The old callback still
  * has write authority until its native unregister join completes. */
 staged_ns = ktime_get_ns(); atomic_set(&s.value, 100);
 arm_ns = ktime_get_ns();
 hrtimer_start(&s.timer, ms_to_ktime(hold_ms), HRTIMER_MODE_REL_HARD);
 stage = "final-joins";
 if (!wait_for_completion_timeout(&s.unregister_done, 2*HZ) ||
     !wait_for_completion_timeout(&s.caller_done[0], HZ) ||
     (!late_returned && !wait_for_completion_timeout(&s.caller_done[1], HZ))) { error = -ETIMEDOUT; goto cleanup; }
 registered = false;
 final_begin_ns = ktime_get_ns();
 final_rc = kind ? srcu_notifier_call_chain(&s.srcu, 2, NULL) :
  blocking_notifier_call_chain(&s.blocking, 2, NULL);
 final_end_ns = ktime_get_ns();
cleanup:
 if (error) pr_info("PX1_DIAGNOSTIC index=%u kind=%u stage=%s error=%d entries=%d active=%d completed=%d empty=%u unregister_done=%u first_done=%u late_done=%u head_offset=%zu head_size=%zu\n", index, kind, stage, error, atomic_read(&s.entries), atomic_read(&s.active), atomic_read(&s.completed), empty(), completion_done(&s.unregister_done), completion_done(&s.caller_done[0]), completion_done(&s.caller_done[1]), offsetof(struct srcu_notifier_head, head), sizeof(struct srcu_notifier_head));
 complete_all(&s.gate);
 if (first) kthread_stop_put(first);
 if (unregister) { kthread_stop_put(unregister); registered = false; }
 if (late) kthread_stop_put(late);
 hrtimer_cancel(&s.timer);
 if (registered) {
  if (kind) srcu_notifier_chain_unregister(&s.srcu, &s.nb);
  else blocking_notifier_chain_unregister(&s.blocking, &s.nb);
 }
 final_entries = atomic_read(&s.entries); final_completed = atomic_read(&s.completed);
 final_active = atomic_read(&s.active); final_value = atomic_read(&s.value);
 final_empty = empty(); callback_stored = s.nb.notifier_call == callback;
 if (kind) srcu_cleanup_notifier_head(&s.srcu);
 if (error) return error;
 if (phase_empty != kind || writer_waiting != !kind || held_active != 1 || held_entries != 1 ||
     held_value != 1 || held_unregistered || late_returned != kind || observed_empty != kind ||
     observed_active != 1 || observed_value != 1 || observed_unregistered ||
     s.wake_value != 100 || s.wake_active != 1 || s.wake_unregistered || s.before_value != 1 ||
     s.after_value != 101 || s.unregister_rc || s.caller_rc[0] != NOTIFY_OK ||
     s.caller_rc[1] != NOTIFY_DONE || final_rc != NOTIFY_DONE || final_entries != 1 ||
     final_completed != 1 || final_active || final_value != 101 || !final_empty ||
     !callback_stored || atomic_read(&s.errors)) return -EINVAL;
 pr_info("PX1_ROW index=%u kind=%u hold_ms=%u repeat=%u phase_empty=%u writer_waiting=%u held_active=%u held_entries=%u held_value=%u held_unregistered=%u late_returned=%u observed_empty=%u observed_active=%u observed_value=%u observed_unregistered=%u before_value=%u after_value=%u wake_value=%u wake_active=%u wake_unregistered=%u unregister_rc=%d first_rc=%d late_rc=%d final_rc=%d final_entries=%u final_completed=%u final_active=%u final_value=%u final_empty=%u callback_stored=%u errors=%d entry_ns=%llu body_end_ns=%llu first_begin_ns=%llu first_end_ns=%llu late_begin_ns=%llu late_end_ns=%llu unregister_begin_ns=%llu unregister_end_ns=%llu phase_begin_ns=%llu phase_end_ns=%llu observe_begin_ns=%llu observe_end_ns=%llu staged_ns=%llu arm_ns=%llu wake_ns=%llu final_begin_ns=%llu final_end_ns=%llu\n",
  index, kind, hold_ms, repeat, phase_empty, writer_waiting, held_active, held_entries,
  held_value, held_unregistered, late_returned, observed_empty, observed_active,
  observed_value, observed_unregistered, s.before_value, s.after_value, s.wake_value,
  s.wake_active, s.wake_unregistered, s.unregister_rc, s.caller_rc[0], s.caller_rc[1],
  final_rc, final_entries, final_completed, final_active, final_value, final_empty,
  callback_stored, atomic_read(&s.errors), s.entry_ns, s.body_end_ns, s.caller_begin_ns[0],
  s.caller_end_ns[0], s.caller_begin_ns[1], s.caller_end_ns[1], s.unregister_begin_ns,
  s.unregister_end_ns, phase_begin_ns, phase_end_ns, observe_begin_ns, observe_end_ns,
  staged_ns, arm_ns, s.wake_ns, final_begin_ns, final_end_ns);
 return 0;
}
static int __init probe_init(void)
{
 unsigned kind, delay, repeat, index = 0;
 int error;
 for (kind = 0; kind < 2; kind++) for (delay = 0; delay < 2; delay++)
  for (repeat = 0; repeat < 8; repeat++, index++) {
   error = run_case(index, kind, delay ? 20 : 3, repeat);
   if (error) { pr_err("PX1_FAIL index=%u kind=%u error=%d\n", index, kind, error); return error; }
  }
 pr_info("PX1_RESULT cases=%u entries=%u completed=%u state_increments=%u late_callbacks=0 final_callbacks=0 status=pass\n", index, index, index, 2*index);
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Sleeping notifier callback survives unlink until unregister joins it");
