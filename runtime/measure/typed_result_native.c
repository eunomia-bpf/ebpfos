// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
const struct file_operations *u_ops_result(unsigned choice);
const struct file_operations *u_ops_forward(unsigned choice);
unsigned u_ops_flags(unsigned choice);
#define BODY __visible notrace __attribute__((__noinline__,optnone,patchable_function_entry(5,0)))
#include "typed_result_body.h"
NOKPROBE_SYMBOL(u_ops_result);
NOKPROBE_SYMBOL(u_ops_forward);
NOKPROBE_SYMBOL(u_ops_flags);
static const void *const entries[]={u_ops_result,u_ops_forward,u_ops_flags};
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4,4,4};
#else
static const u8 offsets[]={0,0,0};
#endif
const void *const *const ebpfos_native_entry_functions=entries;
const u8 *const ebpfos_native_entry_offsets=offsets;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
static int show(struct seq_file *stream,void *unused)
{
 const struct file_operations *(*volatile result)(unsigned)=u_ops_result;
 const struct file_operations *(*volatile forward)(unsigned)=u_ops_forward;
 unsigned(*volatile flags)(unsigned)=u_ops_flags;
 unsigned i;
 for(i=0;i<16;i++) {
  const struct file_operations *a=result(i),*b=forward(i),*expected=i&1 ? &generic_ro_fops : NULL;
  seq_printf(stream,"%d:%d:%d:%d\n",a==expected,b==expected,
   !a || a->llseek==generic_ro_fops.llseek,flags(i)==(expected ? expected->fop_flags : 0));
 }
 return 0;
}
static int open_probe(struct inode *inode,struct file *file){return single_open(file,show,NULL);}
static const struct proc_ops operations={.proc_open=open_probe,.proc_read=seq_read,.proc_lseek=seq_lseek,.proc_release=single_release};
static int __init start(void){return proc_create("u_typed_results",0444,NULL,&operations)?0:-ENOMEM;}
static void __exit stop(void){remove_proc_entry("u_typed_results",NULL);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
