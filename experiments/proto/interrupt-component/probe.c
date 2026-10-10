// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/skbuff.h>
#include <linux/hrtimer.h>
#include <linux/interrupt.h>
#include <linux/ktime.h>
static struct bpf_prog *component;
static struct hrtimer timer;
static unsigned long calls,bad,not_hard,irq_enabled,soft,preemptible_calls;
static u64 total_ns,max_ns;
static atomic_t timer_finished=ATOMIC_INIT(0);
static enum hrtimer_restart callback(struct hrtimer *unused)
{
 struct sk_buff skb={};u64 start,elapsed;u32 out;
 skb.len=calls;
 if(!in_hardirq())++not_hard;
 if(!irqs_disabled())++irq_enabled;
 if(in_serving_softirq())++soft;
 if(preemptible())++preemptible_calls;
 start=ktime_get_ns();out=bpf_prog_run(component,&skb);elapsed=ktime_get_ns()-start;
 total_ns+=elapsed;if(elapsed>max_ns)max_ns=elapsed;
 if(out!=(((skb.len*33)^7)&0x7fffffff))++bad;
 if(++calls==1024){
  pr_info("PX3_INTERRUPT calls=%lu mismatches=%lu not_hard=%lu irq_enabled=%lu soft=%lu preemptible=%lu cpu=%u total_ns=%llu max_ns=%llu\n",calls,bad,not_hard,irq_enabled,soft,preemptible_calls,smp_processor_id(),total_ns,max_ns);
  atomic_set(&timer_finished,1);return HRTIMER_NORESTART;
 }
 hrtimer_forward_now(&timer,ns_to_ktime(1000000));return HRTIMER_RESTART;
}
static long invoke(struct file *file,unsigned int cmd,unsigned long arg)
{
 if(cmd==_IO(0xf6,1)) {
  if(component)return -EBUSY;
  component=bpf_prog_get_type(arg,BPF_PROG_TYPE_SOCKET_FILTER);
  if(IS_ERR(component)){long err=PTR_ERR(component);component=NULL;return err;}
  hrtimer_setup(&timer,callback,CLOCK_MONOTONIC,HRTIMER_MODE_REL_PINNED_HARD);
  hrtimer_start(&timer,ns_to_ktime(1000000),HRTIMER_MODE_REL_PINNED_HARD);return 0;
 }
 if(cmd==_IO(0xf6,2))return atomic_read(&timer_finished);
 return -EINVAL;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px3-interrupt",.fops=&operations};
static int __init start(void){return misc_register(&device);}
static void __exit stop(void){misc_deregister(&device);if(component){hrtimer_cancel(&timer);bpf_prog_put(component);}}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");MODULE_DESCRIPTION("Isolated hard-interrupt component prototype");
