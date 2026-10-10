// SPDX-License-Identifier: GPL-2.0
/* Native pipe resize/restoration observations; no pipe edits or page pins. */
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
#include <linux/rcupdate.h>
#define BEGIN 0x871
#define PARK 0x872
#define GROWN 0x873
#define RESTORED 0x874
#define GRACE 0x875
#define READOUT 0x876
#define RETRY 0x877
#define FINISH 0x878
struct buffer_view { s64 offset, len, flags, refs, id, ops_retained; };
struct snapshot {
 s64 ring_size, max_usage, nr_accounted, user_accounted, head, tail, slots, bytes, ring_changed;
 s64 waiters, worker_waiters, task_state, on_cpu, worker_completed;
 s64 cached, cache0_id, cache0_refs, cache1_id, cache1_refs;
 struct buffer_view buffers[3];
 s64 observed_ns;
};
struct record {
 s64 index, mode, tail_bytes, hold_ms, repeat, wfd, rfd;
 s64 total_write, write_result, write_calls, write_returns, worker_pid, errors;
 s64 write_begin_ns, write_end_ns, write_ns, grace_begin_ns, grace_end_ns;
 struct snapshot seed, grown, restored, grace, readout, retry, done;
};
static struct record r;
static struct file *writer, *reader;
static struct task_struct *worker;
static struct completion done;
static DEFINE_MUTEX(control_lock);
static unsigned stage, cases, graces, observations, replacements;
static unsigned long original_pages[2], original_ops, previous_ring;
static s64 page_id(struct page *page)
{
 if (!page) return 0;
 if ((unsigned long)page == original_pages[0]) return 1;
 if ((unsigned long)page == original_pages[1]) return 2;
 return 0;
}
static int write_body(void *arg)
{
 char *data;
 unsigned i, prefix = r.mode == 2 ? 2*PAGE_SIZE : 0;
 allow_signal(SIGUSR1);
 data = kmalloc(r.total_write, GFP_KERNEL);
 if (!data) { r.write_result = -ENOMEM; complete_all(&done); return 0; }
 memset(data, 'Q', prefix);
 for (i = 0; i < r.tail_bytes; i++) data[prefix+i] = 'A'+i%26;
 r.write_begin_ns = ktime_get_ns(); r.write_calls++;
 r.write_result = kernel_write(writer, data, r.total_write, NULL);
 r.write_returns++; r.write_end_ns = ktime_get_ns(); r.write_ns = r.write_end_ns-r.write_begin_ns;
 kfree(data); complete_all(&done);
 return 0;
}
static void wait_snapshot(struct snapshot *s)
{
 struct pipe_inode_info *pipe = reader->private_data;
 wait_queue_entry_t *entry;
 unsigned long flags;
 s->waiters = s->worker_waiters = 0; s->task_state = s->on_cpu = -1;
 spin_lock_irqsave(&pipe->wr_wait.lock, flags);
 list_for_each_entry(entry, &pipe->wr_wait.head, entry) {
  s->waiters++;
  if (!worker || entry->private != worker) continue;
  s->worker_waiters++;
  s->task_state = READ_ONCE(worker->__state); s->on_cpu = READ_ONCE(worker->on_cpu);
 }
 spin_unlock_irqrestore(&pipe->wr_wait.lock, flags);
 s->worker_completed = r.mode ? completion_done(&done) : 0;
}
static int parked_wait(struct snapshot *s)
{
 u64 deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  wait_snapshot(s);
  if (s->waiters == 1 && s->worker_waiters == 1 && s->task_state == TASK_INTERRUPTIBLE && !s->on_cpu && !s->worker_completed) return 0;
  if (s->worker_completed || ktime_get_ns() >= deadline) return -ETIMEDOUT;
  usleep_range(50,100);
 }
}
static void pipe_snapshot(struct snapshot *s, bool capture)
{
 struct pipe_inode_info *pipe = reader->private_data;
 struct pipe_buffer *b;
 struct buffer_view *view;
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
 memset(s->buffers, 0, sizeof(s->buffers));
 for (i = 0; i < min_t(unsigned, s->slots, 3); i++) {
  b = pipe_buf(pipe, pipe->tail+i); view = &s->buffers[i];
  view->offset = b->offset; view->len = b->len; view->flags = b->flags;
  view->refs = page_ref_count(b->page); view->id = page_id(b->page);
  view->ops_retained = (unsigned long)b->ops == original_ops;
 }
 s->cached = s->cache0_id = s->cache0_refs = s->cache1_id = s->cache1_refs = 0;
 for (i = 0; i < ARRAY_SIZE(pipe->tmp_page); i++) {
  struct page *page = pipe->tmp_page[i];
  if (!page) continue;
  s->cached++;
  if (i == 0) { s->cache0_id = page_id(page); s->cache0_refs = page_ref_count(page); }
  else { s->cache1_id = page_id(page); s->cache1_refs = page_ref_count(page); }
 }
 mutex_unlock(&pipe->mutex);
 s->observed_ns = ktime_get_ns(); observations++; replacements += s->ring_changed;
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
 init_completion(&done); worker = NULL;
 r.total_write = r.mode ? (r.mode == 2 ? 2*PAGE_SIZE : 0)+r.tail_bytes : 0;
 if (r.mode) {
  worker = kthread_create(write_body, NULL, "px1-restore-write");
  if (IS_ERR(worker)) { int error = PTR_ERR(worker); worker = NULL; cleanup(); return error; }
  get_task_struct(worker); r.worker_pid = task_pid_nr(worker); wake_up_process(worker);
 }
 stage = 1; return 0;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 static struct record input; /* Serialized by control_lock below. */
 int error = 0;
 if (cmd < BEGIN || cmd > FINISH) return -ENOTTY;
 mutex_lock(&control_lock);
 if (cmd == BEGIN) {
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto unlock; }
  if (input.mode < 0 || input.mode > 2 || (input.tail_bytes != 1 && input.tail_bytes != 7 && input.tail_bytes != PAGE_SIZE) ||
      (input.hold_ms != 3 && input.hold_ms != 20) || input.repeat < 0 || input.repeat > 1 ||
      input.wfd < 0 || input.wfd > INT_MAX || input.rfd < 0 || input.rfd > INT_MAX) { error = -EINVAL; goto unlock; }
  error = begin(&input);
 } else if (cmd == PARK && stage == 1) {
  if (r.mode) error = parked_wait(&r.seed);
  else wait_snapshot(&r.seed);
  if (!error) { pipe_snapshot(&r.seed, true); stage = 2; }
 } else if (cmd == GROWN && stage == 2) {
  if (worker) {
   if (!wait_for_completion_timeout(&done, HZ)) { error = -ETIMEDOUT; goto unlock; }
   kthread_stop_put(worker); worker = NULL;
  }
  /* The worker is joined; retaining its writer file would prevent reader EOF. */
  fput(writer); writer = NULL;
  wait_snapshot(&r.grown); pipe_snapshot(&r.grown, false); stage = 3;
 } else if (cmd == RESTORED && stage == 3) {
  wait_snapshot(&r.restored); pipe_snapshot(&r.restored, false); stage = 4;
 } else if (cmd == GRACE && stage == 4) {
  r.grace_begin_ns = ktime_get_ns(); synchronize_rcu(); r.grace_end_ns = ktime_get_ns(); graces++;
  wait_snapshot(&r.grace); pipe_snapshot(&r.grace, false); stage = 5;
 } else if (cmd == READOUT && stage == 5) {
  wait_snapshot(&r.readout); pipe_snapshot(&r.readout, false); stage = 6;
 } else if (cmd == RETRY && stage == 6) {
  wait_snapshot(&r.retry); pipe_snapshot(&r.retry, false); stage = 7;
 } else if (cmd == FINISH && stage == 7) {
  wait_snapshot(&r.done); pipe_snapshot(&r.done, false);
  r.errors += r.write_calls != !!r.mode || r.write_returns != !!r.mode || r.write_result != r.total_write;
  r.errors += r.done.slots != 0 || r.done.waiters != 0;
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
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1growthrestore", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u observations=%u graces=%u replacements=%u status=%s\n", cases, observations, graces, replacements,
  cases == 36 && observations == 252 && graces == 36 && replacements == 84 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Restoring old pipe capacity after growth does not reverse resumed writer output");
