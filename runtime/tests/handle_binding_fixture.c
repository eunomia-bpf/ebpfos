// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Control-plane observations only: no hooks, counters or wrappers on I/O. */
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/mm.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/ebpfos_operations.h>
#include "handle_binding_fixture.h"
#if IS_ENABLED(CONFIG_NET) && !defined(HANDLE_FILE_ONLY)
#define HANDLE_NETWORK
#include <linux/net.h>
#include <net/sock.h>
#include <net/net_namespace.h>
#endif

/* Scoped alternatives: read-only lower-file fsync and unsupported socket mmap.
 * These source-built Native bodies are staged exceptions, not Linux proofs. */
int handle_fsync(struct file *file, loff_t start, loff_t end, int datasync);
__visible noinline int handle_fsync(struct file *file, loff_t start, loff_t end, int datasync)
{ return 0; }
#ifdef HANDLE_NETWORK
int handle_mmap(struct file *file, struct socket *sock, struct vm_area_struct *vma);
__visible noinline int handle_mmap(struct file *file, struct socket *sock,
                                 struct vm_area_struct *vma)
{ return -ENODEV; }

/* A controlled owner for the exact shared-sock case. Normal Unix accept
 * creates a new connected sock; these two socket handles deliberately retain
 * the same Linux-allocated sock. No sk_socket back-pointer is assigned. */
static struct sock *shared_sock;
/* The anchor is freed by module exit. External handles pin socket ops;
 * making the anchor pin its own module would prevent that exit forever. */
static struct proto shared_protocol = {
 .name = "HANDLE shared", .obj_size = sizeof(struct sock),
};
static int shared_release(struct socket *socket)
{ sock_put(socket->sk); socket->sk = NULL; return 0; }
static int shared_getsockopt(struct socket *socket, int level, int option,
                             char __user *value, int __user *length)
{
 int result = socket->sk->sk_priority;
 if (copy_to_user(value, &result, sizeof(result)) || put_user(sizeof(result), length))
  return -EFAULT;
 return 0;
}
static int shared_mmap(struct file *file, struct socket *socket, struct vm_area_struct *vma)
{ return -ENODEV; }
static const struct proto_ops handle_shared_socket_ops = {
 .family = AF_MAX - 1, .owner = THIS_MODULE, .release = shared_release,
 .getsockopt = shared_getsockopt, .mmap = shared_mmap,
};
static int shared_create(struct net *net, struct socket *socket, int protocol, int kern)
{
 sock_hold(shared_sock);
 socket->sk = shared_sock;
 socket->ops = &handle_shared_socket_ops;
 return 0;
}
static const struct net_proto_family shared_family = {
 .family = AF_MAX - 1, .owner = THIS_MODULE, .create = shared_create,
};
#endif

static long snapshot(struct file *control, unsigned int cmd, unsigned long arg)
{
 struct handle_snapshot view;
 struct file *file;
 if (cmd != HANDLE_SNAPSHOT) return -ENOTTY;
 if (copy_from_user(&view, (void __user *)arg, sizeof(view))) return -EFAULT;
 file = fget(view.fd);
 if (!file) return -EBADF;
 view.handle = (unsigned long)file;
 view.inode = (unsigned long)file_inode(file);
 view.data_inode = (unsigned long)d_real_inode(file_dentry(file));
 view.file_selected = file->f_op->fsync == handle_fsync;
 view.operations_table = (unsigned long)file->f_op;
 view.splice_read = (unsigned long)file->f_op->splice_read;
 view.bound_operations = file->ebpfos_operations ? ebpfos_operations_bound(file->ebpfos_operations) : 0;
 view.sock = 0;
 view.socket_selected = 0;
#ifdef HANDLE_NETWORK
 struct socket *sock = sock_from_file(file);
 view.sock = sock ? (unsigned long)sock->sk : 0;
 view.socket_selected = sock && sock->ops->mmap == handle_mmap;
#endif
 fput(file);
 return copy_to_user((void __user *)arg, &view, sizeof(view)) ? -EFAULT : 0;
}
static const struct file_operations controls = {
 .owner = THIS_MODULE, .unlocked_ioctl = snapshot,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "handle-binding", .fops = &controls,
};
static int __init start(void)
{
#ifdef HANDLE_NETWORK
 int error = proto_register(&shared_protocol, 0);
 if (error) return error;
 shared_sock = sk_alloc(&init_net, AF_MAX - 1, GFP_KERNEL, &shared_protocol, 1);
 if (!shared_sock) { error = -ENOMEM; goto unregister; }
 sock_init_data(NULL, shared_sock);
 shared_sock->sk_priority = 37;
 error = sock_register(&shared_family);
 if (error) goto put;
 error = misc_register(&device);
 if (!error) return 0;
 sock_unregister(AF_MAX - 1);
put:
 sock_put(shared_sock);
unregister:
 proto_unregister(&shared_protocol);
 return error;
#else
 return misc_register(&device);
#endif
}
static void __exit finish(void)
{
 misc_deregister(&device);
#ifdef HANDLE_NETWORK
 sock_unregister(AF_MAX - 1);
 sock_put(shared_sock);
 proto_unregister(&shared_protocol);
#endif
}
module_init(start); module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("L7 handle selection and shared socket owner controls");
