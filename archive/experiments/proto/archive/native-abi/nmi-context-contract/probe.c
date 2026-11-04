// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/interrupt.h>
#include <linux/ktime.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <asm/apic.h>
#include <asm/nmi.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "px3_trace.h"
static DEFINE_MUTEX(control_lock);
static struct px3_request *measurement;
static bool armed;
static noinline void native_body(u64 seed,u64 pid,u64 cpu){
 volatile u64 words[16];unsigned i,bad=0;struct px3_cell*c=&measurement->native;
 for(i=0;i<16;i++)words[i]=seed+i;
 c->last_pid=current->pid;c->last_cpu=raw_smp_processor_id();c->last_ns=ktime_get_ns();
 for(i=0;i<16;i++)bad|=words[i]!=seed+i;
 c->calls++;c->local_errors+=bad!=0;c->pid_errors+=c->last_pid!=pid;c->cpu_errors+=c->last_cpu!=cpu;
}
static int callback(unsigned int type,struct pt_regs *regs){
 bool irq;unsigned pc;int nesting;
 if(!READ_ONCE(armed)||!measurement||raw_smp_processor_id()!=measurement->cpu)return NMI_DONE;
 irq=irqs_disabled();pc=preempt_count();nesting=rcu_preempt_depth();
 measurement->not_nmi+=!in_nmi();measurement->irq_enabled+=!irq;measurement->missing_regs+=!regs;
 if(measurement->mode)trace_px3_context_nmi_tp(0x10000000ULL+measurement->delivered,measurement->pid,measurement->cpu);
 else native_body(0x10000000ULL+measurement->delivered,measurement->pid,measurement->cpu);
 measurement->changed_state+=irq!=irqs_disabled()||pc!=preempt_count()||nesting!=rcu_preempt_depth();
 measurement->delivered++;WRITE_ONCE(armed,false);return NMI_HANDLED;
}
static long invoke(struct file *file,unsigned cmd,unsigned long arg){
 struct px3_request*r;unsigned i;unsigned long flags;u64 start;long err=0;
 if(cmd!=PX3_RUN)return -EINVAL;
 r=kzalloc(sizeof(*r),GFP_KERNEL);
 if(!r)return -ENOMEM;
 if(copy_from_user(r,(void __user*)arg,sizeof(*r))){err=-EFAULT;goto out;}
 if(r->mode>1){err=-EINVAL;goto out;}
 memset((char*)r+offsetof(struct px3_request,cpu),0,sizeof(*r)-offsetof(struct px3_request,cpu));
 mutex_lock(&control_lock);measurement=r;rcu_read_lock();preempt_disable();local_irq_save(flags);
 r->cpu=raw_smp_processor_id();r->pid=current->pid;start=ktime_get_ns();
 for(i=0;i<PX3_CALLS;i++){
  unsigned spins;WRITE_ONCE(armed,true);r->fires++;apic->send_IPI(r->cpu,NMI_VECTOR);
  for(spins=0;spins<1000000&&READ_ONCE(armed);spins++)cpu_relax();
  if(READ_ONCE(armed)){r->timeouts++;WRITE_ONCE(armed,false);}
 }
 r->elapsed_ns=ktime_get_ns()-start;local_irq_restore(flags);preempt_enable();rcu_read_unlock();measurement=NULL;
 if(copy_to_user((void __user*)arg,r,sizeof(*r)))err=-EFAULT;
 mutex_unlock(&control_lock);
 out:kfree(r);return err;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px3-nmi-context",.fops=&operations};
static int __init start(void){int e=register_nmi_handler(NMI_LOCAL,callback,NMI_FLAG_FIRST,"px3-nmi-context");if(e)return e;e=misc_register(&device);if(e)unregister_nmi_handler(NMI_LOCAL,"px3-nmi-context");return e;}
static void __exit stop(void){misc_deregister(&device);unregister_nmi_handler(NMI_LOCAL,"px3-nmi-context");}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: bounded compiled work at real NMI entry");
