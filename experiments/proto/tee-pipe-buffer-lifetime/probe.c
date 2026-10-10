// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: tee page references outlive the original pipe and file. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/pagemap.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/limits.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#define CAPTURE 0x7d1
#define SNAP 0x7d2
#define GRACE 0x7d3
#define FINISH 0x7d4
/* Same all-signed-64-bit diagnostic ABI in client.cpp. */
struct snapshot {
 s64 rfd, slots, bytes, offset, len, flags, refs, mapping, confirm, release;
 s64 saved_page_match, saved_ops_match, observed_ns, grace_begin_ns, grace_end_ns, grace_ns;
};
static DEFINE_MUTEX(control_lock);
/* Address observations only: no page/file reference or callable pointer retained. */
static unsigned long saved_page, saved_ops;
static unsigned snapshots, cases;
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct snapshot s;
 struct file *reader;
 struct pipe_inode_info *pipe;
 struct pipe_buffer *b;
 unsigned i;
 int error = 0;
 if (cmd < CAPTURE || cmd > FINISH) return -ENOTTY;
 if (copy_from_user(&s, (void __user *)arg, sizeof(s))) return -EFAULT;
 if (s.rfd < 0 || s.rfd > INT_MAX) return -EINVAL;
 reader = fget(s.rfd); if (!reader) return -EBADF;
 pipe = reader->private_data;
 mutex_lock(&control_lock);
 s.grace_begin_ns = s.grace_end_ns = s.grace_ns = 0;
 if (cmd == GRACE) {
  s.grace_begin_ns = ktime_get_ns(); synchronize_rcu();
  s.grace_end_ns = ktime_get_ns(); s.grace_ns = s.grace_end_ns-s.grace_begin_ns;
 }
 mutex_lock(&pipe->mutex);
 s.slots = pipe_buf_usage(pipe); s.bytes = 0;
 s.offset = s.len = s.flags = s.refs = s.mapping = s.confirm = s.release = 0;
 s.saved_page_match = s.saved_ops_match = -1;
 for (i = 0; i < s.slots; i++) s.bytes += pipe_buf(pipe, pipe->tail+i)->len;
 if (s.slots) {
  b = pipe_buf(pipe, pipe->tail);
  if (cmd == CAPTURE) { saved_page = (unsigned long)b->page; saved_ops = (unsigned long)b->ops; }
  s.offset = b->offset; s.len = b->len; s.flags = b->flags;
  s.refs = page_ref_count(b->page); s.mapping = !!folio_mapping(page_folio(b->page));
  s.confirm = !!b->ops->confirm; s.release = !!b->ops->release;
  s.saved_page_match = (unsigned long)b->page == saved_page;
  s.saved_ops_match = (unsigned long)b->ops == saved_ops;
 }
 snapshots++;
 if (cmd == FINISH) {
  if (s.slots) error = -EINVAL; else cases++;
  saved_page = saved_ops = 0;
 }
 s.observed_ns = ktime_get_ns();
 mutex_unlock(&pipe->mutex); mutex_unlock(&control_lock);
 fput(reader);
 if (copy_to_user((void __user *)arg, &s, sizeof(s))) return -EFAULT;
 return error;
}
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1pipetee", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u snapshots=%u status=%s\n", cases, snapshots, cases == 96 && snapshots == 864 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Duplicated pipe pages and stored operations after original owner close and RCU");
