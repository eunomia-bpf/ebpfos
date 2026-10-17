// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: retry after completion-only redirect repeats pipe output. */
#include <linux/module.h>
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

#define RUN 0x791
/* All fields are signed 64-bit words; client.cpp uses the same diagnostic ABI. */
struct record {
 s64 index, method, bytes, byte, all, repeat, fd;
 s64 captured_old, write_old, signal_old, same_owner, target_waiters, queued;
 s64 parked_state, parked_on_cpu, remaining, first_status, first_result, old_status;
 s64 retried, producer_write, retry_write, final_status, final_result;
 s64 old_final_status, old_final_result, old_done, new_done, empty_old, empty_new, errors;
 s64 transfer_begin_ns, transfer_end_ns, transfer_ns, release_ns;
 s64 effect_begin_ns, effect_end_ns, effect_ns, signal_begin_ns, signal_end_ns;
 s64 wait_begin_ns, wait_end_ns, wait_ns, retry_begin_ns, retry_end_ns, retry_ns;
};
struct request { struct completion done; int status; ssize_t result; };
struct sample {
 struct request old, replacement, *active;
 struct completion ready, go, producer_done, enrolled, consumer_done;
 struct task_struct *producer, *consumer;
 struct file *pipe;
 struct record r;
 unsigned abort;
};
static struct sample s;
static DEFINE_MUTEX(control_lock);
static unsigned cases;
static unsigned waiters(struct completion *c)
{
 unsigned count = 0;
 unsigned long flags;
 struct list_head *node;
 raw_spin_lock_irqsave(&c->wait.lock, flags);
 list_for_each(node, &c->wait.task_list) count++;
 raw_spin_unlock_irqrestore(&c->wait.lock, flags);
 return count;
}
static ssize_t execute_request(struct request *r)
{
 char data[7];
 ssize_t written;
 memset(data, s.r.byte, sizeof(data));
 written = kernel_write(s.pipe, data, s.r.bytes, NULL);
 WRITE_ONCE(r->result, written);
 WRITE_ONCE(r->status, written == s.r.bytes ? 0 : -EIO);
 return written;
}
static int producer(void *arg)
{
 struct request *saved = smp_load_acquire(&s.active), *writer, *signaled;
 s.r.captured_old = saved == &s.old;
 complete(&s.ready);
 wait_for_completion(&s.go);
 if (!READ_ONCE(s.abort)) {
  writer = s.r.method == 2 ? smp_load_acquire(&s.active) : saved;
  signaled = s.r.method == 1 ? smp_load_acquire(&s.active) : writer;
  s.r.write_old = writer == &s.old; s.r.signal_old = signaled == &s.old;
  s.r.same_owner = writer == signaled; s.r.target_waiters = waiters(&signaled->done);
  s.r.effect_begin_ns = ktime_get_ns();
  s.r.producer_write = execute_request(writer);
  s.r.effect_end_ns = ktime_get_ns();
  s.r.signal_begin_ns = ktime_get_ns();
  if (s.r.all) complete_all(&signaled->done); else complete(&signaled->done);
  s.r.signal_end_ns = ktime_get_ns();
 }
 complete(&s.producer_done);
 return 0;
}
static int consumer(void *arg)
{
 struct request *active = smp_load_acquire(&s.active);
 complete(&s.enrolled);
 s.r.wait_begin_ns = ktime_get_ns();
 s.r.remaining = wait_for_completion_timeout(&active->done, msecs_to_jiffies(100));
 s.r.wait_end_ns = ktime_get_ns();
 s.r.first_status = READ_ONCE(active->status); s.r.first_result = READ_ONCE(active->result);
 s.r.old_status = READ_ONCE(s.old.status);
 if (s.r.remaining && s.r.first_status == -EINPROGRESS) {
  s.r.retried = 1;
  s.r.retry_begin_ns = ktime_get_ns();
  s.r.retry_write = execute_request(active);
  s.r.retry_end_ns = ktime_get_ns();
 }
 s.r.final_status = READ_ONCE(active->status); s.r.final_result = READ_ONCE(active->result);
 complete(&s.consumer_done);
 return 0;
}
static int run_case(struct record *input)
{
 unsigned long flags, flags2;
 u64 deadline;
 unsigned stage = 1;
 int error = 0;
 memset(&s, 0, sizeof(s)); s.r = *input;
 s.pipe = fget(s.r.fd);
 if (!s.pipe) return -EBADF;
 init_completion(&s.old.done); init_completion(&s.replacement.done);
 s.old.status = -EINPROGRESS; s.old.result = -1;
 init_completion(&s.ready); init_completion(&s.go); init_completion(&s.producer_done);
 init_completion(&s.enrolled); init_completion(&s.consumer_done);
 smp_store_release(&s.active, &s.old);
 s.producer = kthread_create(producer, NULL, "px1-retry-producer");
 if (IS_ERR(s.producer)) { error = PTR_ERR(s.producer); goto put_file; }
 get_task_struct(s.producer); wake_up_process(s.producer);
 stage = 2;
 if (!wait_for_completion_timeout(&s.ready, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 s.r.transfer_begin_ns = ktime_get_ns();
 if (s.r.method) {
  raw_spin_lock_irqsave(&s.old.done.wait.lock, flags);
  raw_spin_lock_irqsave(&s.replacement.done.wait.lock, flags2);
  s.replacement.done.done = s.old.done.done;
  s.replacement.status = s.old.status; s.replacement.result = s.old.result;
  smp_store_release(&s.active, &s.replacement);
  raw_spin_unlock_irqrestore(&s.replacement.done.wait.lock, flags2);
  raw_spin_unlock_irqrestore(&s.old.done.wait.lock, flags);
 }
 s.r.transfer_end_ns = ktime_get_ns();
 stage = 3;
 s.consumer = kthread_create(consumer, NULL, "px1-retry-consumer");
 if (IS_ERR(s.consumer)) { error = PTR_ERR(s.consumer); s.consumer = NULL; goto cleanup; }
 get_task_struct(s.consumer); wake_up_process(s.consumer);
 stage = 4;
 if (!wait_for_completion_timeout(&s.enrolled, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 stage = 5; deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  s.r.queued = waiters(&s.active->done);
  s.r.parked_state = READ_ONCE(s.consumer->__state); s.r.parked_on_cpu = READ_ONCE(s.consumer->on_cpu);
  if (s.r.queued == 1 && s.r.parked_state == TASK_UNINTERRUPTIBLE && !s.r.parked_on_cpu) break;
  if (ktime_get_ns() >= deadline || completion_done(&s.consumer_done)) { error = -ETIMEDOUT; goto cleanup; }
  usleep_range(50,100);
 }
 s.r.release_ns = ktime_get_ns(); complete(&s.go);
 stage = 6;
 if (!wait_for_completion_timeout(&s.producer_done, HZ)) { error = -ETIMEDOUT; goto cleanup; }
 stage = 7;
 if (!wait_for_completion_timeout(&s.consumer_done, HZ)) { error = -ETIMEDOUT; goto cleanup; }
cleanup:
 WRITE_ONCE(s.abort, 1); complete_all(&s.go);
 kthread_stop_put(s.producer);
 if (s.consumer) kthread_stop_put(s.consumer);
 if (error) { pr_err("PX1_SETUP_FAIL index=%lld stage=%u error=%d\n", s.r.index, stage, error); goto put_file; }
 s.r.old_final_status = READ_ONCE(s.old.status); s.r.old_final_result = READ_ONCE(s.old.result);
 s.r.old_done = READ_ONCE(s.old.done.done); s.r.new_done = READ_ONCE(s.replacement.done.done);
 s.r.empty_old = !waiters(&s.old.done); s.r.empty_new = !waiters(&s.replacement.done);
 s.r.transfer_ns = s.r.transfer_end_ns-s.r.transfer_begin_ns;
 s.r.effect_ns = s.r.effect_end_ns-s.r.effect_begin_ns;
 s.r.wait_ns = s.r.wait_end_ns-s.r.wait_begin_ns;
 s.r.retry_ns = s.r.retry_end_ns-s.r.retry_begin_ns;
 s.r.errors += !s.r.captured_old || s.r.write_old != (s.r.method != 2) || s.r.signal_old != (s.r.method == 0);
 s.r.errors += s.r.same_owner != (s.r.method != 1) || s.r.target_waiters != 1 || !s.r.remaining;
 s.r.errors += s.r.first_status != (s.r.method == 1 ? -EINPROGRESS : 0) || s.r.first_result != (s.r.method == 1 ? -1 : s.r.bytes);
 s.r.errors += s.r.old_status != (s.r.method == 2 ? -EINPROGRESS : 0) || s.r.retried != (s.r.method == 1);
 s.r.errors += s.r.producer_write != s.r.bytes || s.r.retry_write != (s.r.method == 1 ? s.r.bytes : 0);
 s.r.errors += s.r.final_status != 0 || s.r.final_result != s.r.bytes;
 s.r.errors += s.r.old_final_status != (s.r.method == 2 ? -EINPROGRESS : 0) || s.r.old_final_result != (s.r.method == 2 ? -1 : s.r.bytes);
 s.r.errors += s.r.old_done != (s.r.method == 0 && s.r.all ? UINT_MAX : 0) || s.r.new_done != (s.r.method && s.r.all ? UINT_MAX : 0);
 s.r.errors += !s.r.empty_old || !s.r.empty_new;
 *input = s.r;
 if (s.r.errors) error = -EINVAL;
 else cases++;
put_file:
 fput(s.pipe); s.pipe = NULL;
 return error;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct record r;
 int error;
 if (cmd != RUN) return -ENOTTY;
 if (copy_from_user(&r, (void __user *)arg, sizeof(r))) return -EFAULT;
 if (r.method < 0 || r.method > 2 || (r.bytes != 1 && r.bytes != 7) || (r.byte != 65 && r.byte != 90) ||
     r.all < 0 || r.all > 1 || r.repeat < 0 || r.repeat > 1 || r.fd < 0 || r.fd > INT_MAX) return -EINVAL;
 mutex_lock(&control_lock);
 error = run_case(&r);
 mutex_unlock(&control_lock);
 if (copy_to_user((void __user *)arg, &r, sizeof(r))) return -EFAULT;
 return error;
}
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1retryeffect", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 48 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("A stale completion result causes retry of a completed native pipe effect");
