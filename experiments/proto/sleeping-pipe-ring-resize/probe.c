// SPDX-License-Identifier: GPL-2.0
/* Observe a real sleeping native write while its pipe ring changes. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/page_ref.h>
#include <linux/sched/user.h>
#include <linux/uaccess.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/sched/signal.h>
#include <linux/completion.h>
#include <linux/delay.h>
#include <linux/slab.h>
#include <linux/ktime.h>
#include <linux/limits.h>
#define BEGIN 0x861
#define PARK 0x862
#define RESIZED 0x863
#define HELD 0x864
#define JOIN 0x865
#define FINISH 0x866
struct snapshot {
 s64 ring_size, max_usage, nr_accounted, user_accounted, head, tail, slots, bytes, ring_changed;
 s64 waiters, worker_waiters, entry_retained, function_retained, task_state, on_cpu, completed, nvcsw;
 s64 offset0, len0, flags0, refs0, id0, ops0_retained;
 s64 offset1, len1, flags1, refs1, id1, ops1_retained;
 s64 offset2, len2, flags2, refs2, id2, ops2_retained;
 s64 observed_ns;
};
struct record {
 s64 index, progress, path, tail_bytes, hold_ms, repeat, wfd, rfd;
 s64 total_write, write_result, write_calls, write_returns, worker_pid, errors;
 s64 write_begin_ns, write_end_ns, write_ns;
 struct snapshot parked, resized, held, joined;
};
static struct record r;
static struct file *writer, *reader;
static struct task_struct *worker;
static struct completion done;
static DEFINE_MUTEX(control_lock);
static unsigned stage, cases;
static unsigned long original_pages[2], original_ops, previous_ring, original_entry, original_function;
static int write_body(void *arg)
{
 char *data;
 unsigned i, prefix = r.progress ? 2*PAGE_SIZE : 0;
 allow_signal(SIGUSR1);
 data = kmalloc(r.total_write, GFP_KERNEL);
 if (!data) { r.write_result = -ENOMEM; complete_all(&done); return 0; }
 memset(data, 'Q', prefix);
 for (i = 0; i < r.tail_bytes; i++) data[prefix+i] = 'A'+i;
 r.write_begin_ns = ktime_get_ns(); r.write_calls++;
 r.write_result = kernel_write(writer, data, r.total_write, NULL);
 r.write_returns++; r.write_end_ns = ktime_get_ns(); r.write_ns = r.write_end_ns-r.write_begin_ns;
 kfree(data); complete_all(&done);
 return 0;
}
static void wait_snapshot(struct snapshot *s, bool capture)
{
 struct pipe_inode_info *pipe = reader->private_data;
 wait_queue_entry_t *entry;
 unsigned long flags;
 s->waiters = s->worker_waiters = s->entry_retained = s->function_retained = 0;
 s->task_state = s->on_cpu = -1;
 spin_lock_irqsave(&pipe->wr_wait.lock, flags);
 list_for_each_entry(entry, &pipe->wr_wait.head, entry) {
  s->waiters++;
  if (entry->private != worker) continue;
  s->worker_waiters++;
  if (capture) {
   original_entry = (unsigned long)entry;
   original_function = (unsigned long)entry->func;
  }
  s->entry_retained = (unsigned long)entry == original_entry;
  s->function_retained = (unsigned long)entry->func == original_function;
  s->task_state = READ_ONCE(worker->__state); s->on_cpu = READ_ONCE(worker->on_cpu);
 }
 spin_unlock_irqrestore(&pipe->wr_wait.lock, flags);
 s->completed = completion_done(&done); s->nvcsw = READ_ONCE(worker->nvcsw);
}
static int parked_wait(struct snapshot *s, bool capture)
{
 u64 deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  wait_snapshot(s, capture);
  if (s->waiters == 1 && s->worker_waiters == 1 && s->task_state == TASK_INTERRUPTIBLE && !s->on_cpu && !s->completed) return 0;
  if (s->completed || ktime_get_ns() >= deadline) return -ETIMEDOUT;
  usleep_range(50,100);
 }
}
static void pipe_snapshot(struct snapshot *s, bool capture)
{
 struct pipe_inode_info *pipe = reader->private_data;
 struct pipe_buffer *b;
 s64 *fields;
 unsigned i;
 mutex_lock(&pipe->mutex);
 if (capture) {
  original_pages[0] = (unsigned long)pipe_buf(pipe, pipe->tail)->page;
  original_pages[1] = (unsigned long)pipe_buf(pipe, pipe->tail+1)->page;
  original_ops = (unsigned long)pipe_buf(pipe, pipe->tail)->ops;
  previous_ring = (unsigned long)pipe->bufs;
 }
 s->ring_size = pipe->ring_size; s->max_usage = pipe->max_usage; s->nr_accounted = pipe->nr_accounted;
 s->user_accounted = atomic_long_read(&pipe->user->pipe_bufs);
 s->head = pipe->head; s->tail = pipe->tail; s->slots = pipe_buf_usage(pipe); s->bytes = 0;
 s->ring_changed = (unsigned long)pipe->bufs != previous_ring; previous_ring = (unsigned long)pipe->bufs;
 for (i = 0; i < s->slots; i++) s->bytes += pipe_buf(pipe, pipe->tail+i)->len;
 for (i = 0; i < 3; i++) {
  fields = i == 0 ? &s->offset0 : i == 1 ? &s->offset1 : &s->offset2;
  memset(fields, 0, 6*sizeof(*fields));
  if (i >= s->slots) continue;
  b = pipe_buf(pipe, pipe->tail+i);
  fields[0] = b->offset; fields[1] = b->len; fields[2] = b->flags; fields[3] = page_ref_count(b->page);
  fields[4] = (unsigned long)b->page == original_pages[0] ? 1 : (unsigned long)b->page == original_pages[1] ? 2 : 0;
  fields[5] = (unsigned long)b->ops == original_ops;
 }
 mutex_unlock(&pipe->mutex);
 s->observed_ns = ktime_get_ns();
}
static void cleanup(void)
{
 if (worker) {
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
 r.total_write = (r.progress ? 2*PAGE_SIZE : 0)+r.tail_bytes;
 init_completion(&done);
 original_entry = original_function = 0;
 worker = kthread_create(write_body, NULL, "px1-resize-write");
 if (IS_ERR(worker)) { int error = PTR_ERR(worker); worker = NULL; cleanup(); return error; }
 get_task_struct(worker); r.worker_pid = task_pid_nr(worker); stage = 1; wake_up_process(worker);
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
  if (input.progress < 0 || input.progress > 1 || input.path < 0 || input.path > 2 ||
      (input.tail_bytes != 1 && input.tail_bytes != 7) || (input.hold_ms != 3 && input.hold_ms != 20) ||
      input.repeat < 0 || input.repeat > 1 || input.wfd < 0 || input.wfd > INT_MAX || input.rfd < 0 || input.rfd > INT_MAX) { error = -EINVAL; goto unlock; }
  error = begin(&input);
 } else if (cmd == PARK && stage == 1) {
  error = parked_wait(&r.parked, true);
  if (!error) { pipe_snapshot(&r.parked, true); stage = 2; }
 } else if (cmd == RESIZED && stage == 2) {
  if (r.path == 2) {
   if (!wait_for_completion_timeout(&done, HZ)) error = -ETIMEDOUT;
   else wait_snapshot(&r.resized, false);
  } else error = parked_wait(&r.resized, false);
  if (!error) { pipe_snapshot(&r.resized, false); stage = 3; }
 } else if (cmd == HELD && stage == 3) {
  wait_snapshot(&r.held, false); pipe_snapshot(&r.held, false); stage = 4;
 } else if (cmd == JOIN && stage == 4) {
  if (!wait_for_completion_timeout(&done, HZ)) { error = -ETIMEDOUT; goto unlock; }
  wait_snapshot(&r.joined, false); pipe_snapshot(&r.joined, false);
  kthread_stop_put(worker); worker = NULL;
  r.errors += r.write_calls != 1 || r.write_returns != 1 || r.write_result != r.total_write;
  r.errors += r.joined.waiters != 0 || r.joined.completed != 1;
  stage = 5;
 } else if (cmd == FINISH && stage == 5) {
  if (r.errors) error = -EINVAL;
  else cases++;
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
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1resizewait", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device); pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 48 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Ring growth resumes one native sleeping pipe write without restarting it");
