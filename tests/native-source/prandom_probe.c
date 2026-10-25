// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/prandom.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/timekeeping.h>
#include "prandom_vectors.h"

static unsigned generation;
module_param(generation,uint,0600);
static u32 (*volatile entry)(struct rnd_state *) = prandom_u32_state;

/* The original Linux selftest's seed setup; no copy of the RNG body. */
static void seed(struct rnd_state *state,u32 value)
{
 state->s1=__seed(value*69069U,2U);
 state->s2=__seed(state->s1*69069U,8U);
 state->s3=__seed(state->s2*69069U,16U);
 state->s4=__seed(state->s3*69069U,128U);
 for(unsigned i=0;i<10;++i)entry(state);
}
static int show(struct seq_file *out,void *unused)
{
 unsigned marker=READ_ONCE(generation);
 for(unsigned i=0;i<ARRAY_SIZE(prandom_vectors);++i){
  struct rnd_state state;u32 actual;
  seed(&state,prandom_vectors[i].seed);
  for(unsigned n=1;n<prandom_vectors[i].iteration;++n)entry(&state);
  actual=entry(&state);
  seq_printf(out,"prandom,%u,%u,%u,%u,%u,%u,%u,%u\n",i,prandom_vectors[i].seed,
   prandom_vectors[i].iteration,actual,state.s1,state.s2,state.s3,state.s4);
 }
 for(unsigned sample=0;sample<16;++sample){
  struct rnd_state state;unsigned long total=0;u64 begin,elapsed;
  seed(&state,12345U);begin=ktime_get_ns();
  for(unsigned call=0;call<65536;++call)total+=entry(&state)^marker;
  elapsed=ktime_get_ns()-begin;
  seq_printf(out,"prandom-batch,%u,%u,%u,%u,%u\n",sample,state.s1,state.s2,state.s3,state.s4);
  seq_printf(out,"cost,prandom_u32_state,%u,65536,%llu,%lu\n",sample,elapsed,total);
 }
 return 0;
}
static int start(void){return proc_create_single("rt_native_unit",0400,NULL,show)?0:-ENOMEM;}
static void finish(void){remove_proc_entry("rt_native_unit",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
