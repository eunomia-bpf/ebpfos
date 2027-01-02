// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
void *u_null_leaf(unsigned choice);
const unsigned long *u_null_forward(unsigned choice);
char *u_null_byte(unsigned choice);
#define BODY __visible notrace __attribute__((__noinline__,optnone,patchable_function_entry(5,0)))
#include "null_result_body.h"
NOKPROBE_SYMBOL(u_null_leaf);
NOKPROBE_SYMBOL(u_null_forward);
NOKPROBE_SYMBOL(u_null_byte);
static const void *const entries[]={u_null_leaf,u_null_forward,u_null_byte};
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
 unsigned i;
 void *(*volatile leaf)(unsigned)=u_null_leaf;
 const unsigned long *(*volatile forward)(unsigned)=u_null_forward;
 char *(*volatile byte)(unsigned)=u_null_byte;
 for(i=0;i<4;i++)seq_printf(stream,"%d:%d:%d\n",leaf(i)==NULL,forward(i)==NULL,byte(i)==NULL);
 return 0;
}
static int open_probe(struct inode *inode,struct file *file){return single_open(file,show,NULL);}
static const struct proc_ops operations={.proc_open=open_probe,.proc_read=seq_read,.proc_lseek=seq_lseek,.proc_release=single_release};
static int __init start(void){return proc_create("u_null_results",0444,NULL,&operations)?0:-ENOMEM;}
static void __exit stop(void){remove_proc_entry("u_null_results",NULL);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
