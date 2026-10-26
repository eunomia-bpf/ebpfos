// SPDX-License-Identifier: GPL-2.0-only
/* Observation only: hold a real socket file through workqueue callbacks. */
#include <linux/module.h>
#include <linux/capability.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/net.h>
#include <linux/fdtable.h>
#include <linux/uaccess.h>
#include <linux/workqueue.h>
#include <net/net_namespace.h>
#include "control.h"

struct observe_work {
 struct work_struct work;
 struct file *file;
 struct rt_socket_observation result;
};
static void observe(struct work_struct *work)
{
 struct observe_work *request = container_of(work, struct observe_work, work);
 struct socket *socket = sock_from_file(request->file);
 unsigned int i;
 request->result.has_mm = !!current->mm;
 if (!socket) {request->result.errors = 1;return;}
 request->result.object = (unsigned long)socket;
 request->result.method = (unsigned long)READ_ONCE(socket->ops)->mmap;
 for (i = 0; i < 64; ++i) {
  request->result.result = READ_ONCE(socket->ops)->mmap(request->file, socket, NULL);
  request->result.errors += request->result.result != -request->result.expected;
  ++request->result.calls;
 }
}
static long control(struct file *file, unsigned int command, unsigned long argument)
{
 struct observe_work request = {};
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (copy_from_user(&request.result, (void __user *)argument, sizeof(request.result))) return -EFAULT;
 if (command == RT_SOCKET_KERNEL_CREATE) {
  struct socket *socket;
  int error = sock_create_kern(&init_net, AF_UNIX, SOCK_STREAM, 0, &socket);
  if (error) return error;
  request.result.result = socket->ops->mmap(NULL, socket, NULL);
  request.result.method = (unsigned long)socket->ops->mmap;
  sock_release(socket);
  goto output;
 }
 if (command != RT_SOCKET_OBSERVE && command != RT_SOCKET_KERNEL_ACCEPT) return -ENOTTY;
 request.file = fget(request.result.descriptor);
 if (!request.file) return -EBADF;
 if (command == RT_SOCKET_KERNEL_ACCEPT) {
  struct socket *next, *listener = sock_from_file(request.file);
  struct file *accepted;
  int fd, error;
  if (!listener) {fput(request.file);return -ENOTSOCK;}
  fd = get_unused_fd_flags(O_CLOEXEC);
  if (fd < 0) {fput(request.file);return fd;}
  error = kernel_accept(listener, &next, 0);
  fput(request.file);
  if (error) {put_unused_fd(fd);return error;}
  accepted = sock_alloc_file(next, O_CLOEXEC, NULL);
  if (IS_ERR(accepted)) {put_unused_fd(fd);return PTR_ERR(accepted);}
  fd_install(fd, accepted);request.result.descriptor = fd;
  goto output;
 }
 INIT_WORK(&request.work, observe);
 queue_work(system_unbound_wq, &request.work);flush_work(&request.work);
 fput(request.file);
output:
 if (copy_to_user((void __user *)argument, &request.result, sizeof(request.result))) return -EFAULT;
 return 0;
}
static const struct file_operations operations = {.owner = THIS_MODULE, .unlocked_ioctl = control};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "rt-socket-observe", .fops = &operations};
static int __init start(void) {return misc_register(&device);}
static void __exit stop(void) {misc_deregister(&device);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
