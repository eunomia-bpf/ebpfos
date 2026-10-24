// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/sysctl.h>
#include <linux/timekeeping.h>
static unsigned long entry_address,state_address;
module_param(entry_address,ulong,0400);module_param(state_address,ulong,0400);
static int state(struct seq_file *out,void *unused)
{seq_printf(out,"%d\n",READ_ONCE(*(int *)state_address));return 0;}
static int show(struct seq_file *out,void *unused)
{
 int (*volatile query)(const struct ctl_table *,int,void *,size_t *,loff_t *)=(void *)entry_address;
 char data[16]="Alpha";struct ctl_table table={.data=data,.maxlen=sizeof(data)};
 static const loff_t positions[]={0,1,5,6,8};static const size_t sizes[]={0,1,2,16};
 for(unsigned index=0;index<20;++index){
  char buffer[16]={0};size_t length=sizes[index%4];loff_t position=positions[index/4];
  int error=query(&table,0,buffer,&length,&position);
  if(error||strcmp(data,"Alpha"))return error?error:-EINVAL;
  seq_printf(out,"string,%u,%lld,%zu,%zu,%lld,%u\n",index,positions[index/4],sizes[index%4],length,position,(unsigned char)buffer[0]);
 }
 for(unsigned sample=0;sample<16;++sample){
  unsigned long total=0;u64 begin=ktime_get_ns();
  for(unsigned call=0;call<65536;++call){
   char buffer[16];size_t length=sizeof(buffer);loff_t position=0;
   int error=query(&table,0,buffer,&length,&position);
   if(error||length!=6||position!=6)return error?error:-EINVAL;
   total+=(unsigned char)buffer[0]+length+position;
  }
  seq_printf(out,"cost,proc_dostring,%u,65536,%llu,%lu\n",sample,ktime_get_ns()-begin,total);
 }
 return 0;
}
static int start(void)
{
 if(!entry_address||!state_address)return -EINVAL;
 if(!proc_create_single("rt_native_state",0400,NULL,state))return -ENOMEM;
 if(!proc_create_single("rt_native_unit",0400,NULL,show)){remove_proc_entry("rt_native_state",NULL);return -ENOMEM;}
 return 0;
}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);remove_proc_entry("rt_native_state",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
