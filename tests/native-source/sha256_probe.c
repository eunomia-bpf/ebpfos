// SPDX-License-Identifier: GPL-2.0-only
/* Call the original Linux entry; the shared journal owns all publication. */
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/timekeeping.h>
#include <crypto/sha2.h>

static unsigned long entry_address;
module_param(entry_address,ulong,0400);
static void (*volatile compress)(struct sha256_block_state *,const u8 *,size_t);
static const u32 initial[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
 0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
static const unsigned int blocks[8]={1,1,1,2,2,3,4,4};

static void inputs(unsigned int index,struct sha256_block_state *state,u8 *data)
{
 unsigned int i;
 for(i=0;i<8;++i)state->h[i]=initial[i]^(index<2?0:0x01010101U*index);
 for(i=0;i<256;++i)data[i]=i*37+index*13;
 if(index<2){
  memset(data,0,256);
  if(index){memcpy(data,"abc",3);data[3]=0x80;data[63]=24;}
  else data[0]=0x80;
 }
}
static int show(struct seq_file *file,void *unused)
{
 struct sha256_block_state state,start;
 u8 data[256];unsigned int index,sample,word,call;
 for(index=0;index<8;++index){
  inputs(index,&state,data);compress(&state,data,blocks[index]);
  seq_printf(file,"digest,%u,%u",index,blocks[index]);
  for(word=0;word<8;++word)seq_printf(file,",%08x",state.h[word]);
  seq_putc(file,'\n');
 }
 inputs(2,&start,data);
 for(sample=0;sample<16;++sample){
  unsigned long sum=0;u64 begin=ktime_get_ns(),elapsed;
  for(call=0;call<65536;++call){state=start;compress(&state,data,1);sum+=state.h[0];}
  elapsed=ktime_get_ns()-begin;
  seq_printf(file,"cost,sha256_blocks_generic,%u,65536,%llu,%lu\n",sample,elapsed,sum);
 }
 return 0;
}
static int start(void)
{
 if(!entry_address)return -EINVAL;
 compress=(void *)entry_address;
 return proc_create_single("rt_native_unit",0400,NULL,show)?0:-ENOMEM;
}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
