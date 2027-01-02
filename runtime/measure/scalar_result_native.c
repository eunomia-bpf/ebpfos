// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/uuid.h>
const guid_t *u_guid_result(unsigned choice);
const guid_t *u_guid_forward(unsigned choice);
const unsigned char *u_guid_byte(unsigned choice);
#define BODY __visible notrace __attribute__((__noinline__,optnone,patchable_function_entry(5,0)))
#include "scalar_result_body.h"
NOKPROBE_SYMBOL(u_guid_result);
NOKPROBE_SYMBOL(u_guid_forward);
NOKPROBE_SYMBOL(u_guid_byte);
static const void *const entries[]={u_guid_result,u_guid_forward,u_guid_byte};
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
 const guid_t *(*volatile result)(unsigned)=u_guid_result;
 const guid_t *(*volatile forward)(unsigned)=u_guid_forward;
 const unsigned char *(*volatile byte)(unsigned)=u_guid_byte;
 unsigned i;
 for(i=0;i<16;i++) {
  const guid_t *a=result(i),*b=forward(i);const unsigned char *c=byte(i);
  seq_printf(stream,"%d:%d:%d:%u\n",a==&guid_null,b==&guid_null,c==guid_null.b+i,a->b[15]+b->b[0]+*c);
 }
 return 0;
}
static int open_probe(struct inode *inode,struct file *file){return single_open(file,show,NULL);}
static const struct proc_ops operations={.proc_open=open_probe,.proc_read=seq_read,.proc_lseek=seq_lseek,.proc_release=single_release};
static int __init start(void){return proc_create("u_scalar_results",0444,NULL,&operations)?0:-ENOMEM;}
static void __exit stop(void){remove_proc_entry("u_scalar_results",NULL);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
