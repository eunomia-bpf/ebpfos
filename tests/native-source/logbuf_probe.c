// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/timekeeping.h>
static unsigned long entry_address,length_address,state_address,size_address;
module_param(entry_address,ulong,0400);
module_param(length_address,ulong,0400);
module_param(state_address,ulong,0400);
module_param(size_address,ulong,0400);
static int show(struct seq_file *out,void *unused)
{
 char *(*volatile address)(void)=(void *)entry_address;
 u32 (*volatile length)(void)=(void *)length_address;
 char **cell=(void *)state_address;
 u32 *size=(void *)size_address;
 char *original=READ_ONCE(*cell);u32 bytes=READ_ONCE(*size);
 for(unsigned index=0;index<8;++index)
  seq_printf(out,"logbuf,%u,%ld,%u,%u,%u\n",index,address()-original,
             length(),bytes,READ_ONCE(*cell)==original&&READ_ONCE(*size)==bytes);
 for(unsigned sample=0;sample<16;++sample){
  unsigned long total=0;u64 begin=ktime_get_ns();
  for(unsigned call=0;call<65536;++call)total+=address()-original;
  seq_printf(out,"cost,log_buf_addr_get,%u,65536,%llu,%lu\n",sample,ktime_get_ns()-begin,total);
  total=0;begin=ktime_get_ns();
  for(unsigned call=0;call<65536;++call)total+=length();
  seq_printf(out,"cost,log_buf_len_get,%u,65536,%llu,%lu\n",sample,ktime_get_ns()-begin,total);
 }
 return 0;
}
static int start(void){return !entry_address||!length_address||!state_address||!size_address?-EINVAL:proc_create_single("rt_native_unit",0400,NULL,show)?0:-ENOMEM;}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
