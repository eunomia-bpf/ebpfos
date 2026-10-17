// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: pending-work cancellation does not describe pipe history. */
#include <linux/module.h>
#include <linux/workqueue.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/completion.h>
#include <linux/ktime.h>
#include <linux/delay.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/limits.h>

#define RUN 0x792
/* Same all-signed-64-bit diagnostic ABI in client.cpp. */
struct record {
 s64 index, phase, policy, bytes, byte, hold_ms, repeat, fd;
 s64 cancel_return, retried, entered_snapshot, wrote_snapshot, status_snapshot;
 s64 result_snapshot, finished_snapshot, cancel_done_snapshot, cancel_state, cancel_on_cpu;
 s64 entered_final, wrote_final, finished_final, producer_write, retry_write;
 s64 final_status, final_result, work_pending_final, work_busy_final, errors;
 s64 cancel_begin_ns, cancel_end_ns, cancel_ns, snapshot_ns, release_ns;
 s64 write_begin_ns, write_end_ns, write_ns, retry_begin_ns, retry_end_ns, retry_ns;
};
struct sample {
 struct record r;
 struct file *pipe;
 struct workqueue_struct *wq;
 struct work_struct target, blocker;
 struct completion checkpoint, body_gate, blocker_ready, blocker_gate, cancel_done;
 struct task_struct *canceller;
 atomic_t entered, wrote, finished;
 int status;
 ssize_t result;
};
static struct sample s;
static DEFINE_MUTEX(control_lock);
static unsigned cases;

static ssize_t write_payload(void)
{
 char data[7];
 memset(data, s.r.byte, sizeof(data));
 return kernel_write(s.pipe, data, s.r.bytes, NULL);
}
static void block_queue(struct work_struct *work)
{
 complete(&s.blocker_ready);
 wait_for_completion(&s.blocker_gate);
}
static void produce(struct work_struct *work)
{
 atomic_inc(&s.entered);
 if (s.r.phase == 1) {
  complete(&s.checkpoint);
  wait_for_completion(&s.body_gate);
 }
 s.r.write_begin_ns = ktime_get_ns();
 s.r.producer_write = write_payload();
 s.r.write_end_ns = ktime_get_ns();
 atomic_inc(&s.wrote);
 if (s.r.phase == 2) {
  complete(&s.checkpoint);
  wait_for_completion(&s.body_gate);
 }
 WRITE_ONCE(s.result, s.r.producer_write);
 WRITE_ONCE(s.status, s.r.producer_write == s.r.bytes ? 0 : -EIO);
 atomic_inc(&s.finished);
}
static int cancel_target(void *arg)
{
 s.r.cancel_begin_ns = ktime_get_ns();
 s.r.cancel_return = cancel_work_sync(&s.target);
 s.r.cancel_end_ns = ktime_get_ns();
 complete(&s.cancel_done);
 return 0;
}
static int run_case(struct record *input)
{
 u64 deadline;
 int error = 0;
 unsigned stage = 1;
 bool pending_phase = input->phase == 0 || input->phase == 3;
 memset(&s, 0, sizeof(s)); s.r = *input;
 s.result = -1; s.status = -EINPROGRESS;
 s.pipe = fget(s.r.fd);
 if (!s.pipe) return -EBADF;
 s.wq = alloc_ordered_workqueue("px1-cancel-history", 0);
 if (!s.wq) { error = -ENOMEM; goto put_file; }
 INIT_WORK(&s.target, produce); INIT_WORK(&s.blocker, block_queue);
 init_completion(&s.checkpoint); init_completion(&s.body_gate);
 init_completion(&s.blocker_ready); init_completion(&s.blocker_gate);
 init_completion(&s.cancel_done);
 atomic_set(&s.entered, 0); atomic_set(&s.wrote, 0); atomic_set(&s.finished, 0);
 if (s.r.phase == 3) {
  /* This first invocation has already fulfilled the logical request. */
  if (!queue_work(s.wq, &s.target)) { error = -EINVAL; goto cleanup; }
  flush_work(&s.target);
 }
 stage = 2;
 if (pending_phase) {
  if (!queue_work(s.wq, &s.blocker)) { error = -EINVAL; goto cleanup; }
  if (!wait_for_completion_timeout(&s.blocker_ready, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 }
 /* Phase 3 queues a retry of the same logical request, not a new request. */
 if (!queue_work(s.wq, &s.target)) { error = -EINVAL; goto cleanup; }
 stage = 3;
 if (!pending_phase && !wait_for_completion_timeout(&s.checkpoint, HZ)) {
  error = -ETIMEDOUT; goto cleanup;
 }
 s.canceller = kthread_create(cancel_target, NULL, "px1-cancel-target");
 if (IS_ERR(s.canceller)) { error = PTR_ERR(s.canceller); s.canceller = NULL; goto cleanup; }
 get_task_struct(s.canceller); wake_up_process(s.canceller);
 stage = 4;
 if (pending_phase) {
  if (!wait_for_completion_timeout(&s.cancel_done, HZ)) { error = -ETIMEDOUT; goto cleanup; }
  s.r.cancel_done_snapshot = 1;
 } else {
  deadline = ktime_get_ns()+1000000000ULL;
  for (;;) {
   s.r.cancel_state = READ_ONCE(s.canceller->__state);
   s.r.cancel_on_cpu = READ_ONCE(s.canceller->on_cpu);
   if (s.r.cancel_state == TASK_UNINTERRUPTIBLE && !s.r.cancel_on_cpu) break;
   if (ktime_get_ns() >= deadline || completion_done(&s.cancel_done)) {
    error = -ETIMEDOUT; goto cleanup;
   }
   usleep_range(50, 100);
  }
 }
 /* Keep either the queue blocker or the running body held for this interval. */
 usleep_range(s.r.hold_ms*1000, s.r.hold_ms*1000+100);
 s.r.snapshot_ns = ktime_get_ns();
 s.r.entered_snapshot = atomic_read(&s.entered); s.r.wrote_snapshot = atomic_read(&s.wrote);
 s.r.finished_snapshot = atomic_read(&s.finished);
 s.r.status_snapshot = READ_ONCE(s.status); s.r.result_snapshot = READ_ONCE(s.result);
 if (!pending_phase) s.r.cancel_done_snapshot = completion_done(&s.cancel_done);
 s.r.release_ns = ktime_get_ns();
 complete_all(&s.body_gate); complete_all(&s.blocker_gate);
 stage = 5;
 if (!pending_phase && !wait_for_completion_timeout(&s.cancel_done, HZ)) {
  error = -ETIMEDOUT; goto cleanup;
 }
 kthread_stop_put(s.canceller); s.canceller = NULL;
 s.r.entered_final = atomic_read(&s.entered); s.r.wrote_final = atomic_read(&s.wrote);
 s.r.finished_final = atomic_read(&s.finished);
 s.r.work_pending_final = work_pending(&s.target); s.r.work_busy_final = work_busy(&s.target);
 /* Two intentionally different retry rules, both after the actual join. */
 s.r.retried = s.r.policy == 0 ? s.r.cancel_return : READ_ONCE(s.result) == -1;
 if (s.r.retried) {
  s.r.retry_begin_ns = ktime_get_ns(); s.r.retry_write = write_payload();
  s.r.retry_end_ns = ktime_get_ns();
  WRITE_ONCE(s.result, s.r.retry_write);
  WRITE_ONCE(s.status, s.r.retry_write == s.r.bytes ? 0 : -EIO);
 }
 s.r.final_status = READ_ONCE(s.status); s.r.final_result = READ_ONCE(s.result);
 s.r.cancel_ns = s.r.cancel_end_ns-s.r.cancel_begin_ns;
 s.r.write_ns = s.r.write_end_ns-s.r.write_begin_ns;
 s.r.retry_ns = s.r.retry_end_ns-s.r.retry_begin_ns;
 s.r.errors += s.r.cancel_return != pending_phase;
 s.r.errors += s.r.cancel_done_snapshot != pending_phase;
 s.r.errors += s.r.entered_snapshot != (s.r.phase != 0);
 s.r.errors += s.r.wrote_snapshot != (s.r.phase >= 2);
 s.r.errors += s.r.finished_snapshot != (s.r.phase == 3);
 s.r.errors += s.r.status_snapshot != (s.r.phase == 3 ? 0 : -EINPROGRESS);
 s.r.errors += s.r.result_snapshot != (s.r.phase == 3 ? s.r.bytes : -1);
 s.r.errors += s.r.entered_final != (s.r.phase != 0) || s.r.wrote_final != (s.r.phase != 0);
 s.r.errors += s.r.finished_final != (s.r.phase != 0);
 s.r.errors += s.r.producer_write != (s.r.phase == 0 ? 0 : s.r.bytes);
 s.r.errors += s.r.retried != (s.r.phase == 0 || (s.r.phase == 3 && s.r.policy == 0));
 s.r.errors += s.r.retry_write != s.r.retried*s.r.bytes;
 s.r.errors += s.r.final_status != 0 || s.r.final_result != s.r.bytes;
 s.r.errors += s.r.work_pending_final || s.r.work_busy_final;
 *input = s.r;
 if (s.r.errors) error = -EINVAL;
 else cases++;
cleanup:
 complete_all(&s.body_gate); complete_all(&s.blocker_gate);
 if (s.canceller) kthread_stop_put(s.canceller);
 cancel_work_sync(&s.target);
 destroy_workqueue(s.wq);
 if (error) pr_err("PX1_SETUP_FAIL index=%lld stage=%u error=%d\n", s.r.index, stage, error);
put_file:
 fput(s.pipe);
 return error;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct record r;
 int error;
 if (cmd != RUN) return -ENOTTY;
 if (copy_from_user(&r, (void __user *)arg, sizeof(r))) return -EFAULT;
 if (r.phase < 0 || r.phase > 3 || r.policy < 0 || r.policy > 1 ||
     (r.bytes != 1 && r.bytes != 7) || (r.byte != 65 && r.byte != 90) ||
     (r.hold_ms != 3 && r.hold_ms != 20) || r.repeat < 0 || r.repeat > 1 ||
     r.fd < 0 || r.fd > INT_MAX) return -EINVAL;
 mutex_lock(&control_lock); error = run_case(&r); mutex_unlock(&control_lock);
 if (copy_to_user((void __user *)arg, &r, sizeof(r))) return -EFAULT;
 return error;
}
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1cancelpipe", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 128 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Cancel return versus completed native pipe output and retry");
