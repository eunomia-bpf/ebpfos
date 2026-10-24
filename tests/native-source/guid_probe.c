// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/timekeeping.h>
#include <linux/acpi.h>
#include <linux/uuid.h>
static unsigned long entry_address,osc_address,handshake_address;
module_param(entry_address,ulong,0400);module_param(osc_address,ulong,0400);module_param(handshake_address,ulong,0400);
static const char inputs[8][37]={
 "00000000-0000-0000-0000-000000000000","12345678-9abc-def0-1234-56789abcdef0",
 "ABCDEF01-2345-6789-ABCD-EF0123456789","ffffffff-ffff-ffff-ffff-ffffffffffff",
 "12345678_9abc-def0-1234-56789abcdef0","g2345678-9abc-def0-1234-56789abcdef0",
 "12345678-9abc-def0-1234-56789abcdefg","short"};
static int show(struct seq_file *out,void *unused)
{
 int (*volatile query)(const char *,guid_t *)=(void *)entry_address;
 acpi_status (*volatile osc)(acpi_handle,struct acpi_osc_context *)=(void *)osc_address;
#ifdef RT_GUID_PUBLIC_BASELINE
 seq_puts(out,"guid-probe,2\n");
#else
 int (*volatile handshake)(acpi_handle,const char *,int,u32 *,size_t)=(void *)handshake_address;
 seq_puts(out,"guid-probe,3\n");
#endif
 for(unsigned index=0;index<8;++index){
  guid_t value;uuid_t reference;memset(&value,0xa5,sizeof(value));memset(&reference,0xa5,sizeof(reference));
  int error=query(inputs[index],&value),original=uuid_parse(inputs[index],&reference);
  seq_printf(out,"guid,%u,%d,%d,",index,error,original);
  for(unsigned i=0;i<16;++i)seq_printf(out,"%02x",value.b[i]);seq_putc(out,',');
  for(unsigned i=0;i<16;++i)seq_printf(out,"%02x",reference.b[i]);seq_putc(out,'\n');
 }
 for(unsigned index=0;index<8;++index){
  u32 cap[2]={0x55aa55aa,0xa5a5a5a5};
  struct acpi_osc_context context={.uuid_str=(char *)inputs[index<4?4:index-4],.rev=1,
   .cap={index==2?4:sizeof(cap),index==1?NULL:cap},.ret={42,(void *)0x1234}};
  acpi_status status=osc(NULL,index==0?NULL:&context);
  seq_printf(out,"osc,%u,%u,%u,%u,%u\n",index,status,cap[0],cap[1],context.ret.length==42&&context.ret.pointer==(void *)0x1234);
 }
#ifndef RT_GUID_PUBLIC_BASELINE
 for(unsigned index=0;index<8;++index){
  u32 cap[2]={0x55aa55aa,0xa5a5a5a5};
  int error=handshake(NULL,inputs[index<3?4:(index-3)%4],1,index==0?NULL:cap,index==1?1:2);
  seq_printf(out,"handshake,%u,%d,%u,%u\n",index,error,cap[0],cap[1]);
 }
#endif
 for(unsigned sample=0;sample<16;++sample){
  unsigned long total=0;u64 begin=ktime_get_ns();
  for(unsigned call=0;call<65536;++call){guid_t value;int error=query(inputs[1],&value);total+=error+value.b[0];}
  seq_printf(out,"cost,guid_parse,%u,65536,%llu,%lu\n",sample,ktime_get_ns()-begin,total);
 }
 return 0;
}
static int start(void){return !entry_address||!osc_address||!handshake_address?-EINVAL:proc_create_single("rt_native_unit",0400,NULL,show)?0:-ENOMEM;}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
