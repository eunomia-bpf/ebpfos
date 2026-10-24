// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/acpi.h>
#include <acpi/cppc_acpi.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/timekeeping.h>

#define SENTINEL 0x123456789abcdef0ULL
static int (*volatile query)(int,u64 *)=cppc_get_auto_act_window;
static unsigned long helper_address;
module_param(helper_address,ulong,0400);
static int show(struct seq_file *file,void *unused)
{
 unsigned int cpu,present,sample,call;
 for(cpu=0;cpu<4;++cpu)for(present=0;present<2;++present){
  u64 value=SENTINEL;int error=query(cpu,present?&value:NULL);
  seq_printf(file,"cppc,%u,%u,%d,%llx\n",cpu,present,error,value);
 }
 if(helper_address){
  int (*helper)(int,enum cppc_regs,u64 *)=(void *)helper_address;
  u64 value=SENTINEL;int first=helper(0,AUTO_ACT_WINDOW,NULL);
  int second=helper(0,AUTO_ACT_WINDOW,&value);
  seq_printf(file,"import,%d,%d,%llx\n",first,second,value);
 }
 for(sample=0;sample<16;++sample){
  unsigned long sum=0;u64 value,begin=ktime_get_ns(),elapsed;
  for(call=0;call<65536;++call){value=SENTINEL;sum+=(long)query(0,&value);}
  elapsed=ktime_get_ns()-begin;
  seq_printf(file,"cost,cppc_get_auto_act_window,%u,65536,%llu,%lu\n",sample,elapsed,sum);
 }
 return 0;
}
static int start(void){return proc_create_single("rt_native_unit",0400,NULL,show)?0:-ENOMEM;}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
