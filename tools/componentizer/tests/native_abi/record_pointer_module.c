// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include "record_pointer.h"
__bpf_kfunc_start_defs();
__bpf_kfunc word p_record_pair(struct pointer_pair v,word x) { return record_pair_value(v,x); }
static word alternate_pair(struct pointer_pair v,word x) { return record_pair_value(v,x)^RECORD_POINTER_BIAS; }
__bpf_kfunc word p_record_wide(struct pointer_wide v,word x) { return record_wide_value(v,x); }
static word alternate_wide(struct pointer_wide v,word x) { return record_wide_value(v,x)^RECORD_POINTER_BIAS; }
__bpf_kfunc word p_record_rollback(word a,word b,word c,word d,word e,struct pointer_pair v,word z) { return record_rollback_value(a,b,c,d,e,v,z); }
static word alternate_rollback(word a,word b,word c,word d,word e,struct pointer_pair v,word z) { return record_rollback_value(a,b,c,d,e,v,z)^RECORD_POINTER_BIAS; }
static const struct record_pointer_ops first={p_record_pair,p_record_wide,p_record_rollback};
static const struct record_pointer_ops second={alternate_pair,alternate_wide,alternate_rollback};
__bpf_kfunc const struct record_pointer_ops *p_record_operations(word x) { return x&1?&second:&first; }
__bpf_kfunc_end_defs();
/* A different original body makes an unintended native-entry binding visible. */
noinline __used word compiled_record_pair(struct pointer_pair v, word x) { return 0; }
EXPORT_SYMBOL_GPL(compiled_record_pair);
noinline __used word compiled_record_entry_pair(struct pointer_entry_pair v,word x) { return 0; }
EXPORT_SYMBOL_GPL(compiled_record_entry_pair);
static word (*volatile entry_target)(struct pointer_entry_pair,word)=compiled_record_entry_pair;
static long record_ioctl(struct file *file, unsigned int command, unsigned long address)
{
 struct record_entry_request request;
 if(command!=RECORD_ENTRY_REQUEST || copy_from_user(&request,(void __user *)address,sizeof(request)))return -EINVAL;
 word x=request.input,data=x+21;
 word (*fn)(struct pointer_entry_pair,word)=(void *)READ_ONCE(entry_target);
 request.result=fn((struct pointer_entry_pair){&data,x+1},x+2);
 return copy_to_user((void __user *)address,&request,sizeof(request))?-EFAULT:0;
}
static const struct file_operations record_fops={.owner=THIS_MODULE,.unlocked_ioctl=record_ioctl};
static struct miscdevice record_device={.minor=MISC_DYNAMIC_MINOR,.name="p_record_pointer",.fops=&record_fops};
BTF_KFUNCS_START(record_pointer_ids)
BTF_ID_FLAGS(func,p_record_pair)
BTF_ID_FLAGS(func,p_record_wide)
BTF_ID_FLAGS(func,p_record_rollback)
BTF_ID_FLAGS(func,p_record_operations)
BTF_KFUNCS_END(record_pointer_ids)
static const struct btf_kfunc_id_set record_set={.owner=THIS_MODULE,.set=&record_pointer_ids};
static int __init record_init(void)
{
 int err=misc_register(&record_device);
 if(err)return err;
 err=register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&record_set);
 if(err)misc_deregister(&record_device);
 return err;
}
static void __exit record_exit(void) { misc_deregister(&record_device); }
module_init(record_init);module_exit(record_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("P typed record argument fixture");
