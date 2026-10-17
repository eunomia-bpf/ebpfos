// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: live file flags across one sleeping Linux pipe write. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/uaccess.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/sched/signal.h>
#include <linux/completion.h>
#include <linux/delay.h>
#include <linux/slab.h>
#include <linux/ktime.h>
#include <linux/limits.h>
#define BEGIN 0x7a1
#define PARK 0x7a2
#define CHANGED 0x7a3
#define JOIN 0x7a4
#define FINISH 0x7a5
/* Same all-signed-64-bit diagnostic ABI in client.cpp. */
struct record {
 s64 index, initial, final, progress, tail_bytes, hold_ms, repeat, wfd, rfd;
 s64 total_write, write_result, initial_mode, changed_mode, parked_state, parked_on_cpu, parked_waiters;
 s64 before_slots, before_bytes, before_flags, changed_slots, changed_bytes, changed_flags;
 s64 after_slots, after_bytes, after_flags, empty_waiters, errors;
 s64 write_begin_ns, parked_ns, changed_ns, write_end_ns, write_ns;
};
static struct record r;
static struct file *writer, *reader;
static struct task_struct *worker;
static struct completion done;
static DEFINE_MUTEX(control_lock);
static unsigned stage, cases;
static unsigned waiters(void)
{
 struct pipe_inode_info *pipe = reader->private_data;
 unsigned count = 0;
 unsigned long flags;
 struct list_head *node;
 spin_lock_irqsave(&pipe->wr_wait.lock, flags);
 list_for_each(node, &pipe->wr_wait.head) count++;
 spin_unlock_irqrestore(&pipe->wr_wait.lock, flags);
 return count;
}
static void inspect(s64 *slots, s64 *bytes, s64 *flags)
{
 struct pipe_inode_info *pipe = reader->private_data;
 unsigned i;
 mutex_lock(&pipe->mutex);
 *slots = pipe_buf_usage(pipe); *bytes = 0; *flags = 0;
 for (i = 0; i < *slots; i++) *bytes += pipe_buf(pipe, pipe->tail+i)->len;
 if (*slots) *flags = pipe_buf(pipe, pipe->tail)->flags;
 mutex_unlock(&pipe->mutex);
}
static int write_body(void *arg)
{
 struct file *saved = writer;
 char *data;
 unsigned i, prefix = r.progress ? PAGE_SIZE : 0;
 allow_signal(SIGUSR1);
 data = kmalloc(r.total_write, GFP_KERNEL);
 if (!data) { r.write_result = -ENOMEM; complete(&done); return 0; }
 memset(data, 'Q', prefix);
 for (i = 0; i < r.tail_bytes; i++) data[prefix+i] = 'A'+i;
 r.write_begin_ns = ktime_get_ns();
 r.write_result = kernel_write(saved, data, r.total_write, NULL);
 r.write_end_ns = ktime_get_ns(); r.write_ns = r.write_end_ns-r.write_begin_ns;
 kfree(data); complete(&done);
 return 0;
}
static void cleanup(void)
{
 if (worker) {
  /* Only a failed client needs this interruption; successful cases never restart. */
  if (!completion_done(&done)) send_sig(SIGUSR1, worker, 1);
  kthread_stop_put(worker); worker = NULL;
 }
 if (writer) fput(writer);
 if (reader) fput(reader);
 writer = reader = NULL; stage = 0;
}
static int begin(struct record *input)
{
 if (stage) return -EBUSY;
 r = *input;
 writer = fget(r.wfd); reader = fget(r.rfd);
 if (!writer || !reader) { cleanup(); return -EBADF; }
 r.initial_mode = !!(READ_ONCE(writer->f_flags)&O_DIRECT);
 r.total_write = (r.progress ? PAGE_SIZE : 0)+r.tail_bytes;
 init_completion(&done);
 worker = kthread_create(write_body, NULL, "px1-mode-write");
 if (IS_ERR(worker)) { int error = PTR_ERR(worker); worker = NULL; cleanup(); return error; }
 get_task_struct(worker); stage = 1; wake_up_process(worker);
 return 0;
}
static int parked(void)
{
 u64 deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  r.parked_waiters = waiters(); r.parked_state = READ_ONCE(worker->__state);
  r.parked_on_cpu = READ_ONCE(worker->on_cpu);
  if (r.parked_waiters == 1 && r.parked_state == TASK_INTERRUPTIBLE && !r.parked_on_cpu) break;
  if (completion_done(&done) || ktime_get_ns() >= deadline) return -ETIMEDOUT;
  usleep_range(50,100);
 }
 inspect(&r.before_slots, &r.before_bytes, &r.before_flags);
 r.parked_ns = ktime_get_ns(); stage = 2;
 return 0;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct record input;
 int error = 0;
 if (cmd < BEGIN || cmd > FINISH) return -ENOTTY;
 mutex_lock(&control_lock);
 if (cmd == BEGIN) {
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto unlock; }
  if (input.initial < 0 || input.initial > 1 || input.final < 0 || input.final > 1 ||
      input.progress < 0 || input.progress > 1 || (input.tail_bytes != 1 && input.tail_bytes != 7) ||
      (input.hold_ms != 3 && input.hold_ms != 20) || input.repeat < 0 || input.repeat > 1 ||
      input.wfd < 0 || input.wfd > INT_MAX || input.rfd < 0 || input.rfd > INT_MAX) { error = -EINVAL; goto unlock; }
  error = begin(&input);
 } else if (cmd == PARK && stage == 1) error = parked();
 else if (cmd == CHANGED && stage == 2) {
  r.changed_ns = ktime_get_ns(); r.changed_mode = !!(READ_ONCE(writer->f_flags)&O_DIRECT);
  inspect(&r.changed_slots, &r.changed_bytes, &r.changed_flags);
  r.errors += waiters() != 1 || READ_ONCE(worker->__state) != TASK_INTERRUPTIBLE || READ_ONCE(worker->on_cpu);
  stage = 3;
 } else if (cmd == JOIN && stage == 3) {
  if (!wait_for_completion_timeout(&done, HZ)) { error = -ETIMEDOUT; goto unlock; }
  kthread_stop_put(worker); worker = NULL;
  inspect(&r.after_slots, &r.after_bytes, &r.after_flags);
  r.empty_waiters = !waiters();
  r.errors += r.initial_mode != r.initial || r.changed_mode != r.final || r.write_result != r.total_write;
  r.errors += r.before_slots != 1 || r.before_bytes != PAGE_SIZE || r.before_flags != (r.initial ? 8 : 16);
  r.errors += r.changed_slots != r.before_slots || r.changed_bytes != r.before_bytes || r.changed_flags != r.before_flags;
  r.errors += r.after_slots != 1 || r.after_bytes != r.tail_bytes || r.after_flags != (r.final ? 8 : 16) || !r.empty_waiters;
  stage = 4;
 } else if (cmd == FINISH && stage == 4) {
  if (r.errors) error = -EINVAL; else cases++;
  cleanup();
 } else { error = -EINVAL; goto unlock; }
 if (copy_to_user((void __user *)arg, &r, sizeof(r))) error = -EFAULT;
unlock:
 mutex_unlock(&control_lock); return error;
}
static int control_release(struct inode *inode, struct file *file)
{
 mutex_lock(&control_lock); cleanup(); mutex_unlock(&control_lock); return 0;
}
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl, .release = control_release };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1pipemode", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device); pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 64 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Live packet mode across a sleeping native pipe write");
