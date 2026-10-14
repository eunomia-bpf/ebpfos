/* SPDX-License-Identifier: GPL-2.0-only */
#include "fileref_component.h"
extern int RT_FILEREF_INIT(struct file *,int,const struct cred *);
extern _Bool RT_FILEREF_PUT(file_ref_t *,unsigned long);
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_FILEREF_VARIANT==2
extern struct rt_fileref_storage rt_fileref_owned;
#else
struct rt_fileref_storage rt_fileref_owned __attribute__((section(".data.fileref")))={.marker=0x46494c32};
#endif
#ifdef RT_FILEREF_LAYOUT
#include "fileref_layout_types.h"
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_fileref_hold rt_fileref_hold __attribute__((section(".data.fileref.hold")))={0};
#endif
#if RT_FILEREF_VARIANT==2
#define RT_FILEREF_LIVE rt_fileref_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_fileref_record_v2 rt_fileref_layout_new __attribute__((section(".data.fileref.new")))={.state={.marker=0x52454632}};
#endif
#else
#define RT_FILEREF_LIVE rt_fileref_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_fileref_record rt_fileref_layout_old __attribute__((section(".data.fileref.old")))={.state={.marker=0x52454632}};
#endif
#endif
#else
#if !defined(EBPFOS_LOAD_NATIVE_ORACLE) || RT_FILEREF_VARIANT!=2
volatile struct rt_fileref_hold rt_fileref_hold __attribute__((section(".data.fileref.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_fileref_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_fileref_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_fileref_hold.stop,0,0))return 1;
 return 0;
}
__attribute__((section("syscall"),used)) int rt_fileref_entry(struct rt_fileref_request *request)
{
 if(request->pattern>31 || request->feed < -64 || request->feed>64 || request->probe>4)return -22;
 struct rt_fileref_storage *s=&rt_fileref_owned;
#ifdef RT_FILEREF_LAYOUT
 struct rt_fileref_view *view=&RT_FILEREF_LIVE.view;
 RT_FILEREF_LIVE.target=&RT_FILEREF_LIVE.reference;
 RT_FILEREF_LIVE.const_target=&RT_FILEREF_LIVE.reference;
 RT_FILEREF_LIVE.opaque_target=&RT_FILEREF_LIVE.reference;
 RT_FILEREF_LIVE.anchor=&RT_FILEREF_LIVE.reference;
 file_ref_t *reference=RT_FILEREF_LIVE.target;
 if(!reference)return -22;
#else
 struct rt_fileref_view *view=&s->view;
 file_ref_t *reference=&s->file.f_ref;
#endif
 if(request->reset){s->creds[0].usage.counter=100+(request->base&1023);s->creds[1].usage.counter=200+(request->base&1023);s->creds[0].non_rcu=1;s->creds[1].non_rcu=1;++view->batches;}
 s->anchor=&s->creds[0];
 const struct cred *credential=request->probe==4?(void *)0:&s->creds[request->probe&1];
 int flags=(int)((request->base&0xffff0000UL)|(request->pattern<<4)|request->probe);
 request->before=RT_FILEREF_VARIANT;
 // The original source returns int, but no caller here consumes that result.
 RT_FILEREF_INIT(&s->file,flags,credential);++view->calls;
 view->flags=s->file.f_flags;view->mode=s->file.f_mode;view->cred0=s->creds[0].usage.counter;view->cred1=s->creds[1].usage.counter;view->selected=credential?(request->probe&1)+1:0;view->initialized_count=s->file.f_ref.refcnt.counter;
 if(request->hold){__sync_val_compare_and_swap(&rt_fileref_hold.entered,0,1);wait_loop(8388608,await_return,(void *)0,0);if(!__sync_val_compare_and_swap(&rt_fileref_hold.stop,0,0)){rt_fileref_hold.timed_out=1;return -110;}}
 // The caller supplies a reference count after decrement, as Linux file_ref_put does.
 unsigned long count,cnt;
 switch(request->pattern&7){
 case 0:count=~0UL;break;
 case 1:count=0;break;
 case 2:count=5;break;
 case 3:count=0x8000000000000000UL;break;
 case 4:count=0xbfffffffffffffffUL;break;
 case 5:count=0xc000000000000000UL;break;
 case 6:count=0xe000000000000000UL;break;
 default:count=~1UL;break;
 }
 cnt=count;if((request->pattern&7)==1 || (request->pattern&7)==2)cnt=~0UL;
 if((request->pattern&7)==7)count=0;
 reference->refcnt.counter=count;
 view->first=RT_FILEREF_PUT(reference,cnt);++view->calls;view->before_count=reference->refcnt.counter;
 view->last=RT_FILEREF_PUT(reference,cnt);++view->calls;view->after_count=reference->refcnt.counter;
 request->result=*view;request->after=RT_FILEREF_VARIANT;return 0;
}
char rt_fileref_license[] __attribute__((section("license"),used))="GPL";
