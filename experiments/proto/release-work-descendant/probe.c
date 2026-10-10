// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic. Parent creates a child on a different queue; both
 * native callbacks and their storage stay resident until complete cleanup. */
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
#define JOIN_PARENT 0x755
#define JOIN_CHILD 0x756
struct request { u32 mode, parent_api, api, hold_ms; };
struct work_state {
 u32 entries, completed, active, pending, busy, owned, callback_stored, queued;
 u64 entry_ns, end_ns;
};
struct info {
 u32 refs, released, drop_release_seen, drop_entries_seen;
 u32 blocker_owned, blocker_active, blocker_completed, parent_joined, parent_join_rc;
 u32 child_joined, child_join_rc, wakes;
 struct work_state state[2];
 u64 drop_begin_ns, drop_end_ns, release_begin_ns, release_end_ns;
 u64 parent_join_begin_ns, parent_join_end_ns, child_join_begin_ns, wake_ns, child_join_end_ns;
};
struct object {
 struct kref refs;
 struct mutex lock;
 struct file *victim;
 struct workqueue_struct *parent_queue, *child_queue;
 struct work_struct parent, child, blocker;
 struct completion parent_entered, child_entered, blocker_entered;
 struct completion parent_gate, child_gate, blocker_gate;
 struct hrtimer timer;
 struct request req;
 struct info data;
 atomic_t owned[2], active[2], blocker_owned, blocker_active;
 bool configured, closing;
};
static atomic_t created, freed, files, releases, queued[2], entries[2], completed[2];
static atomic_t acquired[2], returned[2], blocker_entries, blocker_completed, wakes, joins[2];
static void free_object(struct kref *ref)
{
 atomic_inc(&freed);
 kfree(container_of(ref, struct object, refs));
}
static void put_work_ref(struct object *o, unsigned slot)
{
 if (atomic_xchg(&o->owned[slot], 0)) {
  atomic_inc(&returned[slot]);
  kref_put(&o->refs, free_object);
 }
}
static void child_work(struct work_struct *work)
{
 struct object *o = container_of(work, struct object, child);
 o->data.state[1].entry_ns = ktime_get_ns();
 o->data.state[1].entries = 1;
 atomic_inc(&entries[1]);
 atomic_set(&o->active[1], 1);
 complete(&o->child_entered);
 if (o->req.mode) wait_for_completion(&o->child_gate);
 o->data.state[1].end_ns = ktime_get_ns();
 o->data.state[1].completed = 1;
 atomic_inc(&completed[1]);
 atomic_set(&o->active[1], 0);
 put_work_ref(o, 1);
}
static void parent_work(struct work_struct *work)
{
 struct object *o = container_of(work, struct object, parent);
 o->data.state[0].entry_ns = ktime_get_ns();
 o->data.state[0].entries = 1;
 atomic_inc(&entries[0]);
 atomic_set(&o->active[0], 1);
 complete(&o->parent_entered);
 wait_for_completion(&o->parent_gate);
 mutex_lock(&o->lock);
 if (!o->closing) {
  kref_get(&o->refs);
  atomic_set(&o->owned[1], 1);
  atomic_inc(&acquired[1]);
  o->data.state[1].queued = queue_work(o->child_queue, &o->child);
  if (o->data.state[1].queued) atomic_inc(&queued[1]);
  else put_work_ref(o, 1);
 }
 mutex_unlock(&o->lock);
 /* Running mode deliberately establishes child entry before parent return.
  * The child keeps sleeping; the parent never waits for child completion. */
 if (o->req.mode && o->data.state[1].queued) wait_for_completion(&o->child_entered);
 o->data.state[0].end_ns = ktime_get_ns();
 o->data.state[0].completed = 1;
 atomic_inc(&completed[0]);
 atomic_set(&o->active[0], 0);
 put_work_ref(o, 0);
}
static void blocker_work(struct work_struct *work)
{
 struct object *o = container_of(work, struct object, blocker);
 atomic_inc(&blocker_entries);
 atomic_set(&o->blocker_active, 1);
 complete(&o->blocker_entered);
 wait_for_completion(&o->blocker_gate);
 atomic_set(&o->blocker_active, 0);
 o->data.blocker_completed = 1;
 atomic_inc(&blocker_completed);
 if (atomic_xchg(&o->blocker_owned, 0)) kref_put(&o->refs, free_object);
}
static enum hrtimer_restart wake_child(struct hrtimer *timer)
{
 struct object *o = container_of(timer, struct object, timer);
 o->data.wake_ns = ktime_get_ns();
 o->data.wakes = 1;
 atomic_inc(&wakes);
 complete(&o->blocker_gate);
 complete(&o->child_gate);
 return HRTIMER_NORESTART;
}
static int victim_release(struct inode *inode, struct file *file)
{
 struct object *o = file->private_data;
 o->data.release_begin_ns = ktime_get_ns();
 mutex_lock(&o->lock);
 if (!o->closing) {
  kref_get(&o->refs);
  atomic_set(&o->owned[0], 1);
  atomic_inc(&acquired[0]);
  o->data.state[0].queued = queue_work(o->parent_queue, &o->parent);
  if (o->data.state[0].queued) atomic_inc(&queued[0]);
  else put_work_ref(o, 0);
 }
 o->data.release_end_ns = ktime_get_ns();
 o->data.released = 1;
 atomic_inc(&releases);
 mutex_unlock(&o->lock);
 kref_put(&o->refs, free_object);
 return 0;
}
static const struct file_operations victim_ops = { .owner = THIS_MODULE, .release = victim_release };
static int control_open(struct inode *inode, struct file *file)
{
 struct object *o = kzalloc(sizeof(*o), GFP_KERNEL);
 if (!o) return -ENOMEM;
 kref_init(&o->refs);
 mutex_init(&o->lock);
 init_completion(&o->parent_entered); init_completion(&o->child_entered);
 init_completion(&o->blocker_entered); init_completion(&o->parent_gate);
 init_completion(&o->child_gate); init_completion(&o->blocker_gate);
 INIT_WORK(&o->parent, parent_work); INIT_WORK(&o->child, child_work);
 INIT_WORK(&o->blocker, blocker_work);
 hrtimer_setup(&o->timer, wake_child, CLOCK_MONOTONIC, HRTIMER_MODE_REL_HARD);
 o->parent_queue = alloc_ordered_workqueue("px1-parent", 0);
 o->child_queue = alloc_ordered_workqueue("px1-child", 0);
 if (!o->parent_queue || !o->child_queue) {
  if (o->parent_queue) destroy_workqueue(o->parent_queue);
  if (o->child_queue) destroy_workqueue(o->child_queue);
  kfree(o); return -ENOMEM;
 }
 file->private_data = o; atomic_inc(&created); return 0;
}
static long control_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct object *o = file->private_data;
 struct file *victim;
 struct info i;
 unsigned slot;
 if (cmd == SETUP) {
  if (o->configured) return -EINVAL;
  if (copy_from_user(&o->req, (void __user *)arg, sizeof(o->req))) return -EFAULT;
  if (o->req.mode > 1 || o->req.parent_api > 1 || o->req.api > 1 ||
      (o->req.hold_ms != 3 && o->req.hold_ms != 20)) return -EINVAL;
  kref_get(&o->refs);
  o->victim = anon_inode_getfile("px1-retired", &victim_ops, o, O_RDONLY);
  if (IS_ERR(o->victim)) {
   int error = PTR_ERR(o->victim); o->victim = NULL;
   kref_put(&o->refs, free_object); return error;
  }
  atomic_inc(&files); o->configured = true;
  if (!o->req.mode) {
   kref_get(&o->refs); atomic_set(&o->blocker_owned, 1);
   queue_work(o->child_queue, &o->blocker);
   if (!wait_for_completion_timeout(&o->blocker_entered, msecs_to_jiffies(1000))) return -ETIMEDOUT;
  }
  return 0;
 }
 if (!o->configured) return -EINVAL;
 if (cmd == DROP) {
  mutex_lock(&o->lock); victim = o->victim; o->victim = NULL; mutex_unlock(&o->lock);
  if (!victim) return -EINVAL;
  o->data.drop_begin_ns = ktime_get_ns(); fput(victim);
  o->data.drop_end_ns = ktime_get_ns();
  o->data.drop_release_seen = READ_ONCE(o->data.released);
  o->data.drop_entries_seen = READ_ONCE(o->data.state[0].entries);
  return 0;
 }
 if (cmd == WAIT)
  return wait_for_completion_timeout(&o->parent_entered, msecs_to_jiffies(1000)) ? 0 : -ETIMEDOUT;
 if (cmd == INFO) {
  i = o->data; i.refs = refcount_read(&o->refs.refcount);
  for (slot = 0; slot < 2; slot++) {
   struct work_struct *w = slot ? &o->child : &o->parent;
   i.state[slot].active = atomic_read(&o->active[slot]);
   i.state[slot].owned = atomic_read(&o->owned[slot]);
   i.state[slot].pending = work_pending(w); i.state[slot].busy = work_busy(w);
   i.state[slot].callback_stored = w->func == (slot ? child_work : parent_work);
  }
  i.blocker_owned = atomic_read(&o->blocker_owned);
  i.blocker_active = atomic_read(&o->blocker_active);
  return copy_to_user((void __user *)arg, &i, sizeof(i)) ? -EFAULT : 0;
 }
 if (cmd == JOIN_PARENT) {
  if (!o->data.released || o->data.parent_joined) return -EINVAL;
  o->data.parent_join_begin_ns = ktime_get_ns(); complete(&o->parent_gate);
  if (o->req.parent_api) flush_workqueue(o->parent_queue);
  else o->data.parent_join_rc = flush_work(&o->parent);
  o->data.parent_join_end_ns = ktime_get_ns(); o->data.parent_joined = 1;
  atomic_inc(&joins[0]); return 0;
 }
 if (cmd == JOIN_CHILD) {
  if (!o->data.parent_joined || o->data.child_joined) return -EINVAL;
  o->data.child_join_begin_ns = ktime_get_ns();
  if (o->req.mode || !o->req.api)
   hrtimer_start(&o->timer, ms_to_ktime(o->req.hold_ms), HRTIMER_MODE_REL_HARD);
  o->data.child_join_rc = o->req.api ? cancel_work_sync(&o->child) : flush_work(&o->child);
  if (o->req.api && o->data.child_join_rc) put_work_ref(o, 1);
  complete_all(&o->blocker_gate); flush_work(&o->blocker); hrtimer_cancel(&o->timer);
  o->data.child_join_end_ns = ktime_get_ns(); o->data.child_joined = 1;
  atomic_inc(&joins[1]); return 0;
 }
 return -ENOTTY;
}
static int control_release(struct inode *inode, struct file *file)
{
 struct object *o = file->private_data;
 struct file *victim;
 mutex_lock(&o->lock); o->closing = true; victim = o->victim; o->victim = NULL; mutex_unlock(&o->lock);
 if (victim) __fput_sync(victim);
 complete_all(&o->parent_gate); complete_all(&o->child_gate); complete_all(&o->blocker_gate);
 /* Finish the producer before cancelling the child it might have queued. */
 if (cancel_work_sync(&o->parent)) put_work_ref(o, 0);
 if (cancel_work_sync(&o->child)) put_work_ref(o, 1);
 flush_work(&o->blocker); hrtimer_cancel(&o->timer);
 destroy_workqueue(o->parent_queue); destroy_workqueue(o->child_queue);
 kref_put(&o->refs, free_object); return 0;
}
static const struct file_operations control_ops = {
 .owner = THIS_MODULE, .open = control_open, .unlocked_ioctl = control_ioctl, .release = control_release,
};
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1descendant", .fops = &control_ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT created=%d freed=%d files=%d releases=%d parent_queued=%d child_queued=%d parent_entries=%d child_entries=%d parent_completed=%d child_completed=%d parent_acquired=%d child_acquired=%d parent_returned=%d child_returned=%d blocker_entries=%d blocker_completed=%d wakes=%d parent_joins=%d child_joins=%d live=%d\n",
  atomic_read(&created), atomic_read(&freed), atomic_read(&files), atomic_read(&releases),
  atomic_read(&queued[0]), atomic_read(&queued[1]), atomic_read(&entries[0]), atomic_read(&entries[1]),
  atomic_read(&completed[0]), atomic_read(&completed[1]), atomic_read(&acquired[0]), atomic_read(&acquired[1]),
  atomic_read(&returned[0]), atomic_read(&returned[1]), atomic_read(&blocker_entries), atomic_read(&blocker_completed),
  atomic_read(&wakes), atomic_read(&joins[0]), atomic_read(&joins[1]), atomic_read(&created)-atomic_read(&freed));
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Release-created work creates a descendant on a separate queue");
