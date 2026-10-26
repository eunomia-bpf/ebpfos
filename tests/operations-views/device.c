// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic transport: real inode/socket allocation, artificial native
 * methods. Scheduler tables are prepared but never installed in a task. */
#include <linux/btf.h>
#include <linux/capability.h>
#include <linux/ebpfos_operations.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/fdtable.h>
#include <linux/miscdevice.h>
#include <linux/net.h>
#include <linux/slab.h>
#include <linux/shmem_fs.h>
#include <linux/uaccess.h>
#include <linux/workqueue.h>
#include "../sched/sched.h"
#include "function_views.h"
#include "control.h"
extern int bpf_ebpfos_object_view_revoke(u32 descriptor);

#include "versions.c"
static atomic_t scheduler_calls = ATOMIC_INIT(0);
void rt_ops_sched_old(struct rq *rq) {atomic_add(1, &scheduler_calls);}
void rt_ops_sched_new(struct rq *rq) {atomic_add(43, &scheduler_calls);}
static int release_socket(struct socket *socket) {return 0;}
static const struct inode_operations inode_table = {.listxattr = rt_ops_inode_old};
static const struct proto_ops socket_table = {
 .family = AF_UNIX, .release = release_socket, .listen = rt_ops_socket_old,
};
static const struct sched_class scheduler_table = {
 .yield_task = rt_ops_sched_old,
#ifdef CONFIG_UCLAMP_TASK
 .uclamp_enabled = 1,
#endif
};
struct test_object {
 struct ebpfos_operations *operations;
 struct inode *inode;
 struct file *inode_file;
 struct socket *socket;
 const struct sched_class *scheduler;
 struct work_struct work;
 u32 kind;
 u64 value, worker_has_mm;
};
static void drop_object(struct test_object *object)
{
 if (!object) return;
 if (object->inode_file) __fput_sync(object->inode_file);
 if (object->socket) sock_release(object->socket);
 ebpfos_operations_put(object->operations);
 kfree(object);
}
static void call_object(struct work_struct *work)
{
 struct test_object *object = container_of(work, struct test_object, work);
 object->worker_has_mm = !!current->mm;
 switch (object->kind) {
 case 0: object->value = object->inode->i_op->listxattr(NULL, NULL, 0);break;
 case 1: object->value = object->socket->ops->listen(object->socket, 0);break;
 case 2:
  atomic_set(&scheduler_calls, 0);
  object->scheduler->yield_task(NULL);
  object->value = atomic_read(&scheduler_calls);break;
 }
}
static int release_object(struct inode *inode, struct file *file)
{drop_object(file->private_data);return 0;}
static int open_object(struct inode *inode, struct file *file)
{file->private_data = NULL;return 0;}
static u32 btf_id(const char *name, u32 kind)
{
 s32 id = btf_find_by_name_kind(bpf_get_btf_vmlinux(), name, kind);
 return id > 0 ? id : 0;
}
/* Kernel-only creation binds a private object, with no task selection on its
 * callback path. Each open control descriptor owns one diagnostic object. */
static long control(struct file *file, unsigned int command, unsigned long arg)
{
 static const char *const old_names[] = {
  "rt_ops_inode_old", "rt_ops_socket_old", "rt_ops_sched_old",
 };
 static const char *const new_names[] = {
  "rt_ops_inode_new", "rt_ops_socket_new", "rt_ops_sched_new",
 };
 static const char *const types[] = {"inode_operations", "proto_ops", "sched_class"};
 const void *tables[] = {&inode_table, &socket_table, &scheduler_table};
 const size_t sizes[] = {sizeof(inode_table), sizeof(socket_table), sizeof(scheduler_table)};
 struct rt_operations_request request;
 struct test_object *object = file->private_data;
 int error = 0;
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (copy_from_user(&request, (void __user *)arg, sizeof(request))) return -EFAULT;
 switch (command) {
 case RT_OP_PREPARE: {
  struct ebpfos_function_view_native_source source;
  struct ebpfos_operations *operations;
  int descriptor;
  if (object || request.kind > 2 || request.variant > 1) return -EINVAL;
  source.native_function = btf_id(old_names[request.kind], BTF_KIND_FUNC);
  source.replacement = btf_id(request.variant ? new_names[request.kind] : old_names[request.kind], BTF_KIND_FUNC);
  descriptor = ebpfos_function_view_open_native(&source, 1, request.generation);
  if (descriptor < 0) return descriptor;
  operations = ebpfos_operations_prepare(descriptor, tables[request.kind],
    btf_id(types[request.kind], BTF_KIND_STRUCT), sizes[request.kind] + request.wrong_size);
  if (IS_ERR(operations)) {close_fd(descriptor);return PTR_ERR(operations);}
  object = kzalloc(sizeof(*object), GFP_KERNEL);
  if (!object) {ebpfos_operations_put(operations);close_fd(descriptor);return -ENOMEM;}
  object->operations = operations;
  object->kind = request.kind;
  request.descriptor = descriptor;
  request.bound = ebpfos_operations_bound(operations);
  request.original = (unsigned long)tables[request.kind];
  request.selected = (unsigned long)ebpfos_operations_table(operations);
  request.preserved = 1;
  switch (request.kind) {
  case 0:
   object->inode_file = shmem_file_setup("rt-operations", 0, EMPTY_VMA_FLAGS);
   if (IS_ERR(object->inode_file)) {
    error = PTR_ERR(object->inode_file);object->inode_file = NULL;break;
   }
   object->inode = file_inode(object->inode_file);
   object->inode->i_op = ebpfos_operations_table(operations);break;
  case 1:
   object->socket = sock_alloc();
   if (!object->socket) {error = -ENOMEM;break;}
   object->socket->ops = ebpfos_operations_table(operations);
   request.preserved = object->socket->ops->family == socket_table.family &&
     object->socket->ops->release == release_socket;break;
  case 2:
   object->scheduler = ebpfos_operations_table(operations);
   /* The production scheduler's identity and ordering stay untouched. */
   request.preserved = object->scheduler->pick_task == scheduler_table.pick_task;
   break;
  }
  if (error) {drop_object(object);close_fd(descriptor);return error;}
  INIT_WORK(&object->work, call_object);
  file->private_data = object;
  break;
 }
 case RT_OP_CALL:
  if (!object) return -ENOENT;
  queue_work(system_unbound_wq, &object->work);flush_work(&object->work);
  request.value = object->value;request.worker_has_mm = object->worker_has_mm;break;
 case RT_OP_DROP:
  file->private_data = NULL;drop_object(object);break;
 case RT_OP_REVOKE:
  error = bpf_ebpfos_object_view_revoke(request.descriptor);
  if (error) return error;
  break;
 case RT_OP_SELECTED:
  request.generation = current->ebpfos_object_view ?
    ebpfos_function_view_data(current->ebpfos_object_view)->generation : 0;
  break;
 default: return -ENOTTY;
 }
 if (copy_to_user((void __user *)arg, &request, sizeof(request))) return -EFAULT;
 return 0;
}
static const struct file_operations control_ops = {
 .open = open_object, .unlocked_ioctl = control, .release = release_object, .llseek = noop_llseek,
};
static struct miscdevice device = {
 .minor = MISC_DYNAMIC_MINOR, .name = "rt-operations", .fops = &control_ops,
};
static int __init setup(void) {return misc_register(&device);}
device_initcall(setup);
