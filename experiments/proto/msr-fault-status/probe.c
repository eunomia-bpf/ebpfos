// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/smp.h>
#include <linux/ktime.h>
#include <asm/msr.h>
#include <asm/asm.h>
#include <asm/extable.h>
static unsigned cases,bad;
static noinline u64 instruction(u32 index,int *status){
 u32 low,high;int error;
 asm volatile("1: rdmsr\nxor %0,%0\n2:\n"
 _ASM_EXTABLE_TYPE_REG(1b,2b,EX_TYPE_RDMSR_SAFE,%0)
 :"=r"(error),"=a"(low),"=d"(high):"c"(index));
 *status=error;return ((u64)high<<32)|low;
}
static volatile u64 sink;
static void on_cpu(void *unused){
 unsigned cpu=smp_processor_id(),mode,i;const u32 indexes[]={MSR_GS_BASE,0xffffffff};
 for(mode=0;mode<2;++mode){
  u64 native_value=0,actual,start,elapsed,sum=0;int native_status,status;
  native_status=rdmsrq_safe(indexes[mode],&native_value);actual=instruction(indexes[mode],&status);++cases;
  if(native_status!=status||native_value!=actual||(mode&&(status!=-EIO||actual)))++bad;
  pr_info("PX3_MSR cpu=%u index=%x native_status=%d status=%d native_value=%llx value=%llx\n",cpu,indexes[mode],native_status,status,native_value,actual);
  start=ktime_get_ns();for(i=0;i<1000;++i)sum+=instruction(indexes[mode],&status);
  elapsed=ktime_get_ns()-start;sink=sum;
  pr_info("PX3_MSR_COST cpu=%u invalid=%u calls=1000 ns=%llu last_status=%d\n",cpu,mode,elapsed,status);
 }
}
static int __init start(void){
 unsigned cpu;if(num_online_cpus()!=4)return -EINVAL;
 for_each_online_cpu(cpu){int err=smp_call_function_single(cpu,on_cpu,NULL,1);if(err)return err;}
 pr_info("PX3_MSR_DONE cases=%u mismatches=%u\n",cases,bad);return bad?-EINVAL:0;
}
static void __exit stop(void){}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");MODULE_DESCRIPTION("Native safe RDMSR fault-status prototype");
