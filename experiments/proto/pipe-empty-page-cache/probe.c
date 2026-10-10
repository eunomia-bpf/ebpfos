// SPDX-License-Identifier: GPL-2.0
/* Observe real queued/cached anonymous pages without extra page references. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/page_ref.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/limits.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#define SNAP 0x831
#define START 0x832
#define FINISH 0x833
#define GRACE 0x834
struct snapshot {
 s64 rfd, slots, bytes, offset, len, flags, refs, original, ops;
 s64 cached, cache0_original, cache0_refs, cache1_original, cache1_refs;
 s64 grace_begin_ns, grace_end_ns;
};
static DEFINE_MUTEX(control_lock);
static unsigned long original_page;
static unsigned calls, cases, graces;
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct snapshot s;
 struct file *reader;
 struct pipe_inode_info *pipe;
 struct pipe_buffer *b;
 unsigned i;
 int error = 0;
 if (cmd != SNAP && cmd != START && cmd != FINISH && cmd != GRACE) return -ENOTTY;
 if (copy_from_user(&s, (void __user *)arg, sizeof(s))) return -EFAULT;
 if (s.rfd < 0 || s.rfd > INT_MAX) return -EINVAL;
 reader = fget(s.rfd);
 if (!reader) return -EBADF;
 /* The client supplies only its actual anonymous pipe read descriptors. */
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
 s.bytes = s.offset = s.len = s.flags = s.refs = s.original = s.ops = 0;
 s.cached = s.cache0_original = s.cache0_refs = s.cache1_original = s.cache1_refs = 0;
 if (cmd == START) {
  if (s.slots != 1) { error = -EINVAL; goto unlock; }
  /* Save only an integer; never dereference or retain a page reference. */
  original_page = (unsigned long)pipe_buf(pipe, pipe->tail)->page;
 }
 for (i = 0; i < s.slots; i++) s.bytes += pipe_buf(pipe, pipe->tail+i)->len;
 if (s.slots) {
  b = pipe_buf(pipe, pipe->tail);
  s.offset = b->offset; s.len = b->len; s.flags = b->flags;
  s.refs = page_ref_count(b->page); s.original = (unsigned long)b->page == original_page;
  s.ops = !!b->ops;
 }
 for (i = 0; i < ARRAY_SIZE(pipe->tmp_page); i++) {
  struct page *page = pipe->tmp_page[i];
  if (!page) continue;
  s.cached++;
  if (i == 0) {
   s.cache0_original = (unsigned long)page == original_page;
   s.cache0_refs = page_ref_count(page);
  } else {
   s.cache1_original = (unsigned long)page == original_page;
   s.cache1_refs = page_ref_count(page);
  }
 }
 calls++;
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
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1pipecache", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u calls=%u graces=%u status=%s\n", cases, calls, graces,
  cases == 72 && calls == 1296 && graces == 72 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Empty pipes retain private released pages for reuse");
