// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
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
static int __init start(void) { return proc_create("scalar_context",0444,NULL,&operations)?0:-ENOMEM; }
static void __exit stop(void) { remove_proc_entry("scalar_context",NULL); }
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
