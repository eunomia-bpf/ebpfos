// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/stop_machine.h>
#include <linux/timex.h>
#include <linux/timekeeping.h>
struct audit_ntp_data;
static unsigned long entry_address,clear_address;
module_param(entry_address,ulong,0400);module_param(clear_address,ulong,0400);
static int clear(void *unused)
{void (*volatile reset)(unsigned int)=(void *)clear_address;reset(0);return 0;}
static int reset_show(struct seq_file *out,void *unused)
{int error=stop_machine(clear,NULL,NULL);if(error)return error;seq_puts(out,"cleared\n");return 0;}
static int show(struct seq_file *out,void *unused)
{
 int (*volatile query)(unsigned int,struct __kernel_timex *,const struct timespec64 *,s32 *,struct audit_ntp_data *)=(void *)entry_address;
 const struct timespec64 ts={.tv_sec=1};
 for(unsigned sample=0;sample<16;++sample){
  unsigned long total=0;u64 begin=ktime_get_ns();
  for(unsigned call=0;call<65536;++call){struct __kernel_timex value={};s32 tai=0;
   int status=query(0,&value,&ts,&tai,NULL);if(status<0)return status;
   total+=status+value.esterror;
  }
  seq_printf(out,"cost,ntp_adjtimex,%u,65536,%llu,%lu\n",sample,ktime_get_ns()-begin,total);
 }
 return 0;
}
static int start(void)
{
 if(!entry_address||!clear_address)return -EINVAL;
 if(!proc_create_single("rt_native_reset",0400,NULL,reset_show))return -ENOMEM;
 if(!proc_create_single("rt_native_unit",0400,NULL,show)){remove_proc_entry("rt_native_reset",NULL);return -ENOMEM;}
 return 0;
}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);remove_proc_entry("rt_native_reset",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
