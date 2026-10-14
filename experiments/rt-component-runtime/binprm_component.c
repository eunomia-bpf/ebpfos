/* SPDX-License-Identifier: GPL-2.0-only */
#include "binprm_component.h"
#include "binprm_types.h"
#ifndef RT_TIME_VARIANT
#define RT_TIME_VARIANT 1
#endif
#define OFFSET(member) _Static_assert(__builtin_offsetof(struct linux_binprm,member)==SOURCE_OFFSET_linux_binprm_##member,"source BTF member offset")
_Static_assert(sizeof(struct linux_binprm)==SOURCE_SIZE_linux_binprm,"source BTF record extent");
OFFSET(argmin);OFFSET(p);OFFSET(argc);OFFSET(envc);OFFSET(rlim_stack);
#ifdef RT_BINPRM_LAYOUT
#include "binprm_layout_types.h"
#if RT_TIME_VARIANT==2
#define RT_BINPRM_RECORD rt_binprm_record_v2
#define RT_BINPRM_ROOT rt_binprm_layout_new
#define RT_BINPRM_SECTION ".data.binprm.new"
#else
#define RT_BINPRM_RECORD rt_binprm_record
#define RT_BINPRM_ROOT rt_binprm_layout_old
#define RT_BINPRM_SECTION ".data.binprm.old"
#endif
#define rt_binprm_owned RT_BINPRM_ROOT.state
#endif
extern int RT_BINPRM_SOURCE(struct linux_binprm *);
#ifdef RT_BINPRM_LAYOUT
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct RT_BINPRM_RECORD RT_BINPRM_ROOT __attribute__((section(RT_BINPRM_SECTION)))={.state=RT_BINPRM_INITIAL_STATE};
#ifdef RT_BINPRM_OBJECTS
#if RT_TIME_VARIANT==2
struct RT_BINPRM_RECORD rt_binprm_layout_new1 __attribute__((section(RT_BINPRM_SECTION)))={.state=RT_BINPRM_INITIAL_STATE};
struct RT_BINPRM_RECORD rt_binprm_layout_new2 __attribute__((section(RT_BINPRM_SECTION)))={.state=RT_BINPRM_INITIAL_STATE};
#else
struct RT_BINPRM_RECORD rt_binprm_layout_old1 __attribute__((section(RT_BINPRM_SECTION)))={.state=RT_BINPRM_INITIAL_STATE};
struct RT_BINPRM_RECORD rt_binprm_layout_old2 __attribute__((section(RT_BINPRM_SECTION)))={.state=RT_BINPRM_INITIAL_STATE};
#endif
#endif
volatile struct rt_binprm_hold rt_binprm_hold __attribute__((section(".data.binprm.hold")))={0};
#endif
#elif defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_TIME_VARIANT==2
extern struct linux_binprm rt_binprm_owned;
extern volatile struct rt_binprm_hold rt_binprm_hold;
#else
struct linux_binprm rt_binprm_owned __attribute__((section(".data.binprm")))={.argmin=0x12345678UL};
volatile struct rt_binprm_hold rt_binprm_hold __attribute__((section(".data.binprm.hold")))={0};
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_binprm_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define binprm_loop rt_binprm_native_loop
#else
static long (*binprm_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_binprm_hold.stop,0,0))return 1;
 return 0;
}
__attribute__((section("syscall"),used)) int rt_binprm_entry(struct rt_binprm_request *request)
{
#ifdef RT_BINPRM_OBJECTS
 struct linux_binprm *selected=(void *)0;
 if(request->object==0)selected=&RT_BINPRM_ROOT.state;
#if RT_TIME_VARIANT==2
 else if(request->object==1)selected=&rt_binprm_layout_new1.state;
 else if(request->object==2)selected=&rt_binprm_layout_new2.state;
#else
 else if(request->object==1)selected=&rt_binprm_layout_old1.state;
 else if(request->object==2)selected=&rt_binprm_layout_old2.state;
#endif
 if(!selected)return -22;
#undef rt_binprm_owned
#define rt_binprm_owned (*selected)
#endif
#ifdef RT_BINPRM_LAYOUT
 /* Diagnostic: create a valid interior reference so migration must refuse.
  * Both requests return before the controller attempts a closed epoch. */
 if(request->hold==2){rt_binprm_owned.filename=rt_binprm_owned.buf;request->status=rt_binprm_owned.filename==rt_binprm_owned.buf;return 0;}
 if(request->hold==3){rt_binprm_owned.filename=(const char *)0;request->status=rt_binprm_owned.filename!=0;return 0;}
#endif
 request->before=RT_TIME_VARIANT;
 /* Caller input initialization; only the original source updates argmin. */
 rt_binprm_owned.p=request->p;rt_binprm_owned.argc=request->argc;rt_binprm_owned.envc=request->envc;
 rt_binprm_owned.rlim_stack.rlim_cur=request->stack_limit;rt_binprm_owned.rlim_stack.rlim_max=~0UL;
 request->before_argmin=rt_binprm_owned.argmin;request->status=RT_BINPRM_SOURCE(&rt_binprm_owned);
 if(request->hold){
  __sync_val_compare_and_swap(&rt_binprm_hold.entered,0,1);binprm_loop(8388608,await_return,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_binprm_hold.stop,0,0)){rt_binprm_hold.timed_out=1;return -110;}
 }
 request->argmin=rt_binprm_owned.argmin;request->after=RT_TIME_VARIANT;return 0;
}
char rt_binprm_license[] __attribute__((section("license"),used))="GPL";
