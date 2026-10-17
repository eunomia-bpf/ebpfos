// SPDX-License-Identifier: GPL-2.0
/* Native slot readiness versus a fresh write merge and retained wait. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/page_ref.h>
#include <linux/highmem.h>
#include <linux/uaccess.h>
#include <linux/kthread.h>
#include <linux/sched/task.h>
#include <linux/sched/signal.h>
#include <linux/completion.h>
#include <linux/delay.h>
#include <linux/slab.h>
#include <linux/ktime.h>
#define BEGIN 0x8a1
#define GROWN 0x8a2
#define FRESH 0x8a3
#define HELD 0x8a4
#define JOIN 0x8a5
#define POLLED 0x8a6
#define VACANT 0x8a7
#define FINISH 0x8a8
struct wait_state { s64 state, on_cpu, entry_retained, function_retained, exclusive, nvcsw, rank; };
struct buffer_state { s64 offset, len, flags, refs, original_id, tag; };
struct snapshot {
 s64 ring_size, max_usage, nr_accounted, head, tail, slots, bytes, ring_changed, waiters, waiter_mask, done_mask, observed_ns, poll_usage;
 struct wait_state waits[3];
 struct buffer_state buffers[4];
};
struct writer_result { s64 pid, calls, returns, result, begin_ns, end_ns; };
struct record {
 s64 index, writers, chunk_bytes, fresh_bytes, hold_ms, repeat, wfd, rfd, ffd;
 s64 files_distinct, pipe_shared, ops_equal, original_nonblock, fresh_nonblock;
 struct writer_result workers[3];
 struct snapshot parked, grown, polled, fresh, held, joined, vacant;
};
struct worker_state { struct task_struct *task; struct completion done; unsigned id; unsigned long entry, function; };
static struct record r;
static struct worker_state workers[3];
static struct file *writer, *reader;
static unsigned stage, cases;
static unsigned long original_pages[2], previous_ring;
static DEFINE_MUTEX(control_lock);
static int write_body(void *arg)
{
 struct worker_state *w = arg;
 struct writer_result *out = &r.workers[w->id];
 char *data = kmalloc(r.chunk_bytes, GFP_KERNEL);
 allow_signal(SIGUSR1);
 if (!data) { out->result = -ENOMEM; complete_all(&w->done); return 0; }
 memset(data, 'A'+w->id, r.chunk_bytes);
 out->begin_ns = ktime_get_ns(); out->calls++;
 out->result = kernel_write(writer, data, r.chunk_bytes, NULL);
 out->returns++; out->end_ns = ktime_get_ns();
 kfree(data); complete_all(&w->done);
 return 0;
}
static void wait_snapshot(struct snapshot *s, bool capture)
{
 struct pipe_inode_info *pipe = reader->private_data;
 wait_queue_entry_t *entry;
 unsigned long flags;
 unsigned i;
 s->waiters = s->waiter_mask = s->done_mask = 0;
 for (i = 0; i < 3; i++) {
  memset(&s->waits[i], 0, sizeof(s->waits[i]));
  s->waits[i].state = s->waits[i].on_cpu = -1;
  if (workers[i].task) s->waits[i].nvcsw = READ_ONCE(workers[i].task->nvcsw);
  if (completion_done(&workers[i].done)) s->done_mask |= 1U<<i;
 }
 spin_lock_irqsave(&pipe->wr_wait.lock, flags);
 list_for_each_entry(entry, &pipe->wr_wait.head, entry) {
  s->waiters++;
  for (i = 0; i < r.writers; i++) {
   struct worker_state *w = &workers[i];
   struct wait_state *v = &s->waits[i];
   if (entry->private != w->task) continue;
   s->waiter_mask |= 1U<<i;
   if (capture) { w->entry = (unsigned long)entry; w->function = (unsigned long)entry->func; }
   v->entry_retained = (unsigned long)entry == w->entry;
   v->function_retained = (unsigned long)entry->func == w->function;
   v->exclusive = !!(entry->flags & WQ_FLAG_EXCLUSIVE);
   v->rank = s->waiters;
   v->state = READ_ONCE(w->task->__state); v->on_cpu = READ_ONCE(w->task->on_cpu);
  }
 }
 spin_unlock_irqrestore(&pipe->wr_wait.lock, flags);
}
static int await_state(struct snapshot *s, unsigned wanted_done, unsigned wanted_wait, bool capture)
{
 u64 deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  bool sleeping = true;
  unsigned i;
  wait_snapshot(s, capture);
  for (i = 0; i < r.writers; i++) if (wanted_wait & (1U<<i))
   sleeping &= s->waits[i].state == TASK_INTERRUPTIBLE && !s->waits[i].on_cpu;
  if (s->done_mask == wanted_done && s->waiter_mask == wanted_wait && s->waiters == hweight32(wanted_wait) && sleeping) return 0;
  if (ktime_get_ns() >= deadline) return -ETIMEDOUT;
  usleep_range(50,100);
 }
}
static void pipe_snapshot(struct snapshot *s, bool capture)
{
 struct pipe_inode_info *pipe = reader->private_data;
 unsigned i;
 mutex_lock(&pipe->mutex);
 if (capture) {
  original_pages[0] = (unsigned long)pipe_buf(pipe, pipe->tail)->page;
  original_pages[1] = (unsigned long)pipe_buf(pipe, pipe->tail+1)->page;
  previous_ring = (unsigned long)pipe->bufs;
 }
 s->ring_size = pipe->ring_size; s->max_usage = pipe->max_usage; s->nr_accounted = pipe->nr_accounted;
 s->poll_usage = READ_ONCE(pipe->poll_usage);
 s->head = pipe->head; s->tail = pipe->tail; s->slots = pipe_buf_usage(pipe); s->bytes = 0;
 s->ring_changed = previous_ring != (unsigned long)pipe->bufs; previous_ring = (unsigned long)pipe->bufs;
 for (i = 0; i < 4; i++) {
  struct buffer_state *v = &s->buffers[i];
  struct pipe_buffer *b;
  char *mapped;
  memset(v, 0, sizeof(*v));
  if (i >= s->slots) continue;
  b = pipe_buf(pipe, pipe->tail+i);
  v->offset = b->offset; v->len = b->len; v->flags = b->flags; v->refs = page_ref_count(b->page);
  v->original_id = (unsigned long)b->page == original_pages[0] ? 1 : (unsigned long)b->page == original_pages[1] ? 2 : 0;
  mapped = kmap_local_page(b->page); v->tag = (unsigned char)mapped[b->offset]; kunmap_local(mapped);
  s->bytes += b->len;
 }
 mutex_unlock(&pipe->mutex);
 s->observed_ns = ktime_get_ns();
}
static void cleanup(void)
{
 unsigned i;
 for (i = 0; i < 3; i++) if (workers[i].task) {
  if (!completion_done(&workers[i].done)) send_sig(SIGUSR1, workers[i].task, 1);
  kthread_stop_put(workers[i].task); workers[i].task = NULL;
 }
 if (writer) fput(writer);
 if (reader) fput(reader);
 writer = reader = NULL; stage = 0;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 static struct record input; /* Copy and use serialized by control_lock. */
 int error = 0;
 unsigned i;
 if (cmd < BEGIN || cmd > FINISH) return -ENOTTY;
 mutex_lock(&control_lock);
 if (cmd == BEGIN) {
  if (stage) { error = -EBUSY; goto out; }
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto out; }
  if (input.writers != 3 || (input.fresh_bytes != 1 && input.fresh_bytes != 7) ||
      (input.chunk_bytes != 1 && input.chunk_bytes != 7 && input.chunk_bytes != PAGE_SIZE) ||
      (input.hold_ms != 3 && input.hold_ms != 20) || input.repeat < 0 || input.repeat > 1 ||
      input.wfd < 0 || input.wfd > INT_MAX || input.rfd < 0 || input.rfd > INT_MAX || input.ffd < 0 || input.ffd > INT_MAX) { error = -EINVAL; goto out; }
  r = input;
  for (i = 0; i < 3; i++) { memset(&workers[i], 0, sizeof(workers[i])); init_completion(&workers[i].done); workers[i].id = i; }
  writer = fget(r.wfd); reader = fget(r.rfd);
  if (!writer || !reader) { error = -EBADF; cleanup(); goto out; }
  {
   struct file *fresh = fget(r.ffd);
   if (!fresh) { error = -EBADF; cleanup(); goto out; }
   r.files_distinct = fresh != writer;
   r.pipe_shared = fresh->private_data == writer->private_data;
   r.ops_equal = fresh->f_op == writer->f_op;
   r.original_nonblock = !!(writer->f_flags & O_NONBLOCK);
   r.fresh_nonblock = !!(fresh->f_flags & O_NONBLOCK);
   fput(fresh);
  }
  for (i = 0; i < r.writers; i++) {
   workers[i].task = kthread_create(write_body, &workers[i], "px1-chain-%u", i);
   if (IS_ERR(workers[i].task)) { error = PTR_ERR(workers[i].task); workers[i].task = NULL; cleanup(); goto out; }
   get_task_struct(workers[i].task); r.workers[i].pid = task_pid_nr(workers[i].task);
   wake_up_process(workers[i].task);
   error = await_state(&r.parked, 0, (1U<<(i+1))-1, true);
   if (error) { cleanup(); goto out; }
  }
  pipe_snapshot(&r.parked, true); stage = 1;
 } else if (cmd == GROWN && stage == 1) {
  error = await_state(&r.grown, 3, r.writers == 3 ? 4 : 0, false);
  if (!error) { pipe_snapshot(&r.grown, false); stage = 2; }
 } else if (cmd == POLLED && stage == 2) {
  error = await_state(&r.polled, 3, 4, false);
  if (!error) { pipe_snapshot(&r.polled, false); stage = 3; }
 } else if (cmd == FRESH && stage == 3) {
  error = await_state(&r.fresh, 3, 4, false);
  if (!error) { pipe_snapshot(&r.fresh, false); stage = 4; }
 } else if (cmd == HELD && stage == 4) {
  wait_snapshot(&r.held, false); pipe_snapshot(&r.held, false); stage = 5;
 } else if (cmd == JOIN && stage == 5) {
  for (i = 0; i < r.writers; i++) if (!wait_for_completion_timeout(&workers[i].done, HZ)) { error = -ETIMEDOUT; goto out; }
  error = await_state(&r.joined, (1U<<r.writers)-1, 0, false);
  if (!error) {
   pipe_snapshot(&r.joined, false);
   for (i = 0; i < r.writers; i++) { kthread_stop_put(workers[i].task); workers[i].task = NULL; }
   /* The client still owns wfd; drop our writer reference before its EOF drain. */
   fput(writer); writer = NULL; stage = 6;
  }
 } else if (cmd == VACANT && stage == 6) {
  wait_snapshot(&r.vacant, false); pipe_snapshot(&r.vacant, false); stage = 7;
 } else if (cmd == FINISH && stage == 7) { cases++; cleanup(); }
 else { error = -EINVAL; goto out; }
out:
 if (copy_to_user((void __user *)arg, &r, sizeof(r))) error = -EFAULT;
 mutex_unlock(&control_lock); return error;
}
static int control_release(struct inode *inode, struct file *file)
{ mutex_lock(&control_lock); cleanup(); mutex_unlock(&control_lock); return 0; }
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl, .release = control_release };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1mergepoll", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{ misc_deregister(&device); pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 24 ? "pass" : "incomplete"); }
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Pipe polling observes free slots even when a fresh small write can merge");
