// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic callers of two unexported Linux entries. The launcher resolves
 * their names from the running image once, before any measured calls. */
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/timekeeping.h>
static int (*volatile find_bool)(const char *,const char *);
static int (*volatile find_option)(const char *,const char *,char *,int);
static unsigned long bool_address,option_address;
module_param(bool_address,ulong,0400);
module_param(option_address,ulong,0400);
static const char *const lines[]={
 "quiet colour=blue", "other quiet colour=blue tail", "other|quiet|colour=blue|tail",
 "other:quiet:colour=blue:tail", "other;quiet;colour=blue;tail",
 "other@quiet@colour=blue@tail", "other#quiet#colour=blue#tail",
 "quietly colour=", "x colour=first colour=last", "x colour=longvalue tail", ""
};
static int show(struct seq_file *file,void *unused)
{
 unsigned int i,sample;
 for(i=0;i<ARRAY_SIZE(lines);++i){
  char buffer[8]={};int boolean=find_bool(lines[i],"quiet");
  int length=find_option(lines[i],"colour",buffer,sizeof(buffer));
  seq_printf(file,"case,%u,%d,%d,",i,boolean,length);
  seq_write(file,buffer,strlen(buffer));seq_putc(file,'\n');
 }
 for(sample=0;sample<16;++sample){
  unsigned int call;unsigned long sum=0;u64 begin=ktime_get_ns(),elapsed;
  for(call=0;call<65536;++call)sum+=find_bool(lines[2],"quiet");
  elapsed=ktime_get_ns()-begin;
  seq_printf(file,"cost,cmdline_find_option_bool,%u,65536,%llu,%lu\n",sample,elapsed,sum);
  sum=0;begin=ktime_get_ns();
  for(call=0;call<65536;++call){char buffer[8];sum+=find_option(lines[2],"colour",buffer,sizeof(buffer));}
  elapsed=ktime_get_ns()-begin;
  seq_printf(file,"cost,cmdline_find_option,%u,65536,%llu,%lu\n",sample,elapsed,sum);
 }
 return 0;
}
static int start(void)
{
 find_bool=(void *)bool_address;find_option=(void *)option_address;
 if(!find_bool||!find_option)return -ENOENT;
 return proc_create_single("rt_native_unit",0400,NULL,show)?0:-ENOMEM;
}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
