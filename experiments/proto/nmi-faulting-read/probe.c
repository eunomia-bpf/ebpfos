// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/interrupt.h>
#include <linux/rcupdate.h>
#include <linux/uaccess.h>
#include <linux/vmalloc.h>
#include <linux/mm.h>
#include <linux/mutex.h>
#include <asm/apic.h>
#include <asm/nmi.h>
#include <asm/asm.h>
#include <asm/extable.h>
#include <asm/special_insns.h>
#include "abi.h"
#define CREATE_TRACE_POINTS
#include "read_trace.h"
static DEFINE_MUTEX(control_lock);
static struct read_request measurement;
static unsigned char *page;
static bool armed;
static struct read_cell *body_cell(unsigned index){return &measurement.native;}
static u64 expected_value(unsigned i){return i>=2?READ_INITIAL:i==0?0xa5a5a5a5a5a5a5a5ULL:0;}
static s64 expected_status(unsigned i){return i>=2;}
static __always_inline void read_one(const void *address,struct read_answer *answer){
 u64 value=READ_INITIAL;u32 status=1;
 asm volatile("1: movq %2,%0\nmovl $0,%1\n2:\n"
  _ASM_EXTABLE_TYPE(1b,2b,EX_TYPE_UACCESS)
  : "+r"(value),"+r"(status):"m"(*(const u64 *)address):"memory");
 answer->value=value;answer->status=status;
}
#define BODY_NOINLINE noinline
#define BODY_UNROLL
#include "body.h"
static int callback(unsigned int type,struct pt_regs *regs){
 unsigned pc;int nesting,pf;bool irq;unsigned long cr2;
 const void *address;struct read_request *r=&measurement;
 if(!READ_ONCE(armed)||raw_smp_processor_id()!=r->cpu)return NMI_DONE;
 irq=irqs_disabled();pc=preempt_count();nesting=rcu_preempt_depth();pf=current->pagefault_disabled;cr2=read_cr2();
 r->not_nmi+=!in_nmi();r->irq_enabled+=!irq;r->missing_regs+=!regs;
 address=r->index==0?page:r->index==1?page+16:r->index==2?page+PAGE_SIZE:page+PAGE_SIZE-(r->index-2);
 if(r->compiled)trace_nmi_fault_read_tp((unsigned long)address,r->index,0x90000000ULL+r->delivered);
 else read_body(address,r->index,0x90000000ULL+r->delivered);
 r->cr2_changes+=cr2!=read_cr2();
 r->changed_state+=irq!=irqs_disabled()||pc!=preempt_count()||nesting!=rcu_preempt_depth()||pf!=current->pagefault_disabled;
 r->delivered++;WRITE_ONCE(armed,false);return NMI_HANDLED;
}
static long invoke(struct file *file,unsigned cmd,unsigned long arg){
 struct read_request input;unsigned i;unsigned long flags;long err=0;
 if(cmd!=READ_RUN)return -EINVAL;
 if(copy_from_user(&input,(void __user *)arg,sizeof(input)))return -EFAULT;
 if(input.compiled>1||input.index>=READ_CASES)return -EINVAL;
 mutex_lock(&control_lock);
 memset(&measurement,0,sizeof(measurement));measurement.compiled=input.compiled;measurement.index=input.index;
 page=vmalloc(PAGE_SIZE);if(!page){err=-ENOMEM;goto out;}
 memset(page,0xa5,PAGE_SIZE);memset(page+16,0,8);
 measurement.mapped=vmalloc_to_page(page)!=NULL;measurement.guard_unmapped=vmalloc_to_page(page+PAGE_SIZE)==NULL;
 if(!measurement.mapped||!measurement.guard_unmapped){err=-EINVAL;goto free_page;}
 rcu_read_lock();preempt_disable();local_irq_save(flags);measurement.cpu=raw_smp_processor_id();
 for(i=0;i<READ_CALLS;i++){
  unsigned spins;unsigned long cr2=read_cr2();WRITE_ONCE(armed,true);measurement.fires++;
  apic->send_IPI(measurement.cpu,NMI_VECTOR);
  for(spins=0;spins<10000000&&READ_ONCE(armed);spins++)cpu_relax();
  if(READ_ONCE(armed)){measurement.timeouts++;WRITE_ONCE(armed,false);}
  measurement.cr2_restore_errors+=cr2!=read_cr2();
 }
 local_irq_restore(flags);preempt_enable();rcu_read_unlock();
 if(copy_to_user((void __user *)arg,&measurement,sizeof(measurement)))err=-EFAULT;
free_page:vfree(page);page=NULL;
out:mutex_unlock(&control_lock);return err;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="nmi-fault-read",.fops=&operations};
static int __init start(void){int e=register_nmi_handler(NMI_LOCAL,callback,NMI_FLAG_FIRST,"nmi-fault-read");if(e)return e;e=misc_register(&device);if(e)unregister_nmi_handler(NMI_LOCAL,"nmi-fault-read");return e;}
static void __exit stop(void){misc_deregister(&device);unregister_nmi_handler(NMI_LOCAL,"nmi-fault-read");}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Prototype: recoverable kernel reads in real NMI context");
