// SPDX-License-Identifier: GPL-2.0
/* Observe native pipe rollback; no page pins, buffer edits or method changes. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/page_ref.h>
#include <linux/sched/user.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/limits.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#define SNAP 0x851
#define START 0x852
#define BIND 0x853
#define FINISH 0x854
#define GRACE 0x855
struct snapshot {
 s64 rfd, ring_size, max_usage, nr_accounted, user_accounted, head, tail, slots, bytes, ring_changed, ops_in_ring;
 s64 offset0, len0, flags0, refs0, id0, ops0_retained, offset1, len1, flags1, refs1, id1, ops1_retained;
 s64 cached, cache0_id, cache0_refs, cache1_id, cache1_refs;
 s64 grace_begin_ns, grace_end_ns;
};
static DEFINE_MUTEX(control_lock);
static unsigned long original_pages[4], original_ops[2], previous_ring;
static unsigned calls, cases, graces, ring_changes;
static s64 page_id(struct page *page)
{
 unsigned i;
 if (!page) return 0;
 for (i = 0; i < ARRAY_SIZE(original_pages); i++)
  if ((unsigned long)page == original_pages[i]) return i+1;
 return 0;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct snapshot s;
 struct file *reader;
 struct pipe_inode_info *pipe;
 struct pipe_buffer *b;
 unsigned i;
 int error = 0;
 if (cmd != SNAP && cmd != START && cmd != BIND && cmd != FINISH && cmd != GRACE) return -ENOTTY;
 if (copy_from_user(&s, (void __user *)arg, sizeof(s))) return -EFAULT;
 if (s.rfd < 0 || s.rfd > INT_MAX) return -EINVAL;
 reader = fget(s.rfd);
 if (!reader) return -EBADF;
 /* Only the client's actual ordinary pipe read descriptor is supplied. */
 pipe = reader->private_data;
 s.grace_begin_ns = s.grace_end_ns = 0;
 if (cmd == GRACE) {
  s.grace_begin_ns = ktime_get_ns();
  synchronize_rcu();
  s.grace_end_ns = ktime_get_ns();
 }
 mutex_lock(&control_lock);
 mutex_lock(&pipe->mutex);
 s.slots = pipe_buf_usage(pipe);
 if (cmd == START) {
  if (s.slots != 1 && s.slots != 2) { error = -EINVAL; goto unlock; }
  /* Saved integers are compared only; never dereferenced or page-pinned. */
  original_pages[0] = (unsigned long)pipe_buf(pipe, pipe->tail)->page;
  original_pages[1] = s.slots == 2 ? (unsigned long)pipe_buf(pipe, pipe->tail+1)->page : 0;
  original_pages[2] = original_pages[3] = 0;
  original_ops[0] = original_ops[1] = 0;
  previous_ring = (unsigned long)pipe->bufs;
 }
 if (cmd == BIND) {
  if (s.slots != 2) { error = -EINVAL; goto unlock; }
  for (i = 0; i < 2; i++) {
   b = pipe_buf(pipe, pipe->tail+i);
   original_pages[i+2] = (unsigned long)b->page;
   original_ops[i] = (unsigned long)b->ops;
  }
 }
 s.ring_size = pipe->ring_size; s.max_usage = pipe->max_usage; s.nr_accounted = pipe->nr_accounted;
 s.user_accounted = atomic_long_read(&pipe->user->pipe_bufs);
 s.head = pipe->head; s.tail = pipe->tail;
 s.ring_changed = (unsigned long)pipe->bufs != previous_ring;
 previous_ring = (unsigned long)pipe->bufs;
 s.bytes = s.ops_in_ring = 0;
 s.offset0 = s.len0 = s.flags0 = s.refs0 = s.id0 = s.ops0_retained = 0;
 s.offset1 = s.len1 = s.flags1 = s.refs1 = s.id1 = s.ops1_retained = 0;
 s.cached = s.cache0_id = s.cache0_refs = s.cache1_id = s.cache1_refs = 0;
 for (i = 0; i < pipe->ring_size; i++) s.ops_in_ring += !!pipe->bufs[i].ops;
 for (i = 0; i < s.slots; i++) s.bytes += pipe_buf(pipe, pipe->tail+i)->len;
 if (s.slots) {
  b = pipe_buf(pipe, pipe->tail);
  s.offset0 = b->offset; s.len0 = b->len; s.flags0 = b->flags;
  s.refs0 = page_ref_count(b->page); s.id0 = page_id(b->page);
  s.ops0_retained = (unsigned long)b->ops == original_ops[0];
 }
 if (s.slots > 1) {
  b = pipe_buf(pipe, pipe->tail+1);
  s.offset1 = b->offset; s.len1 = b->len; s.flags1 = b->flags;
  s.refs1 = page_ref_count(b->page); s.id1 = page_id(b->page);
  s.ops1_retained = (unsigned long)b->ops == original_ops[1];
 }
 for (i = 0; i < ARRAY_SIZE(pipe->tmp_page); i++) {
  struct page *page = pipe->tmp_page[i];
  if (!page) continue;
  s.cached++;
  if (i == 0) { s.cache0_id = page_id(page); s.cache0_refs = page_ref_count(page); }
  else { s.cache1_id = page_id(page); s.cache1_refs = page_ref_count(page); }
 }
 calls++; ring_changes += s.ring_changed;
 if (cmd == GRACE) graces++;
 if (cmd == FINISH) {
  if (s.slots) error = -EINVAL;
  else cases++;
 }
unlock:
 mutex_unlock(&pipe->mutex);
 mutex_unlock(&control_lock);
 fput(reader);
 if (error) return error;
 if (copy_to_user((void __user *)arg, &s, sizeof(s))) return -EFAULT;
 return 0;
}
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1shrink", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u calls=%u graces=%u ring_changes=%u status=%s\n", cases, calls, graces, ring_changes,
  cases == 48 && calls == 384 && graces == 48 && ring_changes == 24 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Occupied pipe shrink rejection preserves ring, methods, accounting and cached pages");
