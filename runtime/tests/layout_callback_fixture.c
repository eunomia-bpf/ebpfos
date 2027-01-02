// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/slab.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>
#include <linux/kprobes.h>
extern unsigned long cb_release_a(unsigned long),cb_release_b(unsigned long);
extern void cb_dispose_a(void *),cb_dispose_b(void *),cb_invoke(void (*)(void *),void *);
static const void *const entries[]={cb_dispose_a,cb_dispose_b,cb_invoke,cb_release_a,cb_release_b};
const void *const *const ebpfos_native_entry_functions=entries;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[ARRAY_SIZE(entries)]={4,4,4,4,4};
#else
static const u8 offsets[ARRAY_SIZE(entries)]={};
#endif
const u8 *const ebpfos_native_entry_offsets=offsets;
NOKPROBE_SYMBOL(cb_dispose_a);NOKPROBE_SYMBOL(cb_dispose_b);NOKPROBE_SYMBOL(cb_invoke);
NOKPROBE_SYMBOL(cb_release_a);NOKPROBE_SYMBOL(cb_release_b);
static unsigned long events[2];
void *cb_allocate(unsigned long) __attribute__((__malloc__,alloc_size(1)));
void cb_observe(void *,unsigned long,unsigned long);
void *cb_allocate(unsigned long bytes) {return kmalloc(bytes,GFP_KERNEL);}
void cb_observe(void *p,unsigned long delta,unsigned long which)
{events[which]+=delta;kfree(p);}
static ssize_t sample(struct file *file,char __user *out,size_t bytes,loff_t *offset)
{
 char text[80];int length;
 if(*offset)return 0;
 events[0]=events[1]=0;
 if(cb_release_a(3)!=3||cb_release_b(7)!=7)return -EINVAL;
 length=scnprintf(text,sizeof(text),"%lu %lu\n",events[0],events[1]);
 return simple_read_from_buffer(out,bytes,offset,text,length);
}
static const struct proc_ops operations={.proc_read=sample};
static int __init start(void)
{return proc_create("layout_callbacks",0444,NULL,&operations)?0:-ENOMEM;}
static void __exit finish(void) {remove_proc_entry("layout_callbacks",NULL);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Source-derived callback publication and lifetime controls");
