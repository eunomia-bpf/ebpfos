// SPDX-License-Identifier: GPL-2.0-only
/* Ordinary module callers of the original Linux entries, with no link policy. */
#include <linux/module.h>
#include <linux/lcm.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/timekeeping.h>
#ifdef RT_UNIT_LOGS
#include <linux/int_log.h>
static unsigned int (*volatile call_log2)(u32)=intlog2;
static unsigned int (*volatile call_log10)(u32)=intlog10;
#endif

/* The source declares both functions const. Volatile pointers keep actual
 * calls in the measured loops instead of hoisting one pure call out of each. */
#ifdef RT_UNIT_CONSTANT
static unsigned long entry_address;
module_param(entry_address,ulong,0400);
static unsigned int (*volatile call_entry)(void);
#else
static unsigned long (*volatile call_lcm)(unsigned long,unsigned long)=lcm;
static unsigned long (*volatile call_nonzero)(unsigned long,unsigned long)=lcm_not_zero;
#endif

static int show(struct seq_file *file, void *unused)
{
#ifdef RT_UNIT_CONSTANT
 unsigned int i,sample;
 for (i=0;i<8;++i)seq_printf(file,"constant,%u,%u\n",i,call_entry());
 for (sample=0;sample<16;++sample) {
  unsigned long sum=0;unsigned int call;u64 begin=ktime_get_ns(),elapsed;
  for (call=0;call<65536;++call)sum+=call_entry();
  elapsed=ktime_get_ns()-begin;
  seq_printf(file,"cost,entry,%u,65536,%llu,%lu\n",sample,elapsed,sum);
 }
#else
 static const unsigned long inputs[][2] = {
  {0,0},{0,9},{9,0},{6,8},{21,14},{1000,64},{17,19},{65535,51}
 };
 unsigned int i, sample;
 for (i=0;i<ARRAY_SIZE(inputs);++i) {
  unsigned long a=inputs[i][0], b=inputs[i][1];
  seq_printf(file,"case,%lu,%lu,%lu,%lu\n",a,b,lcm(a,b),lcm_not_zero(a,b));
 }
#ifdef RT_UNIT_LOGS
 for (i=0;i<32;++i)
  seq_printf(file,"log,%u,%u,%u\n",i,intlog2(1U<<i),intlog10(1U<<i));
#endif
 for (sample=0;sample<16;++sample) {
  unsigned long sum=0;
  unsigned int call;
  u64 begin=ktime_get_ns(), elapsed;
  for (call=0;call<65536;++call) sum+=call_lcm(6,8);
  elapsed=ktime_get_ns()-begin;
  seq_printf(file,"cost,lcm,%u,65536,%llu,%lu\n",sample,elapsed,sum);
  sum=0;begin=ktime_get_ns();
  for (call=0;call<65536;++call) sum+=call_nonzero(6,8);
  elapsed=ktime_get_ns()-begin;
  seq_printf(file,"cost,lcm_not_zero,%u,65536,%llu,%lu\n",sample,elapsed,sum);
#ifdef RT_UNIT_LOGS
  sum=0;begin=ktime_get_ns();
  for (call=0;call<65536;++call) sum+=call_log2(8);
  elapsed=ktime_get_ns()-begin;
  seq_printf(file,"cost,intlog2,%u,65536,%llu,%lu\n",sample,elapsed,sum);
  sum=0;begin=ktime_get_ns();
  for (call=0;call<65536;++call) sum+=call_log10(8);
  elapsed=ktime_get_ns()-begin;
  seq_printf(file,"cost,intlog10,%u,65536,%llu,%lu\n",sample,elapsed,sum);
#endif
 }
#endif
 return 0;
}
static int start(void)
{
#ifdef RT_UNIT_CONSTANT
 if(!entry_address)return -EINVAL;
 call_entry=(void *)entry_address;
#endif
 return proc_create_single("rt_native_unit",0400,NULL,show)?0:-ENOMEM;
}
static void finish(void) {remove_proc_entry("rt_native_unit",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
