// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <linux/sched.h>
#include <linux/mutex.h>

/* Deliberately different private layouts and queue algorithms. */
struct ring { u32 magic; struct mutex lock; unsigned int start, count; char data[4096]; };
struct linear { char data[4096]; unsigned int count; struct mutex lock; u32 magic; };
static atomic64_t a_calls, b_calls, bad, live;
static const struct file_operations ring_ops, linear_ops;

static ssize_t ring_write(struct file *file, const char __user *src, size_t len, loff_t *pos)
{
 struct ring *o = file->private_data;
 char tmp[256]; unsigned int i, take = min_t(size_t, len, sizeof(tmp));
 if (o->magic != 0xaabb0011) { atomic64_inc(&bad); return -EINVAL; }
 if (copy_from_user(tmp, src, take)) return -EFAULT;
 mutex_lock(&o->lock);
 if (4096-o->count < take) { mutex_unlock(&o->lock); return -EAGAIN; }
 for (i = 0; i < take; ++i) o->data[(o->start+o->count+i)%4096] = tmp[i];
 o->count += take;
 mutex_unlock(&o->lock);
 atomic64_inc(&a_calls);
 return take;
}
static ssize_t ring_read(struct file *file, char __user *dst, size_t len, loff_t *pos)
{
 struct ring *o = file->private_data;
 char tmp[256]; unsigned int i, take;
 if (o->magic != 0xaabb0011) { atomic64_inc(&bad); return -EINVAL; }
 mutex_lock(&o->lock);
 take = min_t(size_t, min_t(size_t, len, sizeof(tmp)), o->count);
 if (!take && len) { mutex_unlock(&o->lock); return -EAGAIN; }
 for (i = 0; i < take; ++i) tmp[i] = o->data[(o->start+i)%4096];
 if (copy_to_user(dst, tmp, take)) { mutex_unlock(&o->lock); return -EFAULT; }
 o->start = (o->start+take)%4096; o->count -= take;
 mutex_unlock(&o->lock);
 atomic64_inc(&a_calls);
 return take;
}
static ssize_t linear_write(struct file *file, const char __user *src, size_t len, loff_t *pos)
{
 struct linear *o = file->private_data;
 char tmp[256]; unsigned int take = min_t(size_t, len, sizeof(tmp));
 if (o->magic != 0xaabb0022) { atomic64_inc(&bad); return -EINVAL; }
 if (copy_from_user(tmp, src, take)) return -EFAULT;
 mutex_lock(&o->lock);
 if (4096-o->count < take) { mutex_unlock(&o->lock); return -EAGAIN; }
 memcpy(o->data+o->count, tmp, take); o->count += take;
 mutex_unlock(&o->lock);
 atomic64_inc(&b_calls);
 return take;
}
static ssize_t linear_read(struct file *file, char __user *dst, size_t len, loff_t *pos)
{
 struct linear *o = file->private_data;
 unsigned int take;
 if (o->magic != 0xaabb0022) { atomic64_inc(&bad); return -EINVAL; }
 mutex_lock(&o->lock);
 take = min_t(size_t, min_t(size_t, len, 256), o->count);
 if (!take && len) { mutex_unlock(&o->lock); return -EAGAIN; }
 if (copy_to_user(dst, o->data, take)) { mutex_unlock(&o->lock); return -EFAULT; }
 o->count -= take; memmove(o->data, o->data+take, o->count);
 mutex_unlock(&o->lock);
 atomic64_inc(&b_calls);
 return take;
}
static int release(struct inode *inode, struct file *file)
{
 kfree(file->private_data); atomic64_dec(&live); return 0;
}
static long ring_view(struct file *f, unsigned int cmd, unsigned long arg) { return 1; }
static long linear_view(struct file *f, unsigned int cmd, unsigned long arg) { return 2; }
static const struct file_operations ring_ops = {
 .owner = THIS_MODULE, .read = ring_read, .write = ring_write, .release = release,
 .unlocked_ioctl = ring_view,
};
static const struct file_operations linear_ops = {
 .owner = THIS_MODULE, .read = linear_read, .write = linear_write, .release = release,
 .unlocked_ioctl = linear_view,
};
static int open_pipe(struct inode *inode, struct file *file)
{
 if (!strcmp(current->comm, "px1-a")) {
  const struct file_operations *ops;
  struct ring *o = kzalloc(sizeof(*o), GFP_KERNEL);
  if (!o) return -ENOMEM;
  ops = fops_get(&ring_ops);
  if (!ops) { kfree(o); return -ENODEV; }
  o->magic = 0xaabb0011; mutex_init(&o->lock); file->private_data = o;
  replace_fops(file, ops);
 } else {
  const struct file_operations *ops;
  struct linear *o = kzalloc(sizeof(*o), GFP_KERNEL);
  if (!o) return -ENOMEM;
  ops = fops_get(&linear_ops);
  if (!ops) { kfree(o); return -ENODEV; }
  o->magic = 0xaabb0022; mutex_init(&o->lock); file->private_data = o;
  replace_fops(file, ops);
 }
 atomic64_inc(&live);
 return nonseekable_open(inode, file);
}
static const struct file_operations create_ops = { .owner = THIS_MODULE, .open = open_pipe };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1pipe", .fops = &create_ops };
static int __init start(void) { return misc_register(&device); }
static void __exit finish(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT ring_ops=%lld linear_ops=%lld wrong_layout=%lld live_objects=%lld ring_size=%zu linear_size=%zu\n",
  atomic64_read(&a_calls), atomic64_read(&b_calls), atomic64_read(&bad), atomic64_read(&live),
  sizeof(struct ring), sizeof(struct linear));
}
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("PX1 native object-bound pipe implementation diagnostic");
