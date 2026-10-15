// SPDX-License-Identifier: GPL-2.0-only
// Experimental L1 entries. Target bodies remain original native Linux.
#include <linux/module.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/kallsyms.h>
#include <linux/ktime.h>
#include "abi.h"
static unsigned long get_btf_address,name_address,nr_address,core_address,symbol_lookup_address,lookup_name_address;
module_param(get_btf_address,ulong,0400);module_param(name_address,ulong,0400);module_param(nr_address,ulong,0400);module_param(core_address,ulong,0400);module_param(symbol_lookup_address,ulong,0400);module_param(lookup_name_address,ulong,0400);
static struct btf *proto_get_btf(void){return ((struct btf *(*)(void))get_btf_address)();}
static const char *proto_name(const struct btf *btf,u32 off){return ((const char *(*)(const struct btf*,u32))name_address)(btf,off);}
static u32 proto_nr(const struct btf *btf){return ((u32 (*)(const struct btf*))nr_address)(btf);}
static int proto_core(unsigned long address){return ((int (*)(unsigned long))core_address)(address);}
static const char *proto_lookup(unsigned long address,unsigned long *size,unsigned long *offset,char **module,char *buffer){return ((const char *(*)(unsigned long,unsigned long*,unsigned long*,char**,char*))symbol_lookup_address)(address,size,offset,module,buffer);}
static unsigned long proto_lookup_name(const char *name){return ((unsigned long (*)(const char*))lookup_name_address)(name);}
#define bpf_get_btf_vmlinux proto_get_btf
#define btf_name_by_offset proto_name
#define btf_nr_types proto_nr
#define core_kernel_text proto_core
#define kallsyms_lookup proto_lookup
#define kallsyms_lookup_name proto_lookup_name
#define ebpfos_checked_function proto_linear_checked_function
#undef late_initcall
#define late_initcall(fn)
#include "checked_dispatch.c"
#undef bpf_get_btf_vmlinux
#undef btf_name_by_offset
#undef btf_nr_types
#undef core_kernel_text
#undef kallsyms_lookup
#undef kallsyms_lookup_name
#undef ebpfos_checked_function
// Only built-in exported native GCC C-ABI candidates are considered. Every
// accepted address retains the original core-text/start/BTF/type checks.
#include "export_candidates.h"
#define MAX_ENTRIES 512
static unsigned long callable_entries[MAX_ENTRIES] __ro_after_init;
const unsigned long * const ebpfos_checked_native_functions=callable_entries;
const unsigned int ebpfos_checked_native_function_count=MAX_ENTRIES;
struct IndexedType { unsigned long address; u32 prototype; };
static struct IndexedType function_index[MAX_ENTRIES] __ro_after_init;
static unsigned int entries __ro_after_init=3;
module_param(entries,uint,0400);
static u32 indexed_prototype(unsigned long address)
{
 unsigned int low=0,high=entries;
 while(low<high){unsigned int mid=low+(high-low)/2;
  if(function_index[mid].address<address)low=mid+1;else high=mid;
 }
 return low<entries&&function_index[low].address==address?function_index[low].prototype:0;
}
static bool proto_checked_function(u64 target,u64 witness)
{
 struct ebpfos_checked_types types={checked_btf,checked_type,checked_name};
 u32 actual=indexed_prototype(target),expected=indexed_prototype(witness);
 return actual&&expected&&ebpfos_checked_type_equal(&types,actual,expected,0);
}
static int __init append_entry(unsigned long address,unsigned int *count)
{
 unsigned int j;u32 prototype;
 if(!address)return 0;
 for(j=0;j<*count;j++)if(callable_entries[j]==address)return 0;
 // Make this export eligible for the unchanged callable-entry check, then
 // require its complete original proof before retaining it in the index.
 callable_entries[*count]=address;
 prototype=checked_function_type(checked_btf,address);
 if(!prototype||!proto_linear_checked_function(address,address)){
  callable_entries[*count]=0;return 0;
 }
 function_index[*count]=(struct IndexedType){address,prototype};
 (*count)++;return 1;
}
static int __init build_index(void)
{
 unsigned int i,j,count=0,scanned=0,refused=0;u64 start=ktime_get_ns();
 unsigned long required[]={(unsigned long)generic_read_dir,(unsigned long)dcache_dir_lseek,(unsigned long)noop_fsync};
 if(entries<3||entries>MAX_ENTRIES||IS_ERR_OR_NULL(checked_btf))return -EINVAL;
 for(i=0;i<ARRAY_SIZE(required);i++)if(!append_entry(required[i],&count))return -EINVAL;
 for(i=0;i<ARRAY_SIZE(export_candidates)&&count<entries;i++){
  unsigned long address=proto_lookup_name(export_candidates[i]);scanned++;
  if(!append_entry(address,&count))refused++;
 }
 if(count!=entries){pr_err("PROTO_INDEX_INCOMPLETE,requested=%u,accepted=%u,scanned=%u\n",entries,count,scanned);return -EINVAL;}
 for(i=1;i<entries;i++){
  struct IndexedType value=function_index[i];j=i;
  while(j&&function_index[j-1].address>value.address){function_index[j]=function_index[j-1];j--;}
  if(j&&function_index[j-1].address==value.address)return -EINVAL;
  function_index[j]=value;
 }
 pr_info("PROTO_INDEX,entries=%u,used_bytes=%zu,allocated_bytes=%zu,catalog_bytes=%zu,build_ns=%llu,scanned=%u,skipped=%u\n",entries,entries*sizeof(function_index[0]),sizeof(function_index),sizeof(callable_entries),ktime_get_ns()-start,scanned,refused);
 for(i=0;i<entries;i++){
  char name[KSYM_NAME_LEN],*module=NULL;unsigned long size,offset;
  const char *symbol=proto_lookup(function_index[i].address,&size,&offset,&module,name);
  pr_info("PROTO_ENTRY,%u,%s,%u\n",i,symbol?symbol:"?",function_index[i].prototype);
 }
 return 0;
}
static struct file *fixture;
__bpf_kfunc_start_defs();
__bpf_kfunc struct file *proto_file_get(void){return get_file(fixture);}
__bpf_kfunc void proto_file_put(struct file *file){fput(file);}
__bpf_kfunc u64 proto_target(struct file *file,unsigned int site){if(site==0)return (u64)file->f_op->read;if(site==1)return (u64)file->f_op->llseek;if(site==2)return (u64)file->f_op->fsync;return 0;}
__bpf_kfunc s64 proto_position(struct file *file){return file->f_pos;}
__bpf_kfunc u64 proto_cursor(struct file *file){return !!file->private_data;}
__bpf_kfunc s64 proto_read(struct file *file,char *buffer__nullable,size_t count,loff_t *position,u64 target){if(!proto_checked_function(target,(u64)generic_read_dir))return -EPROTOTYPE;return ((ssize_t (*)(struct file*,char __user*,size_t,loff_t*))target)(file,(char __user*)buffer__nullable,count,position);}
__bpf_kfunc s64 proto_seek(struct file *file,s64 offset,int whence,u64 target){if(!proto_checked_function(target,(u64)dcache_dir_lseek))return -EPROTOTYPE;return ((loff_t (*)(struct file*,loff_t,int))target)(file,offset,whence);}
__bpf_kfunc s64 proto_sync(struct file *file,s64 start,s64 end,int datasync,u64 target){if(!proto_checked_function(target,(u64)noop_fsync))return -EPROTOTYPE;return ((int (*)(struct file*,loff_t,loff_t,int))target)(file,start,end,datasync);}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(proto_set)
BTF_ID_FLAGS(func,proto_file_get,KF_ACQUIRE|KF_RET_NULL)
BTF_ID_FLAGS(func,proto_file_put,KF_RELEASE)
BTF_ID_FLAGS(func,proto_target,0)
BTF_ID_FLAGS(func,proto_position,0)
BTF_ID_FLAGS(func,proto_cursor,0)
BTF_ID_FLAGS(func,proto_read,KF_SLEEPABLE)
BTF_ID_FLAGS(func,proto_seek,KF_SLEEPABLE)
BTF_ID_FLAGS(func,proto_sync,KF_SLEEPABLE)
BTF_KFUNCS_END(proto_set)
static const struct btf_kfunc_id_set functions={.owner=THIS_MODULE,.set=&proto_set};
static long control(struct file *unused,unsigned command,unsigned long argument){struct Request r;u64 start;loff_t position=0;if(command!=PROTO_RUN)return -ENOTTY;if(copy_from_user(&r,(void __user*)argument,sizeof(r)))return -EFAULT;if(r.mode||r.site>2)return -EINVAL;
 start=ktime_get_ns();if(r.site==0)r.result=fixture->f_op->read(fixture,NULL,0,&position);else if(r.site==1)r.result=fixture->f_op->llseek(fixture,(s64)r.offset,r.whence);else r.result=fixture->f_op->fsync(fixture,(s64)r.offset,r.whence,0);
 r.elapsed=ktime_get_ns()-start;r.position=fixture->f_pos;r.cursor=!!fixture->private_data;return copy_to_user((void __user*)argument,&r,sizeof(r))?-EFAULT:0;}
static const struct file_operations control_ops={.owner=THIS_MODULE,.unlocked_ioctl=control};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="proto_dispatch",.fops=&control_ops,.mode=0600};
static int __init start(void){int error;if(!get_btf_address||!name_address||!nr_address||!core_address||!symbol_lookup_address||!lookup_name_address){pr_err("proto_dispatch: missing function address\n");return -EINVAL;}checked_dispatch_init();error=build_index();if(error)return error;fixture=filp_open("/fixture",O_RDONLY|O_DIRECTORY,0);if(IS_ERR(fixture)){pr_err("proto_dispatch: open=%ld\n",PTR_ERR(fixture));return PTR_ERR(fixture);}if(fixture->f_op!=&simple_dir_operations){pr_err("proto_dispatch: unexpected directory operations\n");fput(fixture);return -EINVAL;}
 error=register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&functions);if(!error)error=misc_register(&device);if(error){pr_err("proto_dispatch: registration=%d\n",error);fput(fixture);}return error;}
static void __exit stop(void){misc_deregister(&device);fput(fixture);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
