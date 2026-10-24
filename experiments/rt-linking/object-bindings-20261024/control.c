// SPDX-License-Identifier: GPL-2.0-only
/* Test transport only. Binding uses function_views and the normal VFS. */
#include <linux/atomic.h>
#include <linux/capability.h>
#include <linux/btf.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <linux/uio.h>
#include <linux/workqueue.h>
#include <linux/ebpfos_file_view.h>
#include "function_views.h"
#include "object_control.h"

static atomic64_t calls[2];
static ssize_t read_version(struct kiocb *iocb, struct iov_iter *iter, unsigned version)
{
 size_t bytes = min_t(size_t, iov_iter_count(iter), version ? 1024 : 512);
 atomic64_inc(&calls[0]);
 return iov_iter_zero(bytes, iter);
}
ssize_t rt_zero_read_iter_a(struct kiocb *iocb, struct iov_iter *iter)
{ return read_version(iocb, iter, 0); }
ssize_t rt_zero_read_iter_b(struct kiocb *iocb, struct iov_iter *iter)
{ return read_version(iocb, iter, 1); }
/* Standalone changed-source native bodies: no private copy of read_zero or
 * iov_iter_zero. The global-entry experiment changes read, not read_iter. */
ssize_t rt_zero_global_a(struct file *file, char __user *buf, size_t count, loff_t *ppos)
{ return clear_user(buf, count) ? -EFAULT : count; }
ssize_t rt_zero_global_b(struct file *file, char __user *buf, size_t count, loff_t *ppos)
{
 size_t i;
 for (i = 0; i < count; ++i) if (put_user((char)0x5a, buf + i)) return -EFAULT;
 return count;
}

static u32 function_id(const char *name)
{
 struct btf *native = bpf_get_btf_vmlinux();
 s32 id;
 if (IS_ERR_OR_NULL(native)) return 0;
 id = btf_find_by_name_kind(native, name, BTF_KIND_FUNC);
 return id < 0 ? 0 : id;
}

struct read_work {
 struct work_struct work;
 struct file *file;
 u64 bytes, has_mm, bad;
};
static void read_worker(struct work_struct *work)
{
 struct read_work *test = container_of(work, struct read_work, work);
 char buffer[4096];
 struct kvec vector = { .iov_base = buffer, .iov_len = sizeof(buffer) };
 struct iov_iter iter;
 loff_t pos = 0;
 ssize_t result;
 memset(buffer, 0xa5, sizeof(buffer));
 iov_iter_kvec(&iter, ITER_DEST, &vector, 1, sizeof(buffer));
 result = vfs_iter_read(test->file, &iter, &pos, 0);
 test->bytes = result;
 test->has_mm = !!current->mm;
 test->bad = result < 0 || memchr_inv(buffer, 0, max_t(ssize_t, result, 0)) != NULL;
 fput(test->file);
}
struct ebpfos_native_function_link { u32 native_function, first_function, second_function; };
extern int bpf_ebpfos_function_entries_open_native(const struct ebpfos_native_function_link *, u32);
extern int bpf_ebpfos_function_entries_switch(u32, u32, u32);
static long object_control(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct object_request r;
 int result = 0;
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (copy_from_user(&r, (void __user *)arg, sizeof(r))) return -EFAULT;
 switch (cmd) {
 case OV_CREATE: {
  struct ebpfos_function_view_native_source source = {
   .native_function = function_id("read_iter_zero"),
   .replacement = function_id(r.version ? "rt_zero_read_iter_b" : "rt_zero_read_iter_a"),
  };
  if (r.version > 1) return -EINVAL;
  result = ebpfos_function_view_open_native(&source, 1, r.generation);
  if (result >= 0) { r.descriptor = result;result = 0; }
  r.view_bytes = struct_size((struct ebpfos_function_view *)NULL, members, 1);
  r.operations_bytes = sizeof(struct file_operations) + 2 * sizeof(void *);
  r.native_id = source.native_function;r.target_id = source.replacement;
  break;
 }
 case OV_SELECT: result = ebpfos_object_view_select((int)r.descriptor);break;
 case OV_ASYNC: {
  struct read_work test;
  test.file = fget(r.descriptor);
  if (!test.file) return -EBADF;
  INIT_WORK(&test.work, read_worker);
  queue_work(system_unbound_wq, &test.work);flush_work(&test.work);
  r.bytes = test.bytes;r.has_mm = test.has_mm;r.result = test.bad;
  break;
 }
 case OV_STATS:
  r.calls[0] = atomic64_read(&calls[0]);r.calls[1] = atomic64_read(&calls[1]);break;
 case OV_GLOBAL_OPEN: {
  struct ebpfos_native_function_link link = {
   function_id("read_zero"), function_id("rt_zero_global_a"), function_id("rt_zero_global_b"),
  };
  result = bpf_ebpfos_function_entries_open_native(&link, sizeof(link));
  if (result >= 0) { r.descriptor = result;result = 0; }
  break;
 }
 case OV_GLOBAL_SWITCH:
  result = bpf_ebpfos_function_entries_switch(r.descriptor, r.version, r.generation);break;
 default: return -ENOTTY;
 }
 if (result < 0) return result;
 return copy_to_user((void __user *)arg, &r, sizeof(r)) ? -EFAULT : 0;
}
static const struct file_operations object_operations = {
 .owner = THIS_MODULE, .unlocked_ioctl = object_control, .llseek = noop_llseek,
};
static struct miscdevice object_device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "object-view-test", .fops = &object_operations, .mode = 0600,
};
static int __init object_test_init(void) { return misc_register(&object_device); }
late_initcall(object_test_init);
