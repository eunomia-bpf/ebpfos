// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/delay.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#define TARGET __used __visible noinline
TARGET unsigned long scalar_context_u64(unsigned long *value) { return ++*value; }
TARGET unsigned scalar_context_u32(unsigned *value) { return ++*value; }
TARGET unsigned short scalar_context_u16(unsigned short *value) { return ++*value; }
TARGET unsigned char scalar_context_u8(unsigned char *value) { return ++*value; }
TARGET unsigned long scalar_context_const(const unsigned long *value) { return *value; }
TARGET unsigned long scalar_context_void(void *value) { return *(unsigned long *)value; }
struct scalar_context_record { unsigned long value; };
TARGET unsigned long scalar_context_record(struct scalar_context_record *value) { return ++value->value; }
TARGET unsigned long scalar_context_pointer(unsigned long **value) { return **value; }
TARGET unsigned long scalar_context_user(unsigned long __attribute__((btf_type_tag("user"))) *value) { return *value; }
TARGET unsigned long scalar_context_nullable(unsigned long *value__nullable) { return value__nullable ? ++*value__nullable : 0; }
/* Positive dynamic-publication controls use ordinary INTEGER return ABIs.
 * Reserve the real five-byte x86 NOP even when FUNCTION_TRACER is disabled. */
#define PATCHED TARGET __attribute__((patchable_function_entry(5,0)))
struct scalar_context_pair { unsigned long low, high; };
static unsigned long native_calls;
static int hold, ready;
module_param(hold,int,0600);
module_param(ready,int,0400);
PATCHED unsigned long scalar_context_body(unsigned long value)
{ ++native_calls;return value+1; }
PATCHED struct scalar_context_pair scalar_context_pair(unsigned long value)
{ asm volatile("" : "+r"(value));return (struct scalar_context_pair){value+3,value+0x123456789abcdefUL}; }
__bpf_kfunc_start_defs();
__bpf_kfunc unsigned long scalar_context_wait(unsigned long value)
{
 WRITE_ONCE(ready,1);
 while(READ_ONCE(hold)) msleep(10);
 WRITE_ONCE(ready,0);
 return value+101;
}
__bpf_kfunc unsigned long scalar_context_clobber(void)
{ asm volatile("xor %%edx,%%edx" : : : "rdx");return 42; }
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(scalar_context_kfuncs)
BTF_ID_FLAGS(func,scalar_context_wait,KF_SLEEPABLE)
BTF_ID_FLAGS(func,scalar_context_clobber)
BTF_KFUNCS_END(scalar_context_kfuncs)
static const struct btf_kfunc_id_set scalar_context_set={
 .owner=THIS_MODULE,.set=&scalar_context_kfuncs};
BTF_KFUNCS_START(scalar_context_sleepable_entries)
BTF_ID_FLAGS(func,scalar_context_body,KF_SLEEPABLE)
BTF_KFUNCS_END(scalar_context_sleepable_entries)
static const struct btf_kfunc_id_set scalar_context_sleepable_set={
 .owner=THIS_MODULE,.set=&scalar_context_sleepable_entries};
static int trampoline_show(struct seq_file *stream,void *unused)
{
 unsigned long value=scalar_context_body(7);
 struct scalar_context_pair pair=scalar_context_pair(11);
 unsigned long body_bytes=0,pair_bytes=0;
 memcpy(&body_bytes,(void *)scalar_context_body,5);
 memcpy(&pair_bytes,(void *)scalar_context_pair,5);
 seq_printf(stream,"%lu %lu %lu %lu %lx %lx%c",value,pair.low,pair.high,native_calls,
            body_bytes,pair_bytes,10);
 return 0;
}
static int trampoline_open(struct inode *inode,struct file *file)
{ return single_open(file,trampoline_show,NULL); }
static const struct proc_ops trampoline_ops={.proc_open=trampoline_open,
 .proc_read=seq_read,.proc_lseek=seq_lseek,.proc_release=single_release};
static int show(struct seq_file *stream,void *unused)
{
 unsigned long a=0;unsigned b=0;unsigned short c=0;unsigned char d=0;
 unsigned long ra=scalar_context_u64(&a);unsigned rb=scalar_context_u32(&b);
 unsigned short rc=scalar_context_u16(&c);unsigned char rd=scalar_context_u8(&d);
 seq_printf(stream,"%lu %u %u %u\n",ra,rb,rc,rd);
 return 0;
}
static int open_probe(struct inode *inode,struct file *file) { return single_open(file,show,NULL); }
static const struct proc_ops operations={.proc_open=open_probe,.proc_read=seq_read,.proc_lseek=seq_lseek,.proc_release=single_release};
static int __init start(void)
{
 int error=register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING,&scalar_context_set);
 if(error)return error;
 error=register_btf_fmodret_id_set(&scalar_context_sleepable_set);
 if(error)return error;
 if(!proc_create("scalar_context",0444,NULL,&operations))return -ENOMEM;
 if(!proc_create("scalar_context_trampoline",0444,NULL,&trampoline_ops)) {
  remove_proc_entry("scalar_context",NULL);return -ENOMEM;
 }
 return 0;
}
static void __exit stop(void) { remove_proc_entry("scalar_context",NULL);remove_proc_entry("scalar_context_trampoline",NULL); }
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
