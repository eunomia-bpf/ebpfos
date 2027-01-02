// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Native controlled owners for real ext4 inode and Linux-allocated sock.
 * Control ioctls are test entry points, not checks on product call paths. */
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/net.h>
#include <linux/mm.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/btf_ids.h>
#include <linux/btf.h>
#include <linux/bpf_operations.h>
#include <linux/ebpfos_operations.h>
#include <linux/ebpfos_rule_cache.h>
#include <linux/ebpfos_ptview.h>
#include <net/sock.h>
#include <net/net_namespace.h>
#include "state_contract_fixture.h"
#define DECL(v) void f7_inode_##v(struct inode *); void f7_sock_##v(struct sock *)
DECL(old);DECL(good);DECL(bad);
struct f7_methods {void (*inode)(struct inode *);void (*sock)(struct sock *);};
extern const struct f7_methods f7_original_methods;
BTF_ID_LIST(f7_types)
BTF_ID(struct, f7_methods)
static u32 methods_type;
static struct ebpfos_ptview *view;
static struct sock *shared;
static struct inode *shared_inode;
static struct proto protocol = {.name="F7 shared", .obj_size=sizeof(struct sock)};
static void inode_call(struct inode *p, void (*method)(struct inode *))
{ inode_lock(p);method(p);inode_unlock(p); }
static void sock_call(struct socket *socket, void (*method)(struct sock *))
{ lock_sock(socket->sk);method(socket->sk);release_sock(socket->sk); }
#define WRAPPERS(v) \
int f7_fsync_##v(struct file *, loff_t, loff_t, int); \
int f7_getsockopt_##v(struct socket *, int, int, char __user *, int __user *); \
__visible noinline int f7_fsync_##v(struct file *f, loff_t start, loff_t end, int datasync) \
{ inode_call(shared_inode,f7_inode_##v);return 0; } \
__visible noinline int f7_getsockopt_##v(struct socket *s, int level, int option, char __user *value, int __user *len) \
{ int result;sock_call(s,f7_sock_##v);result=s->sk->sk_priority; \
 return copy_to_user(value,&result,sizeof(result)) || put_user(sizeof(result),len) ? -EFAULT : 0; }
WRAPPERS(old)
WRAPPERS(good)
WRAPPERS(bad)
/* Controlled handles retain the real ext4 inode supplied at initialization.
 * The retained L8 kernel's pahole 1.25 omits ext4_file_operations' BTF VAR;
 * a module table supplies L7 handles without altering that kernel. */
const struct file_operations f7_inode_ops = {.owner=THIS_MODULE,.fsync=f7_fsync_old};
static struct miscdevice inode_device={.minor=MISC_DYNAMIC_MINOR,.name="f7-inode",.fops=&f7_inode_ops};
static int release(struct socket *s) {sock_put(s->sk);s->sk=NULL;return 0;}
const struct proto_ops f7_socket_ops = {.family=AF_MAX-2,.owner=THIS_MODULE,
 .release=release,.getsockopt=f7_getsockopt_old};
static int create(struct net *net, struct socket *s, int proto, int kern)
{sock_hold(shared);s->sk=shared;s->ops=&f7_socket_ops;return 0;}
static const struct net_proto_family family = {.family=AF_MAX-2,.owner=THIS_MODULE,.create=create};
static long control(struct file *control, unsigned int command, unsigned long argument)
{
 struct f7_probe p;struct file *file;struct socket *socket;int error=0;
 if(command==F7_UNBIND)return ebpfos_ptview_bind(NULL);
 if(command==F7_BIND) {
  struct bpf_kernel_rule_ctx context;struct ebpfos_rule_decision *decision;struct ebpfos_operations *ops;
  ebpfos_rule_context(&context,0,(unsigned long)&f7_original_methods);
  decision=ebpfos_rule_resolve(&context,GFP_KERNEL);if(IS_ERR(decision))return PTR_ERR(decision);
  ops=ebpfos_rule_operations(decision,&f7_original_methods,methods_type,sizeof(f7_original_methods));
  error=ebpfos_ptview_bind(ops && ((struct f7_methods *)ebpfos_operations_table(ops))->inode==f7_inode_good?view:NULL);
  ebpfos_operations_put(ops);ebpfos_rule_decision_put(decision);return error;
 }
 if(command!=F7_INIT && command!=F7_STEP && command!=F7_PROBE)return -ENOTTY;
 if(copy_from_user(&p,(void __user *)argument,sizeof(p)))return -EFAULT;
 file=fget(p.fd);if(!file)return -EBADF;socket=sock_from_file(file);
 if(command==F7_INIT) {
  if(socket){lock_sock(socket->sk);socket->sk->sk_priority=0;release_sock(socket->sk);}
  else {
   if(!shared_inode)shared_inode=igrab(file_inode(file));
   inode_lock(file_inode(file));file_inode(file)->i_generation=0;inode_unlock(file_inode(file));
  }
 }
 if(command==F7_STEP) {
  const struct f7_methods *methods=&f7_original_methods;
  if(p.mode==0) {
   struct bpf_kernel_rule_ctx context;struct ebpfos_rule_cache cache;
   ebpfos_rule_context(&context,0,(unsigned long)(socket?(void *)socket->sk:(void *)file_inode(file)));
   ebpfos_rule_cache_init(&cache,(void **)&methods,&f7_original_methods,&f7_original_methods,
    methods_type,sizeof(f7_original_methods),&context);
   error=ebpfos_rule_cache_resolve(&cache,NULL,GFP_KERNEL);
   p.source_type=methods_type;p.active_good=methods->inode==f7_inode_good;
   p.cgroup=context.cgroup;p.table=(unsigned long)methods;
   if(!error) {if(socket)sock_call(socket,methods->sock);else inode_call(file_inode(file),methods->inode);}
   ebpfos_rule_cache_destroy(&cache);
  } else {if(socket)sock_call(socket,methods->sock);else inode_call(file_inode(file),methods->inode);}
 }
 p.inode=(unsigned long)(!socket && p.mode==1?shared_inode:file_inode(file));p.sock=socket?(unsigned long)socket->sk:0;
 p.value=socket?socket->sk->sk_priority:((struct inode *)(unsigned long)p.inode)->i_generation;
 p.selected=socket?socket->ops->getsockopt==f7_getsockopt_good:file->f_op->fsync==f7_fsync_good;
 fput(file);if(error)return error;
 return copy_to_user((void __user *)argument,&p,sizeof(p))?-EFAULT:0;
}
static const struct file_operations controls={.owner=THIS_MODULE,.unlocked_ioctl=control};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="f7-state",.fops=&controls};
static int __init start(void)
{
 struct f7_methods replacement={f7_inode_good,f7_sock_good};
 struct ebpfos_ptview_change change={(unsigned long)&f7_original_methods,&replacement,sizeof(replacement)};
 int error;
 methods_type=btf_module_type_id(THIS_MODULE,f7_types[0]);if(!methods_type)return -ENOENT;
 error=proto_register(&protocol,0);if(error)return error;
 shared=sk_alloc(&init_net,AF_MAX-2,GFP_KERNEL,&protocol,1);if(!shared){error=-ENOMEM;goto unregister;}
 sock_init_data(NULL,shared);shared->sk_priority=0;
 view=ebpfos_ptview_prepare(&change,1,THIS_MODULE);if(IS_ERR(view)){error=PTR_ERR(view);goto put;}
 error=sock_register(&family);if(error)goto view_put;
 error=misc_register(&inode_device);if(error)goto socket_unregister;
 error=misc_register(&device);if(!error)return 0;misc_deregister(&inode_device);
socket_unregister:sock_unregister(AF_MAX-2);
view_put:ebpfos_ptview_put(view);
put:sock_put(shared);
unregister:proto_unregister(&protocol);return error;
}
static void __exit finish(void)
{misc_deregister(&device);misc_deregister(&inode_device);sock_unregister(AF_MAX-2);ebpfos_ptview_put(view);
 iput(shared_inode);sock_put(shared);proto_unregister(&protocol);}
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("F7 shared-state admission over actual inode/socket allocations");
