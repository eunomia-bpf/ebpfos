/* SPDX-License-Identifier: GPL-2.0-only */
#include "vma_component.h"
extern void RT_VMA_ACCOUNT(struct mm_struct *,unsigned long,long);
extern _Bool RT_VMA_LEFT(struct vma_merge_struct *);
extern _Bool RT_VMA_RIGHT(struct vma_merge_struct *,_Bool);
extern _Bool RT_VMA_ANON(struct vma_merge_struct *,_Bool);
#ifdef RT_VMA_LAYOUT
#include "vma_layout_types.h"
#if RT_VMA_VARIANT==2
#define rt_vma_owned rt_vma_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_vma_record_v2 rt_vma_layout_new __attribute__((section(".data.vma.new")))={.state={.mm={.total_vm=~0UL-3,.data_vm=17,.exec_vm=29,.stack_vm=37},.view={.total_vm=~0UL-3,.data_vm=17,.exec_vm=29,.stack_vm=37},.marker=0x564d4134}};
#endif
#else
#define rt_vma_owned rt_vma_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_vma_record rt_vma_layout_old __attribute__((section(".data.vma.old")))={.state={.mm={.total_vm=~0UL-3,.data_vm=17,.exec_vm=29,.stack_vm=37},.view={.total_vm=~0UL-3,.data_vm=17,.exec_vm=29,.stack_vm=37},.marker=0x564d4134}};
#endif
#endif
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_vma_hold rt_vma_hold __attribute__((section(".data.vma.hold")))={0};
#endif
#else
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_VMA_VARIANT==2
extern struct rt_vma_storage rt_vma_owned;
extern volatile struct rt_vma_hold rt_vma_hold;
#else
struct rt_vma_storage rt_vma_owned __attribute__((section(".data.vma")))={.mm={.total_vm=~0UL-3,.data_vm=17,.exec_vm=29,.stack_vm=37},.view={.total_vm=~0UL-3,.data_vm=17,.exec_vm=29,.stack_vm=37},.marker=0x564d4134};
volatile struct rt_vma_hold rt_vma_hold __attribute__((section(".data.vma.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_vma_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_vma_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_vma_hold.stop,0,0))return 1;
 return 0;
}
static void chain(unsigned index,unsigned length)
{
 struct list_head *head=&rt_vma_owned.vmas[index].anon_vma_chain;
 struct anon_vma_chain *a=&rt_vma_owned.chains[index][0],*z=&rt_vma_owned.chains[index][1];
 a->vma=z->vma=&rt_vma_owned.vmas[index];
 a->anon_vma=z->anon_vma=rt_vma_owned.vmas[index].anon_vma;
 head->next=length?&a->same_vma:head;head->prev=length==2?&z->same_vma:length?&a->same_vma:head;
 a->same_vma.prev=head;a->same_vma.next=length==2?&z->same_vma:head;
 z->same_vma.prev=&a->same_vma;z->same_vma.next=head;
}
static void reset(unsigned pattern,unsigned long long base)
{
 struct vma_merge_struct *m=&rt_vma_owned.merge;
 unsigned long start=(base&~4095ULL)+4096;
 m->mm=&rt_vma_owned.mm;m->prev=&rt_vma_owned.vmas[0];m->next=&rt_vma_owned.vmas[1];m->middle=0;m->copied_from=0;m->anon_vma=0;
 m->start=start;m->end=start+8192;m->pgoff=base&255;m->vm_flags=pattern==10?2:pattern==11?2048:0;
 #pragma clang loop unroll(full)
 for(unsigned i=0;i<4;++i){rt_vma_owned.vmas[i].vm_mm=&rt_vma_owned.mm;rt_vma_owned.vmas[i].anon_vma=0;rt_vma_owned.vmas[i].vm_start=start;rt_vma_owned.vmas[i].vm_end=start+8192;rt_vma_owned.vmas[i].vm_pgoff=m->pgoff;}
 m->prev->vm_start=start-4096;m->prev->vm_end=start+(pattern==8?4096:0);m->prev->vm_pgoff=m->pgoff-1+(pattern==12);
 m->next->vm_start=m->end+(pattern==9?4096:0);m->next->vm_end=m->end+4096;m->next->vm_pgoff=m->pgoff+2+(pattern==13);
 if(pattern==1){m->anon_vma=&rt_vma_owned.anon[0];m->prev->anon_vma=m->next->anon_vma=m->anon_vma;}
 if(pattern==2 || pattern==3){m->anon_vma=&rt_vma_owned.anon[0];m->middle=&rt_vma_owned.vmas[2];m->middle->anon_vma=m->anon_vma;}
 if(pattern==4 || pattern==5)m->prev->anon_vma=m->next->anon_vma=&rt_vma_owned.anon[0];
 if(pattern==4)m->next->anon_vma=&rt_vma_owned.anon[1];
 if(pattern==6 || pattern==7){m->anon_vma=&rt_vma_owned.anon[0];m->prev->anon_vma=&rt_vma_owned.anon[pattern==6];m->next->anon_vma=&rt_vma_owned.anon[pattern==7];}
 if(pattern>=14){m->anon_vma=&rt_vma_owned.anon[0];m->copied_from=&rt_vma_owned.vmas[3];m->copied_from->anon_vma=m->anon_vma;}
 #pragma clang loop unroll(full)
 for(unsigned i=0;i<4;++i)chain(i,(pattern==3&&i==2)||(pattern==5&&i==0)||(pattern==14&&i==3)?2:rt_vma_owned.vmas[i].anon_vma?1:0);
 ++rt_vma_owned.view.batches;rt_vma_owned.view.pattern=pattern;
}
static void snapshot(void)
{
 struct rt_vma_view *v=&rt_vma_owned.view;
 v->total_vm=rt_vma_owned.mm.total_vm;v->data_vm=rt_vma_owned.mm.data_vm;v->exec_vm=rt_vma_owned.mm.exec_vm;v->stack_vm=rt_vma_owned.mm.stack_vm;
}
__attribute__((section("syscall"),used)) int rt_vma_entry(struct rt_vma_request *request)
{
 if(request->pattern>15 || request->feed < -64 || request->feed>64)return -22;
 if(request->reset)reset(request->pattern,request->base);
 const unsigned flags[8]={0,4,2,256,6,258,10,260};rt_vma_owned.view.account_flags=flags[request->probe&7];
 request->before=RT_VMA_VARIANT;
 RT_VMA_ACCOUNT(&rt_vma_owned.mm,rt_vma_owned.view.account_flags,request->feed);++rt_vma_owned.view.calls;snapshot();
 rt_vma_owned.view.left=RT_VMA_LEFT(&rt_vma_owned.merge);++rt_vma_owned.view.calls;
 if(request->hold){__sync_val_compare_and_swap(&rt_vma_hold.entered,0,1);wait_loop(8388608,await_return,(void *)0,0);if(!__sync_val_compare_and_swap(&rt_vma_hold.stop,0,0)){rt_vma_hold.timed_out=1;return -110;}}
 rt_vma_owned.view.right=RT_VMA_RIGHT(&rt_vma_owned.merge,rt_vma_owned.view.left);++rt_vma_owned.view.calls;
 rt_vma_owned.view.anon_left=RT_VMA_ANON(&rt_vma_owned.merge,0);++rt_vma_owned.view.calls;
 rt_vma_owned.view.anon_right=RT_VMA_ANON(&rt_vma_owned.merge,1);++rt_vma_owned.view.calls;
 request->result=rt_vma_owned.view;request->after=RT_VMA_VARIANT;return 0;
}
char rt_vma_license[] __attribute__((section("license"),used))="GPL";
