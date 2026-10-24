// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/timekeeping.h>
#include <linux/uuid.h>
static unsigned long entry_address;
module_param(entry_address,ulong,0400);
static const char inputs[8][37]={
 "00000000-0000-0000-0000-000000000000","12345678-9abc-def0-1234-56789abcdef0",
 "ABCDEF01-2345-6789-ABCD-EF0123456789","ffffffff-ffff-ffff-ffff-ffffffffffff",
 "12345678_9abc-def0-1234-56789abcdef0","g2345678-9abc-def0-1234-56789abcdef0",
 "12345678-9abc-def0-1234-56789abcdefg","short"};
static int show(struct seq_file *out,void *unused)
{
 int (*volatile query)(const char *,uuid_t *)=(void *)entry_address;
 for(unsigned index=0;index<8;++index){
  uuid_t value;guid_t reference;memset(&value,0xa5,sizeof(value));memset(&reference,0xa5,sizeof(reference));
  int error=query(inputs[index],&value),original=guid_parse(inputs[index],&reference);
  seq_printf(out,"uuid,%u,%d,%d,",index,error,original);
  for(unsigned i=0;i<16;++i)seq_printf(out,"%02x",value.b[i]);seq_putc(out,',');
  for(unsigned i=0;i<16;++i)seq_printf(out,"%02x",reference.b[i]);seq_putc(out,'\n');
 }
 for(unsigned sample=0;sample<16;++sample){
  unsigned long total=0;u64 begin=ktime_get_ns();
  for(unsigned call=0;call<65536;++call){uuid_t value;int error=query(inputs[1],&value);total+=error+value.b[0];}
  seq_printf(out,"cost,uuid_parse,%u,65536,%llu,%lu\n",sample,ktime_get_ns()-begin,total);
 }
 return 0;
}
static int start(void){return !entry_address?-EINVAL:proc_create_single("rt_native_unit",0400,NULL,show)?0:-ENOMEM;}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
