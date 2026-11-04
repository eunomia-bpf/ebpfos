// SPDX-License-Identifier: GPL-2.0
// Test-only native syscall carrier for a stock-admitted socket-filter component.
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/skbuff.h>
#include <linux/mutex.h>
#include <linux/ktime.h>
#include <asm/tsc.h>
static noinline u32 native_component(const struct sk_buff *skb) { return ((skb->len*33)^7)&0x7fffffff; }
static struct bpf_prog *component;
static DEFINE_MUTEX(binding_lock);
static long invoke(struct file *file, unsigned int command, unsigned long argument)
{
 struct bpf_prog *next;
 struct sk_buff skb = {};
 u32 result;
 if (command == _IO(0xf5,1)) {
  mutex_lock(&binding_lock);
  if (component) { mutex_unlock(&binding_lock);return -EBUSY; }
  next=bpf_prog_get_type(argument,BPF_PROG_TYPE_SOCKET_FILTER);
  if(IS_ERR(next)) {mutex_unlock(&binding_lock);return PTR_ERR(next);}
  component=next;mutex_unlock(&binding_lock);return 0;
 }
 if(command==_IO(0xf5,4)) {
  unsigned int round,mode,i;u64 start,tsc,elapsed,ticks,checksum;
  if(!READ_ONCE(component))return -ENXIO;
  for(round=0;round<11;++round)for(mode=0;mode<2;++mode) {
   checksum=0;preempt_disable();start=ktime_get_ns();tsc=rdtsc_ordered();
   for(i=0;i<20000;++i){skb.len=i;checksum+=mode?bpf_prog_run(component,&skb):native_component(&skb);}
   ticks=rdtsc_ordered()-tsc;elapsed=ktime_get_ns()-start;preempt_enable();
   pr_info("PX3_DISPATCH round=%u mode=%u calls=20000 ns=%llu tsc_ticks=%llu checksum=%llu\n",round,mode,elapsed,ticks,checksum);
  }
  return 0;
 }
 if(command!=_IO(0xf5,2) && command!=_IO(0xf5,3))return -EINVAL;
 if(!READ_ONCE(component))return -ENXIO;
 skb.len=(u32)argument;
 preempt_disable();
 if(command==_IO(0xf5,2)) result=native_component(&skb);
 else {
  // Stock socket-filter context accesses become real sk_buff accesses.
  result=bpf_prog_run(component,&skb);
 }
 preempt_enable();
 return result&0x7fffffff;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px3-syscall",.fops=&operations};
static int __init start(void){return misc_register(&device);}
static void __exit stop(void){misc_deregister(&device);if(component)bpf_prog_put(component);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
