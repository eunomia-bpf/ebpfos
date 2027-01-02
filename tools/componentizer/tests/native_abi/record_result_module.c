// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include "record_result.h"

/* The ioctl reaches these targets through function pointers. Reserve an
 * entry on each target even in kernels built without function tracing.
 */
#define RECORD_ENTRY __visible notrace __attribute__((__noinline__,optnone,patchable_function_entry(5,0)))
#define DEFINE_RECORD_TARGET(name) \
 struct byte_##name compiled_ro_##name(word x); \
 RECORD_ENTRY struct byte_##name compiled_ro_##name(word x) { return (struct byte_##name){}; } \
 EXPORT_SYMBOL_GPL(compiled_ro_##name); \
 NOKPROBE_SYMBOL(compiled_ro_##name)

DEFINE_RECORD_TARGET(first);
DEFINE_RECORD_TARGET(second);
DEFINE_RECORD_TARGET(only);
DEFINE_RECORD_TARGET(both);
DEFINE_RECORD_TARGET(wide);
DEFINE_RECORD_TARGET(array);

static const void *const targets[] = {
 compiled_ro_first, compiled_ro_second, compiled_ro_only,
 compiled_ro_both, compiled_ro_wide, compiled_ro_array,
};
static const u8 offsets[ARRAY_SIZE(targets)] = {
#ifdef CONFIG_X86_KERNEL_IBT
 [0 ... ARRAY_SIZE(targets)-1] = 4,
#endif
};
const void *const *const ebpfos_native_entry_functions=targets;
const u8 *const ebpfos_native_entry_offsets=offsets;
const u32 ebpfos_native_entry_function_count=ARRAY_SIZE(targets);

static long record_ioctl(struct file *file,unsigned int command,unsigned long address)
{
 struct record_result_request request;
 if(command!=RECORD_RESULT_REQUEST||copy_from_user(&request,(void __user *)address,sizeof(request))||request.kind>=ARRAY_SIZE(targets))return -EINVAL;
 void *entry=(void *)READ_ONCE(targets[request.kind]);word x=request.input;
 request.result=0;
 switch(request.kind) {
 case 0: {
  struct byte_first (*fn)(word)=entry;struct byte_first r=fn(x);
  if(r.bytes)request.result=(word)r.bytes[0]*3+r.tag*5;break;
 }
 case 1: {
  struct byte_second (*fn)(word)=entry;struct byte_second r=fn(x);
  if(r.bytes)request.result=r.tag*3+(word)r.bytes[16]*5;break;
 }
 case 2: {
  struct byte_only (*fn)(word)=entry;struct byte_only r=fn(x);
  if(r.bytes)request.result=r.bytes[0];break;
 }
 case 3: {
  struct byte_both (*fn)(word)=entry;struct byte_both r=fn(x);
  if(r.first&&r.second)request.result=(word)r.first[0]*3+(word)r.second[0]*5;break;
 }
 case 4: {
  struct byte_wide (*fn)(word)=entry;struct byte_wide r=fn(x);
  if(r.bytes)request.result=(word)r.bytes[0]*5+r.tag*3+r.extra*7;break;
 }
 case 5: {
  struct byte_array (*fn)(word)=entry;struct byte_array r=fn(x);
  if(r.bytes[0]&&r.bytes[1]&&r.bytes[2])request.result=(word)r.bytes[0][0]*3+(word)r.bytes[1][0]*5+(word)r.bytes[2][0]*7+r.tag*11;break;
 }
 }
 return copy_to_user((void __user *)address,&request,sizeof(request))?-EFAULT:0;
}
static const struct file_operations record_fops={.owner=THIS_MODULE,.unlocked_ioctl=record_ioctl};
static struct miscdevice record_device={.minor=MISC_DYNAMIC_MINOR,.name="p_record_result",.fops=&record_fops};
static int __init record_init(void) { return misc_register(&record_device); }
static void __exit record_exit(void) { misc_deregister(&record_device); }
module_init(record_init);module_exit(record_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("P checked native record results");
