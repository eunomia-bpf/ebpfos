// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: final file release creates another asynchronous effect.
 * Storage and module text remain resident throughout observation. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/anon_inodes.h>
#include <linux/file.h>
#include <linux/kref.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <linux/slab.h>
#include <linux/uaccess.h>

#define SETUP 0x751
#define DROP 0x752
#define WAIT 0x753
#define INFO 0x754
#define JOIN 0x755
struct request { u32 mode, api, hold_ms, reserved; };
struct info {
 u32 refs, released, entries, completed, active, pending, busy;
 u32 work_ref, blocker_ref, blocker_active, blocker_completed, callback_stored;
 u32 drop_release_seen, drop_entries_seen, queued, join_rc, joined, wakes;
 u64 drop_begin_ns, drop_end_ns, release_begin_ns, release_end_ns;
 u64 entry_ns, work_end_ns, join_begin_ns, wake_ns, join_end_ns;
};
struct object {
 struct kref refs;
 struct mutex lock;
 struct file *victim;
 struct workqueue_struct *queue;
 struct work_struct blocker, work;
 struct completion blocker_entered, entered, blocker_gate, work_gate;
 struct hrtimer timer;
 struct request req;
 struct info data;
 atomic_t work_ref, blocker_ref, active, blocker_active;
 bool configured, closing;
};
static atomic_t created, freed, files, releases, queued, entries, completed;
static atomic_t blocker_entries, blocker_completed, ref_gets, ref_puts, wakes, joins;
static void free_object(struct kref *ref)
{
 struct object *o = container_of(ref, struct object, refs);
 atomic_inc(&freed);
 kfree(o);
}
static void put_work_ref(struct object *o)
{
 if (atomic_xchg(&o->work_ref, 0)) {
  atomic_inc(&ref_puts);
  kref_put(&o->refs, free_object);
 }
}
static void retired_work(struct work_struct *work)
{
 struct object *o = container_of(work, struct object, work);
 WRITE_ONCE(o->data.entry_ns, ktime_get_ns());
 WRITE_ONCE(o->data.entries, 1);
 atomic_inc(&entries);
 atomic_set(&o->active, 1);
 complete(&o->entered);
 if (o->req.mode) wait_for_completion(&o->work_gate);
 WRITE_ONCE(o->data.work_end_ns, ktime_get_ns());
 WRITE_ONCE(o->data.completed, 1);
 atomic_inc(&completed);
 atomic_set(&o->active, 0);
 put_work_ref(o);
}
static void blocker_work(struct work_struct *work)
{
 struct object *o = container_of(work, struct object, blocker);
 atomic_inc(&blocker_entries);
 atomic_set(&o->blocker_active, 1);
 complete(&o->blocker_entered);
 wait_for_completion(&o->blocker_gate);
 atomic_set(&o->blocker_active, 0);
 WRITE_ONCE(o->data.blocker_completed, 1);
 atomic_inc(&blocker_completed);
 if (atomic_xchg(&o->blocker_ref, 0)) kref_put(&o->refs, free_object);
}
static enum hrtimer_restart wake_work(struct hrtimer *timer)
{
 struct object *o = container_of(timer, struct object, timer);
 WRITE_ONCE(o->data.wake_ns, ktime_get_ns());
 WRITE_ONCE(o->data.wakes, 1);
 atomic_inc(&wakes);
 complete(&o->blocker_gate);
 complete(&o->work_gate);
 return HRTIMER_NORESTART;
}
static int retired_release(struct inode *inode, struct file *file)
{
 struct object *o = file->private_data;
 WRITE_ONCE(o->data.release_begin_ns, ktime_get_ns());
 mutex_lock(&o->lock);
 if (!o->closing) {
  kref_get(&o->refs);
  atomic_set(&o->work_ref, 1);
  atomic_inc(&ref_gets);
  o->data.queued = queue_work(o->queue, &o->work);
  if (o->data.queued) atomic_inc(&queued);
  else put_work_ref(o);
 }
 WRITE_ONCE(o->data.release_end_ns, ktime_get_ns());
 WRITE_ONCE(o->data.released, 1);
 atomic_inc(&releases);
 mutex_unlock(&o->lock);
 kref_put(&o->refs, free_object); /* File-owned reference, never read file again. */
 return 0;
}
static const struct file_operations victim_ops = {
 .owner = THIS_MODULE, .release = retired_release,
};
static int control_open(struct inode *inode, struct file *file)
{
 struct object *o = kzalloc(sizeof(*o), GFP_KERNEL);
 if (!o) return -ENOMEM;
 kref_init(&o->refs);
 mutex_init(&o->lock);
 init_completion(&o->blocker_entered);
 init_completion(&o->entered);
 init_completion(&o->blocker_gate);
 init_completion(&o->work_gate);
 INIT_WORK(&o->blocker, blocker_work);
 INIT_WORK(&o->work, retired_work);
 hrtimer_setup(&o->timer, wake_work, CLOCK_MONOTONIC, HRTIMER_MODE_REL_HARD);
 o->queue = alloc_ordered_workqueue("px1-release-work", 0);
 if (!o->queue) { kfree(o); return -ENOMEM; }
 file->private_data = o;
 atomic_inc(&created);
 return 0;
}
static long control_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct object *o = file->private_data;
 struct file *victim;
 struct info i;
 if (cmd == SETUP) {
  if (o->configured) return -EINVAL;
  if (copy_from_user(&o->req, (void __user *)arg, sizeof(o->req))) return -EFAULT;
  if (o->req.mode > 1 || o->req.api > 1 ||
      (o->req.hold_ms != 3 && o->req.hold_ms != 20)) return -EINVAL;
  kref_get(&o->refs);
  o->victim = anon_inode_getfile("px1-retired", &victim_ops, o, O_RDONLY);
  if (IS_ERR(o->victim)) {
   int error = PTR_ERR(o->victim);
   o->victim = NULL;
   kref_put(&o->refs, free_object);
   return error;
  }
  atomic_inc(&files);
  o->configured = true;
  if (!o->req.mode) {
   kref_get(&o->refs);
   atomic_set(&o->blocker_ref, 1);
   queue_work(o->queue, &o->blocker);
   if (!wait_for_completion_timeout(&o->blocker_entered, msecs_to_jiffies(1000)))
    return -ETIMEDOUT;
  }
  return 0;
 }
 if (!o->configured) return -EINVAL;
 if (cmd == DROP) {
  mutex_lock(&o->lock);
  victim = o->victim;
  o->victim = NULL;
  mutex_unlock(&o->lock);
  if (!victim) return -EINVAL;
  o->data.drop_begin_ns = ktime_get_ns();
  fput(victim);
  o->data.drop_end_ns = ktime_get_ns();
  o->data.drop_release_seen = READ_ONCE(o->data.released);
  o->data.drop_entries_seen = READ_ONCE(o->data.entries);
  return 0; /* Ordinary return to user runs task work. */
 }
 if (cmd == WAIT) {
  if (o->req.mode && !wait_for_completion_timeout(&o->entered, msecs_to_jiffies(1000)))
   return -ETIMEDOUT;
  return 0;
 }
 if (cmd == INFO) {
  i = o->data;
  i.refs = refcount_read(&o->refs.refcount);
  i.active = atomic_read(&o->active);
  i.pending = work_pending(&o->work);
  i.busy = work_busy(&o->work);
  i.work_ref = atomic_read(&o->work_ref);
  i.blocker_ref = atomic_read(&o->blocker_ref);
  i.blocker_active = atomic_read(&o->blocker_active);
  i.callback_stored = o->work.func == retired_work;
  return copy_to_user((void __user *)arg, &i, sizeof(i)) ? -EFAULT : 0;
 }
 if (cmd == JOIN) {
  if (!READ_ONCE(o->data.released) || o->data.joined) return -EINVAL;
  o->data.join_begin_ns = ktime_get_ns();
  if (o->req.mode || !o->req.api)
   hrtimer_start(&o->timer, ms_to_ktime(o->req.hold_ms), HRTIMER_MODE_REL_HARD);
  o->data.join_rc = o->req.api ? cancel_work_sync(&o->work) : flush_work(&o->work);
  if (o->req.api && o->data.join_rc) put_work_ref(o);
  complete_all(&o->blocker_gate);
  flush_work(&o->blocker);
  hrtimer_cancel(&o->timer);
  o->data.join_end_ns = ktime_get_ns();
  o->data.joined = 1;
  atomic_inc(&joins);
  return 0;
 }
 return -ENOTTY;
}
static int control_release(struct inode *inode, struct file *file)
{
 struct object *o = file->private_data;
 struct file *victim;
 mutex_lock(&o->lock);
 o->closing = true;
 victim = o->victim;
 o->victim = NULL;
 mutex_unlock(&o->lock);
 if (victim) __fput_sync(victim);
 complete_all(&o->blocker_gate);
 complete_all(&o->work_gate);
 if (cancel_work_sync(&o->work)) put_work_ref(o);
 flush_work(&o->blocker);
 hrtimer_cancel(&o->timer);
 destroy_workqueue(o->queue);
 kref_put(&o->refs, free_object);
 return 0;
}
static const struct file_operations control_ops = {
 .owner = THIS_MODULE, .open = control_open, .unlocked_ioctl = control_ioctl,
 .release = control_release,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "px1releasework", .fops = &control_ops,
};
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT created=%d freed=%d files=%d releases=%d queued=%d entries=%d completed=%d blocker_entries=%d blocker_completed=%d ref_gets=%d ref_puts=%d wakes=%d joins=%d live=%d\n",
  atomic_read(&created), atomic_read(&freed), atomic_read(&files), atomic_read(&releases),
  atomic_read(&queued), atomic_read(&entries), atomic_read(&completed),
  atomic_read(&blocker_entries), atomic_read(&blocker_completed),
  atomic_read(&ref_gets), atomic_read(&ref_puts), atomic_read(&wakes), atomic_read(&joins),
  atomic_read(&created) - atomic_read(&freed));
}
module_init(probe_init);
module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Final file release creates work beyond task-work completion");
