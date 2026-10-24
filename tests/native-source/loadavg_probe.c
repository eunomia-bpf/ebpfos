// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/stop_machine.h>
#include <linux/timekeeping.h>
static unsigned long entry_address,state_address;
module_param(entry_address,ulong,0400);module_param(state_address,ulong,0400);
struct sample {unsigned index,shift;unsigned long offset,input[3],output[3],after[3];};
static int case_call(void *argument)
{
 struct sample *sample=argument;unsigned long saved[3],*state=(void *)state_address;
 void (*volatile query)(unsigned long *,unsigned long,int)=(void *)entry_address;
 for(unsigned i=0;i<3;++i){saved[i]=READ_ONCE(state[i]);WRITE_ONCE(state[i],sample->input[i]);}
 query(sample->output,sample->offset,sample->shift);
 for(unsigned i=0;i<3;++i){sample->after[i]=READ_ONCE(state[i]);WRITE_ONCE(state[i],saved[i]);}
 return 0;
}
static int state_show(struct seq_file *out,void *unused)
{unsigned long *state=(void *)state_address;seq_printf(out,"%lu %lu %lu\n",READ_ONCE(state[0]),READ_ONCE(state[1]),READ_ONCE(state[2]));return 0;}
static int show(struct seq_file *out,void *unused)
{
 unsigned long *state=(void *)state_address;
 void (*volatile query)(unsigned long *,unsigned long,int)=(void *)entry_address;
 for(unsigned index=0;index<8;++index){
  struct sample sample={.index=index,.shift=index%5,.offset=index<4?index*7:~0UL-3};
  for(unsigned i=0;i<3;++i)sample.input[i]=index<4?index*16+i:~0UL-index-i;
  int error=stop_machine(case_call,&sample,NULL);if(error)return error;
  seq_printf(out,"loadavg,%u,%lu,%u",index,sample.offset,sample.shift);
  for(unsigned i=0;i<3;++i)seq_printf(out,",%lu",sample.input[i]);
  for(unsigned i=0;i<3;++i)seq_printf(out,",%lu",sample.output[i]);
  for(unsigned i=0;i<3;++i)seq_printf(out,",%lu",sample.after[i]);
  seq_putc(out,'\n');
 }
 for(unsigned sample=0;sample<16;++sample){
  unsigned long before[3],after[3],total;u64 elapsed;unsigned attempt;
  for(attempt=0;attempt<4;++attempt){
   for(unsigned i=0;i<3;++i)before[i]=READ_ONCE(state[i]);
   total=0;u64 begin=ktime_get_ns();
   for(unsigned call=0;call<65536;++call){unsigned long loads[3];query(loads,13,2);total+=loads[0]+loads[1]+loads[2];}
   elapsed=ktime_get_ns()-begin;
   for(unsigned i=0;i<3;++i)after[i]=READ_ONCE(state[i]);
   if(!memcmp(before,after,sizeof(before)))break;
  }
  if(attempt==4)return -EAGAIN;
  seq_printf(out,"loadavg-batch,%u,%lu,%lu,%lu,%lu,%lu,%lu\n",sample,before[0],before[1],before[2],after[0],after[1],after[2]);
  seq_printf(out,"cost,get_avenrun,%u,65536,%llu,%lu\n",sample,elapsed,total);
 }
 return 0;
}
static int start(void)
{
 if(!entry_address||!state_address)return -EINVAL;
 if(!proc_create_single("rt_native_loads",0400,NULL,state_show))return -ENOMEM;
 if(!proc_create_single("rt_native_unit",0400,NULL,show)){remove_proc_entry("rt_native_loads",NULL);return -ENOMEM;}
 return 0;
}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);remove_proc_entry("rt_native_loads",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
