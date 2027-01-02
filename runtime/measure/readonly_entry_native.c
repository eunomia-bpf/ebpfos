// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/kprobes.h>
extern const char hex_asc[17],hex_asc_upper[17];
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
const char *u_readonly_result(unsigned choice);
const char *u_readonly_forward(unsigned choice);
#define ENTRY_BODY __visible notrace __attribute__((__noinline__,optnone,patchable_function_entry(5,0)))
#include "readonly_entry_body.h"
NOKPROBE_SYMBOL(u_readonly_result);
NOKPROBE_SYMBOL(u_readonly_forward);
static const void *const entries[]={u_readonly_result,u_readonly_forward};
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4,4};
#else
static const u8 offsets[]={0,0};
#endif
const void *const *const ebpfos_native_entry_functions=entries;
const u8 *const ebpfos_native_entry_offsets=offsets;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);

static int show(struct seq_file *stream,void *unused)
{
 unsigned i;
 for(i=0;i<
#ifdef BOUNDED_OFFSET
 32
#else
 4
#endif
 ;++i) {
  const char *a=u_readonly_result(i),*b=u_readonly_forward(i);
  const char *expected=i&1 ? hex_asc_upper : hex_asc;
  unsigned offset=
#ifdef BOUNDED_OFFSET
   i&15;
#else
   10;
#endif
  seq_printf(stream,"%u:%u:%d:%d\n",(unsigned char)a[0],(unsigned char)b[0],a==expected,b==expected+offset);
 }
 return 0;
}
static int open_probe(struct inode *inode,struct file *file){return single_open(file,show,NULL);}
static const struct proc_ops operations={.proc_open=open_probe,.proc_read=seq_read,.proc_lseek=seq_lseek,.proc_release=single_release};
static int __init start(void){return proc_create("u_readonly_result",0444,NULL,&operations)?0:-ENOMEM;}
static void __exit stop(void){remove_proc_entry("u_readonly_result",NULL);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
