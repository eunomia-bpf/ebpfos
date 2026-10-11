// SPDX-License-Identifier: GPL-2.0-only
/* Test-only trace entry and separately booted native Linux comparison. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "publication_trace.h"
static DEFINE_MUTEX(control_lock);
static struct publication_answer native_answer;
static struct publication_answer *body_answer(void){return &native_answer;}
#include "step.h"
static noinline unsigned old_a(u64 seed){return step_effect(seed,0,0);}
static noinline unsigned old_b(u64 seed){return step_effect(seed,1,0);}
static noinline unsigned new_a(u64 seed){return step_effect(seed,0,1);}
static noinline unsigned new_b(u64 seed){return step_effect(seed,1,1);}
DEFINE_STATIC_CALL(publication_a,old_a);
DEFINE_STATIC_CALL(publication_b,old_b);
static unsigned call_a(u64 seed){return static_call(publication_a)(seed);}
static unsigned call_b(u64 seed){return static_call(publication_b)(seed);}
#define BODY_NOINLINE noinline
#define BODY_UNROLL
#include "body.h"
static long invoke(struct file *file,unsigned cmd,unsigned long arg){
 struct publication_request input;long error=0;
 if(cmd==PUBLICATION_NATIVE_SET){
  if(arg>3)return -EINVAL;
  static_call_update(publication_a,(arg&1)?new_a:old_a);
  static_call_update(publication_b,(arg&2)?new_b:old_b);return 0;
 }
 if(cmd==PUBLICATION_RESET){mutex_lock(&control_lock);memset(&native_answer,0,sizeof(native_answer));mutex_unlock(&control_lock);return 0;}
 if(cmd!=PUBLICATION_RUN)return -EINVAL;
 if(copy_from_user(&input,(void __user *)arg,sizeof(input)))return -EFAULT;
 if(input.compiled>1||input.reserved)return -EINVAL;
 mutex_lock(&control_lock);rcu_read_lock();preempt_disable();
 if(input.compiled)trace_two_publication_tp(input.seed);else publication_body(input.seed);
 preempt_enable();rcu_read_unlock();input.answer=native_answer;
 if(copy_to_user((void __user *)arg,&input,sizeof(input)))error=-EFAULT;
 mutex_unlock(&control_lock);return error;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="two-helper-publication",.fops=&operations};
static int __init start(void){return misc_register(&device);}
static void __exit stop(void){misc_deregister(&device);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: failed publication of a second compiled helper");
