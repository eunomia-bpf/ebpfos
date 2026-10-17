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
#include <linux/gcd.h>
#include <linux/int_log.h>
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
// These three exported definitions use the native image's GCC C ABI. Keep
// SC's callable-entry check: BTF equality alone does not encode physical ABI.
static const unsigned long callable_entries[]={(unsigned long)generic_read_dir,(unsigned long)dcache_dir_lseek,(unsigned long)noop_fsync};
const unsigned long * const ebpfos_checked_native_functions=callable_entries;
const unsigned int ebpfos_checked_native_function_count=ARRAY_SIZE(callable_entries);

// This holds function-start/type metadata only, never code or verifier results.
struct IndexedType { unsigned long address; u32 prototype; };
static struct IndexedType function_index[ARRAY_SIZE(callable_entries)] __ro_after_init;
static bool indexed=true;
module_param(indexed,bool,0400);
static u32 indexed_prototype(unsigned long address)
{
 unsigned int low=0,high=ARRAY_SIZE(function_index);
 while(low<high){unsigned int mid=low+(high-low)/2;
  if(function_index[mid].address<address)low=mid+1;else high=mid;
 }
 return low<ARRAY_SIZE(function_index)&&function_index[low].address==address?function_index[low].prototype:0;
}
static bool proto_checked_function(u64 target,u64 witness)
{
 struct ebpfos_checked_types types={checked_btf,checked_type,checked_name};
 u32 actual,expected;
 if(!indexed)return proto_linear_checked_function(target,witness);
 actual=indexed_prototype(target);expected=indexed_prototype(witness);
 return actual&&expected&&ebpfos_checked_type_equal(&types,actual,expected,0);
}
static int __init build_index(void)
{
 unsigned int i,j;u64 start=ktime_get_ns();
 if(IS_ERR_OR_NULL(checked_btf))return -EINVAL;
 for(i=0;i<ARRAY_SIZE(callable_entries);i++){
  unsigned long address=callable_entries[i];u32 prototype=checked_function_type(checked_btf,address);
  // Keep the original callable-entry, symbol-start, unambiguous BTF and
  // complete-prototype checks. Immutable core text makes these facts stable.
  if(!prototype||!proto_linear_checked_function(address,address))return -EINVAL;
  function_index[i]=(struct IndexedType){address,prototype};
 }
 for(i=1;i<ARRAY_SIZE(function_index);i++){
  struct IndexedType value=function_index[i];j=i;
  while(j&&function_index[j-1].address>value.address){function_index[j]=function_index[j-1];j--;}
  if(j&&function_index[j-1].address==value.address)return -EINVAL;
  function_index[j]=value;
 }
 pr_info("PROTO_INDEX,entries=%zu,bytes=%zu,build_ns=%llu,indexed=%u\n",ARRAY_SIZE(function_index),sizeof(function_index),ktime_get_ns()-start,indexed);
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
__bpf_kfunc s64 proto_linear_read(struct file *file,char *buffer__nullable,size_t count,loff_t *position,u64 target){if(!proto_linear_checked_function(target,(u64)generic_read_dir))return -EPROTOTYPE;return ((ssize_t (*)(struct file*,char __user*,size_t,loff_t*))target)(file,(char __user*)buffer__nullable,count,position);}
__bpf_kfunc s64 proto_linear_seek(struct file *file,s64 offset,int whence,u64 target){if(!proto_linear_checked_function(target,(u64)dcache_dir_lseek))return -EPROTOTYPE;return ((loff_t (*)(struct file*,loff_t,int))target)(file,offset,whence);}
__bpf_kfunc s64 proto_linear_sync(struct file *file,s64 start,s64 end,int datasync,u64 target){if(!proto_linear_checked_function(target,(u64)noop_fsync))return -EPROTOTYPE;return ((int (*)(struct file*,loff_t,loff_t,int))target)(file,start,end,datasync);}
__bpf_kfunc s64 proto_bound_read(struct file *file,char *buffer__nullable,size_t count,loff_t *position,u64 target){(void)target;return ((ssize_t (*)(struct file*,char __user*,size_t,loff_t*))generic_read_dir)(file,(char __user*)buffer__nullable,count,position);}
__bpf_kfunc s64 proto_bound_seek(struct file *file,s64 offset,int whence,u64 target){(void)target;return ((loff_t (*)(struct file*,loff_t,int))dcache_dir_lseek)(file,offset,whence);}
__bpf_kfunc s64 proto_bound_sync(struct file *file,s64 start,s64 end,int datasync,u64 target){(void)target;return ((int (*)(struct file*,loff_t,loff_t,int))noop_fsync)(file,start,end,datasync);}
__bpf_kfunc u64 cost_gcd(u64 a,u64 b){return gcd(a,b);}
__bpf_kfunc u32 cost_intlog2(u32 value){return intlog2(value);}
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
BTF_ID_FLAGS(func,proto_linear_read,KF_SLEEPABLE)
BTF_ID_FLAGS(func,proto_linear_seek,KF_SLEEPABLE)
BTF_ID_FLAGS(func,proto_linear_sync,KF_SLEEPABLE)
BTF_ID_FLAGS(func,proto_bound_read,KF_SLEEPABLE)
BTF_ID_FLAGS(func,proto_bound_seek,KF_SLEEPABLE)
BTF_ID_FLAGS(func,proto_bound_sync,KF_SLEEPABLE)
BTF_ID_FLAGS(func,cost_gcd,0)
BTF_ID_FLAGS(func,cost_intlog2,0)
BTF_KFUNCS_END(proto_set)
static const struct btf_kfunc_id_set functions={.owner=THIS_MODULE,.set=&proto_set};
U64 cost_clock(void);
U64 cost_clock(void){return ktime_get_ns();}
extern int benchmark_0(struct Trial*);
extern int benchmark_1(struct Trial*);
extern int benchmark_2(struct Trial*);
extern int benchmark_3(struct Trial*);
extern int benchmark_4(struct Trial*);
extern int benchmark_5(struct Trial*);
extern int benchmark_6(struct Trial*);
extern int benchmark_7(struct Trial*);
extern int benchmark_8(struct Trial*);
extern int benchmark_9(struct Trial*);
extern int benchmark_10(struct Trial*);
extern int benchmark_11(struct Trial*);
extern int benchmark_12(struct Trial*);
extern int benchmark_13(struct Trial*);
extern int benchmark_14(struct Trial*);
extern int benchmark_15(struct Trial*);
extern int benchmark_16(struct Trial*);
extern int benchmark_17(struct Trial*);
extern int benchmark_18(struct Trial*);
extern int benchmark_19(struct Trial*);
extern int benchmark_20(struct Trial*);
typedef int (*bench_function)(struct Trial*);
static bench_function native_benches[]={benchmark_0,benchmark_1,benchmark_2,benchmark_3,benchmark_4,benchmark_5,benchmark_6,benchmark_7,benchmark_8,benchmark_9,benchmark_10,benchmark_11,benchmark_12,benchmark_13,benchmark_14,benchmark_15,benchmark_16,benchmark_17,benchmark_18,benchmark_19,benchmark_20};
static noinline U64 native_empty(struct Trial *s){asm volatile("":::"memory");return s->cell[0];}
#define NATIVE_REGION(NAME,EXPR) \
static int NAME(struct Trial *s){unsigned i;U64 start,sum=0;loff_t position=0; (void)position; \
 if(s->repetitions<1||s->repetitions>32)return 1; \
 if(s->empty){start=ktime_get_ns();for(i=0;i<s->repetitions;i++)sum+=native_empty(s);} \
 else {start=ktime_get_ns();for(i=0;i<s->repetitions;i++)sum+=(EXPR);} \
 s->elapsed=ktime_get_ns()-start;s->result=sum;s->digest=0;s->steps=0;s->exhausted=0;return 0;}
NATIVE_REGION(native_read,(U64)fixture->f_op->read(fixture,NULL,0,&position))
NATIVE_REGION(native_seek,(U64)fixture->f_op->llseek(fixture,(s64)s->cell[0],s->cell[1]))
NATIVE_REGION(native_sync,(U64)(s64)fixture->f_op->fsync(fixture,(s64)s->cell[0],s->cell[1],0))
static long control(struct file *unused,unsigned command,unsigned long argument){struct Trial r;unsigned id;int error;
 if(command!=COST_RUN)return -ENOTTY;
 if(copy_from_user(&r,(void __user*)argument,sizeof(r)))return -EFAULT;
 id=r.cell[159];if(id<21)error=native_benches[id](&r);else if(id==21)error=native_read(&r);else if(id==22)error=native_seek(&r);else if(id==23)error=native_sync(&r);else return -EINVAL;
 if(error)return -EINVAL;
 return copy_to_user((void __user*)argument,&r,sizeof(r))?-EFAULT:0;}
static const struct file_operations control_ops={.owner=THIS_MODULE,.unlocked_ioctl=control};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="proto_dispatch",.fops=&control_ops,.mode=0600};
static int __init start(void){int error;if(!get_btf_address||!name_address||!nr_address||!core_address||!symbol_lookup_address||!lookup_name_address){pr_err("proto_dispatch: missing function address\n");return -EINVAL;}checked_dispatch_init();error=build_index();if(error)return error;fixture=filp_open("/fixture",O_RDONLY|O_DIRECTORY,0);if(IS_ERR(fixture)){pr_err("proto_dispatch: open=%ld\n",PTR_ERR(fixture));return PTR_ERR(fixture);}if(fixture->f_op!=&simple_dir_operations){pr_err("proto_dispatch: unexpected directory operations\n");fput(fixture);return -EINVAL;}
 error=register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&functions);if(!error)error=misc_register(&device);if(error){pr_err("proto_dispatch: registration=%d\n",error);fput(fixture);}return error;}
static void __exit stop(void){misc_deregister(&device);fput(fixture);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");
