// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: inspect the buffers behind real Linux pipe reads/writes. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/limits.h>
#define SNAP 0x7b1
#define FINISH 0x7b2
/* Same all-signed-64-bit diagnostic ABI in client.cpp. */
struct snapshot { s64 rfd, slots, bytes, len0, flags0, len1, flags1; };
static DEFINE_MUTEX(control_lock);
static unsigned snapshots, cases;
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct snapshot s;
 struct file *reader;
 struct pipe_inode_info *pipe;
 unsigned i;
 int error = 0;
 if (cmd != SNAP && cmd != FINISH) return -ENOTTY;
 if (copy_from_user(&s, (void __user *)arg, sizeof(s))) return -EFAULT;
 if (s.rfd < 0 || s.rfd > INT_MAX) return -EINVAL;
 reader = fget(s.rfd);
 if (!reader) return -EBADF;
 /* Only the actual pipe read endpoint supplied by the diagnostic client. */
 pipe = reader->private_data;
 mutex_lock(&control_lock); mutex_lock(&pipe->mutex);
 s.slots = pipe_buf_usage(pipe); s.bytes = 0;
 s.len0 = s.flags0 = s.len1 = s.flags1 = 0;
 for (i = 0; i < s.slots; i++) s.bytes += pipe_buf(pipe, pipe->tail+i)->len;
 if (s.slots) { s.len0 = pipe_buf(pipe, pipe->tail)->len; s.flags0 = pipe_buf(pipe, pipe->tail)->flags; }
 if (s.slots > 1) { s.len1 = pipe_buf(pipe, pipe->tail+1)->len; s.flags1 = pipe_buf(pipe, pipe->tail+1)->flags; }
 snapshots++;
 if (cmd == FINISH) { if (s.slots) error = -EINVAL; else cases++; }
 mutex_unlock(&pipe->mutex); mutex_unlock(&control_lock);
 fput(reader);
 if (copy_to_user((void __user *)arg, &s, sizeof(s))) return -EFAULT;
 return error;
}
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1pipemerge", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u snapshots=%u status=%s\n", cases, snapshots, cases == 96 && snapshots == 384 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Existing pipe buffers after a native packet mode change");
