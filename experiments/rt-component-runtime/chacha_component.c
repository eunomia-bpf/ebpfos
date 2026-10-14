/* SPDX-License-Identifier: GPL-2.0-only */
#include "chacha_component.h"
extern void RT_CHACHA_SOURCE(struct chacha_state *,unsigned char *,int);
#ifdef RT_CHACHA_LAYOUT
#include "chacha_layout_types.h"
#if RT_CHACHA_VARIANT==2
#define RT_CHACHA_OWNED rt_chacha_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_chacha_record_v2 rt_chacha_layout_new __attribute__((section(".data.chacha.new")))={.reserved=0,.state={.x=RT_CHACHA_INITIAL_WORDS}};
#endif
#else
#define RT_CHACHA_OWNED rt_chacha_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_chacha_record rt_chacha_layout_old __attribute__((section(".data.chacha.old")))={.state={.x=RT_CHACHA_INITIAL_WORDS}};
#endif
#endif
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_chacha_hold rt_chacha_hold __attribute__((section(".data.chacha.hold")))={0};
#endif
#else
#define RT_CHACHA_OWNED rt_chacha_owned
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_CHACHA_VARIANT==2
extern struct chacha_state rt_chacha_owned;
extern volatile struct rt_chacha_hold rt_chacha_hold;
#else
/* Public deterministic test input, never a key or an entropy source. */
struct chacha_state rt_chacha_owned __attribute__((section(".data.chacha")))={
 {0x61707865,0x3320646e,0x79622d32,0x6b206574,0x03020100,0x07060504,
  0x0b0a0908,0x0f0e0d0c,0x13121110,0x17161514,0x1b1a1918,0x1f1e1d1c,
  0xfffffffc,0x09000000,0x4a000000,0}};
volatile struct rt_chacha_hold rt_chacha_hold __attribute__((section(".data.chacha.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_chacha_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_chacha_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_chacha_hold.stop,0,0))return 1;
 return 0;
}
__attribute__((section("syscall"),used)) int rt_chacha_entry(struct rt_chacha_request *request)
{
 const unsigned rounds=request->rounds;
 if(rounds!=12 && rounds!=20)return -22;
 request->before=RT_CHACHA_VARIANT;
 RT_CHACHA_SOURCE(&RT_CHACHA_OWNED,request->first,rounds);
 if(request->hold){
  __sync_val_compare_and_swap(&rt_chacha_hold.entered,0,1);
  wait_loop(8388608,await_return,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_chacha_hold.stop,0,0)){rt_chacha_hold.timed_out=1;return -110;}
 }
 RT_CHACHA_SOURCE(&RT_CHACHA_OWNED,request->second,rounds);
 request->result=RT_CHACHA_OWNED;
 request->after=RT_CHACHA_VARIANT;
 return 0;
}
char rt_chacha_license[] __attribute__((section("license"),used))="GPL";
