// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/timekeeping.h>
#include <linux/jiffies.h>
static unsigned long entry_address,state_address;
module_param(entry_address,ulong,0400);
module_param(state_address,ulong,0400);
static int show(struct seq_file *out,void *unused)
{
 bool (*volatile entry)(unsigned long *,unsigned int)=(void *)entry_address;
 bool flag=READ_ONCE(*(bool *)state_address);
 for(unsigned index=0;index<12;++index){
  unsigned recent=index>=8,interval=recent?1000000:index+1;
  unsigned long before=jiffies,initial=recent?before-(index-8):0,stamp=initial;
  unsigned actual=entry(&stamp,interval);unsigned long after=jiffies;
  seq_printf(out,"ratelimit,%u,%u,%u,%u,%u,%lu,%lu,%lu,%lu\n",index+12*flag,flag,interval,recent,actual,stamp,before,after,initial);
 }
 if(!flag)for(unsigned sample=0;sample<16;++sample){
  unsigned long total=0,stamp;u64 begin=ktime_get_ns();
  for(unsigned call=0;call<65536;++call){stamp=0;total+=entry(&stamp,8);}
  seq_printf(out,"cost,printk_timed_ratelimit,%u,65536,%llu,%lu\n",sample,ktime_get_ns()-begin,total);
 }
 return 0;
}
static int start(void){return !entry_address||!state_address?-EINVAL:proc_create_single("rt_native_unit",0400,NULL,show)?0:-ENOMEM;}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
