// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/kprobes.h>
#include <linux/sched.h>
#include <linux/uidgid.h>
#include <linux/uaccess.h>
struct context { u32 input, result; };
static void (*dump_owner)(struct task_struct *,umode_t,kuid_t *,kgid_t *);
static long probe_ioctl(struct file *file,unsigned int command,unsigned long arg)
{
 struct context context;kuid_t uid={0};kgid_t gid={0};struct task_struct *task;
 if(command!=1||copy_from_user(&context,(void __user *)arg,sizeof(context)))return -EINVAL;
 task=(context.input&2)?NULL:current;
 if(!task)context.result=context.input^0x5eed;
 else if(context.input&1){dump_owner(task,0,&uid,&gid);context.result=context.input^uid.val^gid.val;}
 else context.result=context.input^(unsigned int)task->prio;
 return copy_to_user((void __user *)arg,&context,sizeof(context))?-EFAULT:0;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=probe_ioctl};
static int __init start(void){struct kprobe probe={.symbol_name="task_dump_owner"};int rc=register_kprobe(&probe);if(rc)return rc;dump_owner=(void *)probe.addr;unregister_kprobe(&probe);return register_chrdev(240,"u_guarded_oracle",&operations);}
static void __exit stop(void){unregister_chrdev(240,"u_guarded_oracle");}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
