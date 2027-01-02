// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Native diagnostics and object inspection. The control never selects a view
 * or adopts a Linux object; ordinary dispatch belongs to the shared runtime. */
#include <linux/ebpfos_ptview.h>
#include <linux/completion.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/net.h>
#include <linux/sched.h>
#include <sched/sched.h>
#include <linux/timer.h>
#include <linux/uaccess.h>
#include <linux/workqueue.h>
#include <net/sock.h>
#include <asm/pgtable.h>
#include "autobind_fixture.h"

#define BODY __attribute__((__noinline__,optnone)) __visible
static atomic64_t seen[L9_METHODS];
static ssize_t (*file_read)(struct kiocb *, struct iov_iter *);
static unsigned long file_seek, directory_seek;
static int (*inode_getattr)(struct mnt_idmap *, const struct path *, struct kstat *, u32, unsigned int);
static int (*page_read)(struct file *, struct folio *);
struct readahead_control;
static void (*page_readahead)(struct readahead_control *);
struct rq;
static void (*class_yield)(struct rq *);
static int (*socket_send)(struct socket *, struct msghdr *, size_t);
BODY ssize_t l9_file_read(struct kiocb *iocb, struct iov_iter *iter)
{ atomic64_inc(&seen[L9_FILE]);return file_read(iocb, iter); }
BODY int l9_inode_getattr(struct mnt_idmap *idmap, const struct path *path,
 struct kstat *stat, u32 mask, unsigned int flags)
{ atomic64_inc(&seen[L9_INODE]);return inode_getattr(idmap, path, stat, mask, flags); }
BODY int l9_page_read(struct file *file, struct folio *folio)
{ atomic64_inc(&seen[L9_PAGES]);return page_read(file, folio); }
BODY void l9_page_readahead(struct readahead_control *rac)
{ atomic64_inc(&seen[L9_PAGES]);page_readahead(rac); }
/* Linux's unix_close body is empty. This diagnostic preserves that body. */
BODY void l9_proto_close(struct sock *sk, long timeout)
{ atomic64_inc(&seen[L9_PROTO]); }
BODY void l9_class_yield(struct rq *rq)
{ atomic64_inc(&seen[L9_SCHED]);class_yield(rq); }
BODY int l9_socket_send(struct socket *socket, struct msghdr *message, size_t size)
{ atomic64_inc(&seen[L9_SOCKET]);return socket_send(socket, message, size); }

struct l9_item {
 struct work_struct work;
 struct timer_list timer;
 struct completion done;
 struct completion started;
 struct l9_async result;
};
static struct l9_item items[2];
static struct workqueue_struct *queue;
static DECLARE_COMPLETION(gate);
static void work_body(struct work_struct *work, int marker)
{
 struct l9_item *item = container_of(work, struct l9_item, work);
 complete(&item->started);
 wait_for_completion(&gate);
 /* Activate the Native peer while still inside this operation. Its empty
  * queued choice must survive activation by the selected callback. */
 if (item->result.container == 1) workqueue_set_max_active(queue, 2);
 item->result.work_result = marker;
 mod_timer(&item->timer, jiffies + 2);
}
static void timer_body(struct timer_list *timer, int marker)
{
 struct l9_item *item = container_of(timer, struct l9_item, timer);
 item->result.timer_result = marker;
 complete(&item->done);
}
BODY void l9_original_work(struct work_struct *work) { work_body(work, 24); }
BODY void l9_selected_work(struct work_struct *work)
{ atomic64_inc(&seen[L9_WORK]);work_body(work, 124); }
BODY void l9_original_timer(struct timer_list *timer) { timer_body(timer, 24); }
BODY void l9_selected_timer(struct timer_list *timer)
{ atomic64_inc(&seen[L9_TIMER]);timer_body(timer, 124); }
/* A writable source table exercises the generic entry route. The actual
 * callbacks remain in Linux's ordinary work and timer pointer fields. */
struct l9_callback_versions {
 unsigned long flags;
 struct { void (*work[2])(struct work_struct *); } pending;
 union {
  void (*other)(unsigned long);
  void (*timer)(struct timer_list *);
 } completion;
};
struct l9_callback_versions l9_callbacks[2] = {
 {.flags = 0x1234, .pending.work = {l9_original_work, l9_original_work},
  .completion.timer = l9_original_timer},
 {.flags = 0x5678, .pending.work = {l9_original_work, l9_original_work},
  .completion.timer = l9_original_timer},
};
void (*l9_callback)(struct timer_list *) = l9_original_timer;

static bool native_text_shared(unsigned long entry)
{
#ifdef CONFIG_EBPFOS_PTVIEW
 u64 selected=ebpfos_ptview_leaf(current->mm,entry),native=ebpfos_ptview_leaf(NULL,entry);
 return (selected & PTE_PFN_MASK) && (native & PTE_PFN_MASK) &&
  !((selected ^ native) & PTE_PFN_MASK);
#else
 return false;
#endif
}

static long cpu_work(void *argument)
{ return *(long *)argument + 17; }

static long control(struct file *file, unsigned int command, unsigned long arg)
{
 struct l9_status state;
 struct l9_async async;
 struct socket *socket;
 struct fd target;
 unsigned int i;
 int error;
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 switch (command) {
 case L9_WORK_ON_CPU: {
  long value=7;
  return work_on_cpu(0,cpu_work,&value);
 }
 case L9_STATUS:
 case L9_SOCKET_METHOD:
  if (copy_from_user(&state, (void __user *)arg, sizeof(state))) return -EFAULT;
  target = fdget(state.file_fd);
  if (fd_empty(target)) return -EBADF;
  state.file = (unsigned long)fd_file(target);state.inode = (unsigned long)file_inode(fd_file(target));
  state.file_table = (unsigned long)fd_file(target)->f_op;
  state.inode_table = (unsigned long)file_inode(fd_file(target))->i_op;
  state.page_table = (unsigned long)fd_file(target)->f_mapping->a_ops;
  state.file_seek_method = (unsigned long)READ_ONCE(fd_file(target)->f_op->llseek);
  state.file_seek_native_text_shared = native_text_shared(
   S_ISDIR(file_inode(fd_file(target))->i_mode)?directory_seek:file_seek);
  fdput(target);
  socket = sockfd_lookup(state.socket_fd, &error);
  if (!socket) return error;
  state.sock = (unsigned long)socket->sk;state.proto_table = (unsigned long)socket->sk->sk_prot;
  state.socket_table = (unsigned long)socket->ops;
  state.socket_send_method = (unsigned long)READ_ONCE(socket->ops->sendmsg);
  state.socket_native_text_shared = native_text_shared((unsigned long)socket_send);
  if (command == L9_SOCKET_METHOD) socket->sk->sk_prot->close(socket->sk, 0);
  sockfd_put(socket);
  state.class_address = (unsigned long)current->sched_class;
  state.class_yield_method = (unsigned long)READ_ONCE(current->sched_class->yield_task);
  state.class_native_text_shared = native_text_shared((unsigned long)class_yield);
  for (i = 0; i < L9_METHODS; ++i) state.seen[i] = atomic64_read(&seen[i]);
  return copy_to_user((void __user *)arg, &state, sizeof(state)) ? -EFAULT : 0;
 case L9_QUEUE:
  if (copy_from_user(&async, (void __user *)arg, sizeof(async))) return -EFAULT;
  if (async.container >= ARRAY_SIZE(items)) return -EINVAL;
  items[async.container].result = async;
  reinit_completion(&items[async.container].done);
  reinit_completion(&items[async.container].started);
  if (!queue_work(queue, &items[async.container].work)) return -EBUSY;
  if (async.container == 1 &&
      !wait_for_completion_timeout(&items[async.container].started, 10 * HZ)) return -ETIMEDOUT;
  return 0;
 case L9_RELEASE:
  complete_all(&gate);return 0;
 case L9_WAIT:
  if (copy_from_user(&async, (void __user *)arg, sizeof(async))) return -EFAULT;
  if (async.container >= ARRAY_SIZE(items)) return -EINVAL;
  if (!wait_for_completion_timeout(&items[async.container].done, 10 * HZ)) return -ETIMEDOUT;
  return copy_to_user((void __user *)arg, &items[async.container].result, sizeof(async)) ? -EFAULT : 0;
 }
 return -ENOTTY;
}
static const struct file_operations controls = {.owner = THIS_MODULE, .unlocked_ioctl = control};
static struct miscdevice device = {.minor = MISC_DYNAMIC_MINOR, .name = "l9-autobind", .fops = &controls, .mode = 0600};
static int __init start(void)
{
 unsigned int i;
 file_read = (void *)ebpfos_ptview_symbol("ext4_file_read_iter");
 file_seek = ebpfos_ptview_symbol("ext4_llseek");
 directory_seek = ebpfos_ptview_symbol("ext4_dir_llseek");
 inode_getattr = (void *)ebpfos_ptview_symbol("ext4_file_getattr");
 page_read = (void *)ebpfos_ptview_symbol("ext4_read_folio");
 page_readahead = (void *)ebpfos_ptview_symbol("ext4_readahead");
 class_yield = (void *)ebpfos_ptview_symbol("yield_task_fair");
 socket_send = (void *)ebpfos_ptview_symbol("unix_stream_sendmsg");
 if (!file_read || !file_seek || !directory_seek || !inode_getattr || !page_read || !page_readahead || !class_yield || !socket_send) return -ENOENT;
 queue = alloc_workqueue("l9-shared", WQ_UNBOUND, 1);
 if (!queue) return -ENOMEM;
 for (i = 0; i < ARRAY_SIZE(items); ++i) {
  INIT_WORK(&items[i].work, l9_original_work);
  timer_setup(&items[i].timer, l9_original_timer, 0);
  init_completion(&items[i].done);
  init_completion(&items[i].started);
 }
 {
  int error = misc_register(&device);
  if (error) destroy_workqueue(queue);
  return error;
 }
}
static void __exit stop(void)
{
 unsigned int i;
 misc_deregister(&device);complete_all(&gate);
 for (i = 0; i < ARRAY_SIZE(items); ++i) {
  flush_work(&items[i].work);timer_delete_sync(&items[i].timer);
 }
 destroy_workqueue(queue);
}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("L9 automatic binding controls");
