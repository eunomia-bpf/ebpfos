// SPDX-License-Identifier: GPL-2.0
/* Native observer: no page reference or operations-table changes. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/page_ref.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/limits.h>
#define SNAP 0x821
#define START 0x822
#define FINISH 0x823
struct snapshot {
 s64 rfd, present, slots, bytes;
 s64 offset0, len0, flags0, refs0, match0;
 s64 offset1, len1, flags1, refs1, match1, same_page;
};
static DEFINE_MUTEX(control_lock);
static unsigned long original_page;
static unsigned calls, cases;
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct snapshot s;
 struct file *reader = NULL;
 struct pipe_inode_info *pipe = NULL;
 struct pipe_buffer *b;
 unsigned i;
 int error = 0;
 if (cmd != SNAP && cmd != START && cmd != FINISH) return -ENOTTY;
 if (copy_from_user(&s, (void __user *)arg, sizeof(s))) return -EFAULT;
 if (s.rfd < -1 || s.rfd > INT_MAX) return -EINVAL;
 if (s.rfd >= 0) {
  reader = fget(s.rfd);
  if (!reader) return -EBADF;
  /* Only real anonymous pipe read descriptors supplied by this client. */
  pipe = reader->private_data;
 }
 mutex_lock(&control_lock);
 if (pipe) mutex_lock(&pipe->mutex);
 s.present = !!pipe;
 s.slots = pipe ? pipe_buf_usage(pipe) : 0;
 s.bytes = s.offset0 = s.len0 = s.flags0 = s.refs0 = s.match0 = 0;
 s.offset1 = s.len1 = s.flags1 = s.refs1 = s.match1 = s.same_page = 0;
 if (cmd == START) {
  if (s.slots != 1) { error = -EINVAL; goto unlock; }
  /* Save an integer for comparisons; never dereference it or pin the page. */
  original_page = (unsigned long)pipe_buf(pipe, pipe->tail)->page;
 }
 for (i = 0; i < s.slots; i++) s.bytes += pipe_buf(pipe, pipe->tail+i)->len;
 if (s.slots) {
  b = pipe_buf(pipe, pipe->tail);
  s.offset0 = b->offset; s.len0 = b->len; s.flags0 = b->flags;
  s.refs0 = page_ref_count(b->page); s.match0 = (unsigned long)b->page == original_page;
 }
 if (s.slots > 1) {
  b = pipe_buf(pipe, pipe->tail+1);
  s.offset1 = b->offset; s.len1 = b->len; s.flags1 = b->flags;
  s.refs1 = page_ref_count(b->page); s.match1 = (unsigned long)b->page == original_page;
  s.same_page = b->page == pipe_buf(pipe, pipe->tail)->page;
 }
 calls++;
 if (cmd == FINISH) {
  if (s.slots) error = -EINVAL;
  else cases++;
 }
unlock:
 if (pipe) mutex_unlock(&pipe->mutex);
 mutex_unlock(&control_lock);
 if (reader) fput(reader);
 if (error) return error;
 if (copy_to_user((void __user *)arg, &s, sizeof(s))) return -EFAULT;
 return 0;
}
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1movedappend", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u calls=%u status=%s\n", cases, calls, cases == 48 && calls == 864 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Whole pipe-buffer moves preserve append permission on shared pages");
