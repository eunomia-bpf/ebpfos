/* SPDX-License-Identifier: GPL-2.0-only */
#include "protection_component.h"
extern void RT_PROTECTION_SET(struct vm_area_struct *);
extern _Bool RT_PROTECTION_WANTS(struct vm_area_struct *,pgprot_t);
#ifdef RT_PROTECTION_LAYOUT
#include "protection_layout_types.h"
#if RT_PROTECTION_VARIANT==2
#define rt_protection_owned rt_protection_layout_new.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_protection_record_v2 rt_protection_layout_new __attribute__((section(".data.protection.new")))={.state={.marker=0x50525432}};
#endif
#else
#define rt_protection_owned rt_protection_layout_old.state
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct rt_protection_record rt_protection_layout_old __attribute__((section(".data.protection.old")))={.state={.marker=0x50525432}};
#endif
#endif
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
volatile struct rt_protection_hold rt_protection_hold __attribute__((section(".data.protection.hold")))={0};
#endif
#else
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) && RT_PROTECTION_VARIANT==2
extern struct rt_protection_storage rt_protection_owned;
extern volatile struct rt_protection_hold rt_protection_hold;
#else
struct rt_protection_storage rt_protection_owned __attribute__((section(".data.protection")))={.marker=0x50525432};
volatile struct rt_protection_hold rt_protection_hold __attribute__((section(".data.protection.hold")))={0};
#endif
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_protection_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define wait_loop rt_protection_native_loop
#else
static long (*wait_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long await_return(unsigned ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_protection_hold.stop,0,0))return 1;
 return 0;
}
__attribute__((section("syscall"),used)) int rt_protection_entry(struct rt_protection_request *request)
{
 if(request->pattern>31 || request->feed < -64 || request->feed>64 || request->probe>4)return -22;
 struct rt_protection_storage *s=&rt_protection_owned;
 if(request->reset){s->vma.vm_page_prot.pgprot=request->base^((unsigned long long)request->feed<<32);++s->view.batches;}
 // flags is the writable member of Linux's vm_flags union.
 s->vma.flags.__vma_flags[0]=(request->pattern&15)|((request->pattern&16)?1024:0)|((request->pattern&4)?(15UL<<32):0);
 s->vma.vm_ops=(request->pattern&16)?&s->ops:(void *)0;
 // Both source callbacks remain NULL; their presence is not fabricated.
 s->vma.vm_file=request->probe==0?(void *)0:&s->file;
 s->file.f_mapping=request->probe==1?(void *)0:&s->mapping;
 s->mapping.host=request->probe==2?(void *)0:&s->inode;
 s->inode.i_sb=&s->super;s->super.s_bdi=&s->bdi;
 s->bdi.capabilities=(request->probe==3)?1:0;
 request->before=RT_PROTECTION_VARIANT;
 s->view.flags=s->vma.vm_flags;s->view.initial=s->vma.vm_page_prot.pgprot;
 s->view.capabilities=s->bdi.capabilities;s->view.file_present=s->vma.vm_file!=0;
 s->view.mapping_present=s->file.f_mapping!=0;s->view.host_present=s->mapping.host!=0;
 s->view.ops_present=s->vma.vm_ops!=0;
 s->view.first=RT_PROTECTION_WANTS(&s->vma,s->vma.vm_page_prot);++s->view.calls;
 if(request->hold){__sync_val_compare_and_swap(&rt_protection_hold.entered,0,1);wait_loop(8388608,await_return,(void *)0,0);if(!__sync_val_compare_and_swap(&rt_protection_hold.stop,0,0)){rt_protection_hold.timed_out=1;return -110;}}
 RT_PROTECTION_SET(&s->vma);++s->view.calls;s->view.stored=s->vma.vm_page_prot.pgprot;
 s->view.last=RT_PROTECTION_WANTS(&s->vma,s->vma.vm_page_prot);++s->view.calls;
 request->result=s->view;request->after=RT_PROTECTION_VARIANT;return 0;
}
char rt_protection_license[] __attribute__((section("license"),used))="GPL";
