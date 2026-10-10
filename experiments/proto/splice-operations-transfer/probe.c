// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: splice moves or splits a stored operations binding. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/pagemap.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/rcupdate.h>
#include <linux/ktime.h>
#include <linux/atomic.h>
#define START 0x801
#define SNAP 0x802
#define BIND 0x803
#define GRACE 0x804
#define END 0x805
struct queue_state { s64 present, slots, len, offset, flags, refs, mapping, version, page_match; };
struct snapshot {
 s64 fd[2], target;
 struct queue_state queue[2];
 s64 gets[2], confirms[2], releases[2], steals[2], confirm_ns[2], release_ns[2];
 s64 observed_ns, bind_begin_ns, bind_end_ns, grace_begin_ns, grace_end_ns;
};
static DEFINE_MUTEX(control_lock);
static const struct pipe_buf_operations *native_ops;
static unsigned long saved_page; /* Integer observation only, no page reference. */
static bool active;
static unsigned calls, cases;
static atomic64_t gets[2], confirms[2], releases[2], steals[2], confirm_ns[2], release_ns[2];
#define METHODS(N) \
static bool get_##N(struct pipe_inode_info *p, struct pipe_buffer *b) { \
 atomic64_inc(&gets[N]); return native_ops->get(p,b); } \
static int confirm_##N(struct pipe_inode_info *p, struct pipe_buffer *b) { \
 atomic64_inc(&confirms[N]); atomic64_set(&confirm_ns[N],ktime_get_ns()); \
 return native_ops->confirm ? native_ops->confirm(p,b) : 0; } \
static void release_##N(struct pipe_inode_info *p, struct pipe_buffer *b) { \
 atomic64_inc(&releases[N]); atomic64_set(&release_ns[N],ktime_get_ns()); native_ops->release(p,b); } \
static bool steal_##N(struct pipe_inode_info *p, struct pipe_buffer *b) { \
 atomic64_inc(&steals[N]); return native_ops->try_steal ? native_ops->try_steal(p,b) : false; }
METHODS(0)
METHODS(1)
static const struct pipe_buf_operations tables[2] = {
 { .get=get_0, .confirm=confirm_0, .release=release_0, .try_steal=steal_0 },
 { .get=get_1, .confirm=confirm_1, .release=release_1, .try_steal=steal_1 }
};
static void inspect(struct pipe_inode_info *p, struct queue_state *q)
{
 struct pipe_buffer *b;
 memset(q,0,sizeof(*q));
 if (!p) return;
 q->present=1; q->slots=pipe_buf_usage(p);
 if (!q->slots) return;
 b=pipe_buf(p,p->tail); q->len=b->len; q->offset=b->offset; q->flags=b->flags;
 q->refs=page_ref_count(b->page); q->mapping=!!folio_mapping(page_folio(b->page));
 q->version=b->ops==&tables[0] ? 1 : b->ops==&tables[1] ? 2 : -1;
 q->page_match=(unsigned long)b->page==saved_page;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct snapshot s;
 struct file *readers[2]={NULL,NULL};
 struct pipe_inode_info *pipes[2]={NULL,NULL};
 int i, error=0;
 if (cmd<START || cmd>END) return -ENOTTY;
 if (copy_from_user(&s,(void __user *)arg,sizeof(s))) return -EFAULT;
 for (i=0;i<2;i++) {
  if (s.fd[i]==-1) continue;
  readers[i]=fget(s.fd[i]);
  if (!readers[i]) { error=-EBADF; goto files; }
  if (!S_ISFIFO(file_inode(readers[i])->i_mode)) { error=-EINVAL; goto files; }
  pipes[i]=readers[i]->private_data;
 }
 mutex_lock(&control_lock);
 s.bind_begin_ns=s.bind_end_ns=s.grace_begin_ns=s.grace_end_ns=0;
 if (cmd!=START && !active) { error=-EINVAL; goto control; }
 if (cmd==GRACE) { s.grace_begin_ns=ktime_get_ns(); synchronize_rcu(); s.grace_end_ns=ktime_get_ns(); }
 /* One client, two fresh distinct pipes; no concurrent users during edits. */
 for (i=0;i<2;i++) if (pipes[i]) mutex_lock_nested(&pipes[i]->mutex,i);
 if (cmd==START) {
  struct pipe_buffer *b;
  if (active || !pipes[0] || !pipes[1] || pipe_buf_usage(pipes[0])!=1 || pipe_buf_usage(pipes[1])) { error=-EINVAL; goto unlock; }
  b=pipe_buf(pipes[0],pipes[0]->tail); native_ops=b->ops; saved_page=(unsigned long)b->page;
  for (i=0;i<2;i++) {
   atomic64_set(&gets[i],0); atomic64_set(&confirms[i],0); atomic64_set(&releases[i],0);
   atomic64_set(&steals[i],0); atomic64_set(&confirm_ns[i],0); atomic64_set(&release_ns[i],0);
  }
  b->ops=&tables[0]; active=true;
 }
 if (cmd==BIND) {
  struct pipe_inode_info *selected;
  if (s.target<0 || s.target>1) { error=-EINVAL; goto unlock; }
  selected=pipes[s.target];
  if (!selected || pipe_buf_usage(selected)!=1) { error=-EINVAL; goto unlock; }
  s.bind_begin_ns=ktime_get_ns(); pipe_buf(selected,selected->tail)->ops=&tables[1]; s.bind_end_ns=ktime_get_ns();
 }
 for (i=0;i<2;i++) inspect(pipes[i],&s.queue[i]);
 for (i=0;i<2;i++) {
  s.gets[i]=atomic64_read(&gets[i]); s.confirms[i]=atomic64_read(&confirms[i]); s.releases[i]=atomic64_read(&releases[i]);
  s.steals[i]=atomic64_read(&steals[i]); s.confirm_ns[i]=atomic64_read(&confirm_ns[i]); s.release_ns[i]=atomic64_read(&release_ns[i]);
 }
 if (cmd==END) {
  if (s.queue[0].slots || s.queue[1].slots) { error=-EINVAL; goto unlock; }
  cases++; active=false; native_ops=NULL; saved_page=0;
 }
 calls++; s.observed_ns=ktime_get_ns();
unlock:
 for (i=1;i>=0;i--) if (pipes[i]) mutex_unlock(&pipes[i]->mutex);
control:
 mutex_unlock(&control_lock);
files:
 for (i=1;i>=0;i--) if (readers[i]) fput(readers[i]);
 if (!error && copy_to_user((void __user *)arg,&s,sizeof(s))) error=-EFAULT;
 return error;
}
static const struct file_operations ops={ .owner=THIS_MODULE, .unlocked_ioctl=control_ioctl };
static struct miscdevice device={ .minor=MISC_DYNAMIC_MINOR, .name="px1splicemove", .fops=&ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void) {
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u calls=%u active=%u status=%s\n",cases,calls,active,cases==72 && calls==732 && !active ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native whole and partial pipe splice operations binding transfer");
