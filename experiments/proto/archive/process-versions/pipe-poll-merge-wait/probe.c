// SPDX-License-Identifier: GPL-2.0
/* Observe one native poll registration on an otherwise private pipe. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/poll.h>
#include <linux/pid.h>
#include <linux/sched/task.h>
#include <linux/page_ref.h>
#include <linux/highmem.h>
#include <linux/uaccess.h>
#include <linux/delay.h>
#include <linux/ktime.h>
#define BEGIN 0x8c1
#define PARKED 0x8c2
#define FRESH 0x8c3
#define HELD 0x8c4
#define JOINED 0x8c5
#define FINISH 0x8c6
struct buffer_state { s64 offset, len, flags, refs, tag; };
struct snapshot {
 s64 ring_size, max_usage, head, tail, slots, bytes, poll_usage, waiters;
 s64 state, on_cpu, nvcsw, entry_retained, function_retained, private_retained;
 s64 task_matches, file_matches, exclusive, key, triggered, observed_ns;
 struct buffer_state buffers[2];
};
struct record {
 s64 index, seed_request_bytes, fresh_request_bytes, hold_ms, repeat, rfd, wfd, ffd, poll_tid;
 s64 files_distinct, pipe_shared, ops_equal, original_nonblock, fresh_nonblock;
 struct snapshot initial, parked, fresh, held, joined;
};
static struct record r;
static struct file *reader, *writer;
static struct task_struct *poll_task;
static unsigned long saved_entry, saved_function, saved_private;
static unsigned stage, cases;
static DEFINE_MUTEX(control_lock);
static void snapshot(struct snapshot *s, bool capture)
{
 struct pipe_inode_info *pipe = reader->private_data;
 wait_queue_entry_t *wait;
 unsigned long flags;
 unsigned i;
 memset(s, 0, sizeof(*s));
 s->state = s->on_cpu = -1;
 if (poll_task) {
  s->state = READ_ONCE(poll_task->__state); s->on_cpu = READ_ONCE(poll_task->on_cpu);
  s->nvcsw = READ_ONCE(poll_task->nvcsw);
 }
 mutex_lock(&pipe->mutex);
 s->ring_size = pipe->ring_size; s->max_usage = pipe->max_usage;
 s->head = pipe->head; s->tail = pipe->tail; s->slots = pipe_buf_usage(pipe);
 s->poll_usage = READ_ONCE(pipe->poll_usage);
 for (i = 0; i < 2 && i < s->slots; i++) {
  struct pipe_buffer *b = pipe_buf(pipe, pipe->tail+i);
  struct buffer_state *v = &s->buffers[i];
  char *mapped;
  v->offset = b->offset; v->len = b->len; v->flags = b->flags; v->refs = page_ref_count(b->page);
  mapped = kmap_local_page(b->page); v->tag = (unsigned char)mapped[b->offset]; kunmap_local(mapped);
  s->bytes += b->len;
 }
 mutex_unlock(&pipe->mutex);
 spin_lock_irqsave(&pipe->wr_wait.lock, flags);
 list_for_each_entry(wait, &pipe->wr_wait.head, entry) {
  struct poll_table_entry *entry;
  struct poll_wqueues *pwq;
  s->waiters++;
  /* This fixture has only one poll caller, no writers or other wait users. */
  if (!poll_task || wait->flags & WQ_FLAG_EXCLUSIVE) continue;
  entry = container_of(wait, struct poll_table_entry, wait);
  pwq = wait->private;
  if (pwq->polling_task != poll_task || entry->filp != writer) continue;
  if (capture) { saved_entry = (unsigned long)wait; saved_function = (unsigned long)wait->func; saved_private = (unsigned long)pwq; }
  s->entry_retained = (unsigned long)wait == saved_entry;
  s->function_retained = (unsigned long)wait->func == saved_function;
  s->private_retained = (unsigned long)pwq == saved_private;
  s->task_matches = pwq->polling_task == poll_task; s->file_matches = entry->filp == writer;
  s->exclusive = !!(wait->flags & WQ_FLAG_EXCLUSIVE);
  s->key = (__force unsigned)entry->key; s->triggered = READ_ONCE(pwq->triggered);
 }
 spin_unlock_irqrestore(&pipe->wr_wait.lock, flags);
 s->observed_ns = ktime_get_ns();
}
static int await_sleep(struct snapshot *s, bool capture)
{
 u64 deadline = ktime_get_ns()+1000000000ULL;
 for (;;) {
  snapshot(s, capture);
  if (s->waiters == 1 && s->task_matches && s->file_matches && s->state == TASK_INTERRUPTIBLE && !s->on_cpu) return 0;
  if (ktime_get_ns() >= deadline) return -ETIMEDOUT;
  usleep_range(50,100);
 }
}
static void cleanup(void)
{
 if (reader) fput(reader);
 if (writer) fput(writer);
 if (poll_task) put_task_struct(poll_task);
 reader = writer = NULL; poll_task = NULL; stage = 0;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 static struct record input;
 int error = 0;
 mutex_lock(&control_lock);
 if (cmd == BEGIN) {
  struct file *fresh;
  if (stage) { error = -EBUSY; goto out; }
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto out; }
  r = input;
  reader = fget(r.rfd); writer = fget(r.wfd); fresh = fget(r.ffd);
  if (!reader || !writer || !fresh) { if (fresh) fput(fresh); error = -EBADF; cleanup(); goto out; }
  r.files_distinct = fresh != writer; r.pipe_shared = fresh->private_data == writer->private_data && reader->private_data == writer->private_data;
  r.ops_equal = fresh->f_op == writer->f_op;
  r.original_nonblock = !!(writer->f_flags & O_NONBLOCK); r.fresh_nonblock = !!(fresh->f_flags & O_NONBLOCK);
  fput(fresh); snapshot(&r.initial, false); stage = 1;
 } else if (cmd == PARKED && stage == 1) {
  struct pid *pid;
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto out; }
  r.poll_tid = input.poll_tid;
  pid = find_get_pid(r.poll_tid); poll_task = get_pid_task(pid, PIDTYPE_PID); put_pid(pid);
  if (!poll_task) { error = -ESRCH; goto out; }
  error = await_sleep(&r.parked, true); if (!error) stage = 2;
 } else if (cmd == FRESH && stage == 2) {
  error = await_sleep(&r.fresh, false); if (!error) stage = 3;
 } else if (cmd == HELD && stage == 3) {
  error = await_sleep(&r.held, false); if (!error) stage = 4;
 } else if (cmd == JOINED && stage == 4) {
  snapshot(&r.joined, false);
  /* Client owns both writer descriptions; release observer before EOF. */
  fput(writer); writer = NULL; stage = 5;
 } else if (cmd == FINISH && stage == 5) { cases++; cleanup(); }
 else error = -EINVAL;
out:
 if (copy_to_user((void __user *)arg, &r, sizeof(r))) error = -EFAULT;
 mutex_unlock(&control_lock); return error;
}
static int control_release(struct inode *inode, struct file *file)
{ mutex_lock(&control_lock); cleanup(); mutex_unlock(&control_lock); return 0; }
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl, .release = control_release };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1pollmergewait", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{ misc_deregister(&device); pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 24 ? "pass" : "incomplete"); }
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native sleeping poll registration versus a fresh pipe merge");
