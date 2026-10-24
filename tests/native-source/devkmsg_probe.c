// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/sysctl.h>
#include <linux/timekeeping.h>
static unsigned long entry_address,state_address,flags_address;
module_param(entry_address,ulong,0400);module_param(state_address,ulong,0400);module_param(flags_address,ulong,0400);
static int state(struct seq_file *out,void *unused)
{seq_printf(out,"%u,%s\n",READ_ONCE(*(unsigned int *)flags_address),(char *)state_address);return 0;}
static int show(struct seq_file *out,void *unused)
{
 int (*volatile query)(const struct ctl_table *,int,void *,size_t *,loff_t *)=(void *)entry_address;
 struct ctl_table table={.data=(void *)state_address,.maxlen=DEVKMSG_STR_MAX_SIZE};
 for(unsigned sample=0;sample<16;++sample){
  unsigned long total=0;u64 begin=ktime_get_ns();
  for(unsigned call=0;call<65536;++call){
   char buffer[32];size_t length=sizeof(buffer);loff_t position=0;
   int error=query(&table,0,buffer,&length,&position);
   if(error||length>=sizeof(buffer))return error?error:-EINVAL;
   total+=length;
  }
  seq_printf(out,"cost,devkmsg_sysctl_set_loglvl,%u,65536,%llu,%lu\n",sample,ktime_get_ns()-begin,total);
 }
 return 0;
}
static int start(void)
{
 if(!entry_address||!state_address||!flags_address)return -EINVAL;
 if(!proc_create_single("rt_native_state",0400,NULL,state))return -ENOMEM;
 if(!proc_create_single("rt_native_unit",0400,NULL,show)){remove_proc_entry("rt_native_state",NULL);return -ENOMEM;}
 return 0;
}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);remove_proc_entry("rt_native_state",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
