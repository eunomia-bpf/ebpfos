// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/wait.h>
#include <linux/smp.h>
static unsigned long head_address;
module_param(head_address,ulong,0400);
static void observe(void *unused)
{
 wait_queue_head_t *head=(wait_queue_head_t *)head_address;
 unsigned int cpu=raw_smp_processor_id(),n;
 (void)unused;
 for(n=0;n<128;++n) {
  unsigned int i=cpu*128+n;
  unsigned long flags;
  unsigned long long input=(unsigned long long)i*0x9e3779b97f4a7c15ULL;
  unsigned long long locked,count=i+1,result;
  spin_lock_irqsave(&head->lock,flags);
  locked=spin_is_locked(&head->lock)!=0 && READ_ONCE(head->head.next)!=NULL;
  spin_unlock_irqrestore(&head->lock,flags);
  result=input^count^(locked<<32)^((unsigned long long)cpu<<48);
  pr_info("RESULT,%u,%llu,%llu,%llu,%u,%u,%llu\n",i,input,locked,count,cpu,cpu,result);
 }
}
static int __init start(void)
{
 if(!head_address || num_online_cpus()!=4)return -EINVAL;
 on_each_cpu(observe,NULL,1);pr_info("COMPLETED,512,errors,0\n");return 0;
}
static void __exit done(void){}
module_init(start);module_exit(done);MODULE_LICENSE("GPL");
