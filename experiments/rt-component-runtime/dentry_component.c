/* SPDX-License-Identifier: GPL-2.0-only */
#include "dentry_component.h"
extern unsigned RT_DENTRY_CLASSIFY(struct inode *);
extern int RT_DENTRY_DELETE(const struct dentry *);
#ifdef RT_DENTRY_LAYOUT
#include "dentry_layout_types.h"
#if RT_DENTRY_VARIANT==2
#define rt_dentry_owned rt_dentry_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_dentry_record_v2 rt_dentry_layout_new __attribute__((section(".data.dentry.new")))={.state={.marker=0x44454e54}};
#endif
#else
#define rt_dentry_owned rt_dentry_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_dentry_record rt_dentry_layout_old __attribute__((section(".data.dentry.old")))={.state={.marker=0x44454e54}};
#endif
#endif
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_dentry_hold rt_dentry_hold __attribute__((section(".data.dentry.hold")))={0};
#endif
#else
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_DENTRY_VARIANT==2
extern struct rt_dentry_storage rt_dentry_owned;
extern volatile struct rt_dentry_hold rt_dentry_hold;
#else
struct rt_dentry_storage rt_dentry_owned __attribute__((section(".data.dentry")))={.marker=0x44454e54};
volatile struct rt_dentry_hold rt_dentry_hold __attribute__((section(".data.dentry.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_dentry_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_dentry_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_dentry_hold.stop,0,0))return 1;
 return 0;
}
static void reset(unsigned pattern,unsigned long long base)
{
 const unsigned modes[8]={0100000,0040000,0040000,0120000,0140000,0020000,0010000,0060000};
 rt_dentry_owned.proc.pid=&rt_dentry_owned.pid;
 rt_dentry_owned.proc.vfs_inode.i_op=&rt_dentry_owned.operations;
 rt_dentry_owned.dentry.d_inode=&rt_dentry_owned.proc.vfs_inode;
 rt_dentry_owned.proc.vfs_inode.i_mode=modes[pattern]|(base&0777);
 rt_dentry_owned.proc.vfs_inode.i_opflags=pattern>=4?4:0;
 ++rt_dentry_owned.view.batches;
}
static void snapshot(void)
{
 struct rt_dentry_view *v=&rt_dentry_owned.view;
 v->mode=rt_dentry_owned.proc.vfs_inode.i_mode;
 v->iflags=rt_dentry_owned.proc.vfs_inode.i_flags;
 v->opflags=rt_dentry_owned.proc.vfs_inode.i_opflags;
 v->live=rt_dentry_owned.pid.tasks[0].first==&rt_dentry_owned.task;
}
__attribute__((section("syscall"),used)) int rt_dentry_entry(struct rt_dentry_request *request)
{
 if(request->pattern>7 || request->feed < -64 || request->feed>64)return -22;
 if(request->reset)reset(request->pattern,request->base);
 rt_dentry_owned.proc.vfs_inode.i_flags=0x80|((request->feed&1)?2048:0);
 rt_dentry_owned.pid.tasks[0].first=(request->probe&1)?&rt_dentry_owned.task:0;
 rt_dentry_owned.view.null_inode=(request->probe>>1)&1;
 rt_dentry_owned.view.opflags_before=rt_dentry_owned.proc.vfs_inode.i_opflags;
 request->before=RT_DENTRY_VARIANT;
 rt_dentry_owned.view.kind=RT_DENTRY_CLASSIFY(rt_dentry_owned.view.null_inode?0:&rt_dentry_owned.proc.vfs_inode);
 ++rt_dentry_owned.view.calls;snapshot();
 if(request->hold){
  __sync_val_compare_and_swap(&rt_dentry_hold.entered,0,1);wait_loop(8388608,await_return,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_dentry_hold.stop,0,0)){rt_dentry_hold.timed_out=1;return -110;}
 }
 rt_dentry_owned.view.remove=RT_DENTRY_DELETE(&rt_dentry_owned.dentry);
 ++rt_dentry_owned.view.calls;snapshot();request->result=rt_dentry_owned.view;
 request->after=RT_DENTRY_VARIANT;return 0;
}
char rt_dentry_license[] __attribute__((section("license"),used))="GPL";
