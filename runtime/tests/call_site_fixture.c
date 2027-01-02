// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Task-context fixture for direct calls to an unpadded component entry. */
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/delay.h>
#include <linux/proc_fs.h>
#include <linux/uaccess.h>
#ifdef V_CALL_SITE_NOTRACE
#define SITE_CONTEXT notrace
#define SITE_TEXT ".text"
#else
#define SITE_CONTEXT noinstr
#define SITE_TEXT ".noinstr.text"
#endif
#define BODY __attribute__((__noinline__,optnone)) __visible
#define ENTRY BODY __attribute__((patchable_function_entry(5,0))) notrace
static int hold, ready;
module_param(hold,int,0600);module_param(ready,int,0400);
SITE_CONTEXT BODY long site_short_target(long value) { return value + 600; }
SITE_CONTEXT BODY long site_prefixed_target(long value) { return value + 700; }
/* Valid instructions that cannot use the five-byte transaction. Each target
 * also has an ordinary caller: accepting only that caller would be partial. */
BODY long site_short_user(long value) { return site_short_target(value) + 1; }
BODY long site_prefixed_user(long value) { return site_prefixed_target(value) + 1; }
asm(".pushsection " SITE_TEXT ",\"ax\"\n.global site_short_tail\n.type site_short_tail,@function\n"
    "site_short_tail:\n.byte 0xf3,0x0f,0x1e,0xfa,0xeb\n.byte site_short_target-.-1\n"
    ".size site_short_tail,.-site_short_tail\n"
    ".global site_prefixed_tail\n.type site_prefixed_tail,@function\n"
    "site_prefixed_tail:\n.byte 0xf3,0x0f,0x1e,0xfa,0x2e,0xe9\n.long site_prefixed_target-.-4\n"
    ".size site_prefixed_tail,.-site_prefixed_tail\n.popsection\n");
SITE_CONTEXT BODY long site_exported(long value) { return value + 500; }
EXPORT_SYMBOL_GPL(site_exported);
SITE_CONTEXT BODY long site_target_a(long value) { return value + 1; }
SITE_CONTEXT BODY long site_version_a1(long value) { return value + 101; }
SITE_CONTEXT BODY long site_version_a2(long value) { return value + 1001; }
BODY long site_instrumented(long value) { return value + 999; }
ENTRY long site_target_b(long value) { return value + 2; }
BODY long site_version_b1(long value) { return value + 202; }
BODY long site_version_b2(long value) { return value + 2002; }
BODY long site_bad(void) { return 0; }
static noinline long caller_one(long value)
{
 if(READ_ONCE(hold)){WRITE_ONCE(ready,1);while(READ_ONCE(hold))msleep(10);WRITE_ONCE(ready,0);}
 return site_target_a(value) + 10;
}
static noinline long caller_two(long value) { return site_target_a(value) + 20; }
/* An assembly tail caller supplies an ordinary compiler-readable FUNC range.
 * The linker decodes its E9, and preserves the original tail-call convention. */
extern long site_tail(long);
asm(".pushsection .text,\"ax\"\n.global site_tail\n.type site_tail,@function\n"
    "site_tail:\n.byte 0xf3,0x0f,0x1e,0xfa\njmp site_target_a\n"
    ".size site_tail,.-site_tail\n.popsection\n");
static const void *const entries[]={site_target_b};
#ifdef CONFIG_X86_KERNEL_IBT
static const u8 offsets[]={4};
#else
static const u8 offsets[]={0};
#endif
const void *const *const ebpfos_native_entry_functions=entries;
const u8 *const ebpfos_native_entry_offsets=offsets;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(entries);
NOKPROBE_SYMBOL(site_target_b);
static ssize_t probe_read(struct file *file,char __user *buffer,size_t length,loff_t *offset)
{
 char result[128];int count;long one,two,tail,b;
 if(*offset)return 0;
 one=caller_one(7);two=caller_two(17);tail=site_tail(27);b=site_target_b(9);
 count=scnprintf(result,sizeof(result),"%ld,%ld,%ld,%ld\n",one,two,tail,b);
 return simple_read_from_buffer(buffer,length,offset,result,count);
}
static int bytes_get(char *buffer,const struct kernel_param *unused)
{
 unsigned int i;int count=0;const unsigned char *bytes=(void *)site_target_a;
 for(i=0;i<16;++i)count+=scnprintf(buffer+count,PAGE_SIZE-count,"%02x",bytes[i]);
 return count+scnprintf(buffer+count,PAGE_SIZE-count,"\n");
}
static const struct kernel_param_ops bytes_ops={.get=bytes_get};
module_param_cb(bytes,&bytes_ops,NULL,0400);
static const struct proc_ops probe_ops={.proc_read=probe_read};
static int __init start(void) { return proc_create("call_site_probe",0400,NULL,&probe_ops)?0:-ENOMEM; }
static void __exit finish(void) { remove_proc_entry("call_site_probe",NULL); }
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
