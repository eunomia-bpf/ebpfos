// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic VMA owner. Linux's unmodified __split_vma calls may_split. */
#ifdef PP_BUILTIN
/* The retained image registers its existing out-of-line header instance by
 * name. Give this extra translation unit's private instance its own name. */
#define mmap_write_unlock pp_file_mmap_write_unlock
#endif
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/mm.h>
#include <linux/fdtable.h>
#include <linux/vmalloc.h>
#include <linux/refcount.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <linux/filter.h>
#include <linux/btf.h>
#ifdef PP_BUILTIN
#include <linux/ramfs.h>
#include <linux/seq_file.h>
#endif
#include <asm/tsc.h>
#include "abi.h"
/* These unexported metadata readers are resolved once in the test image.
 * No raw address is accepted for a published callback. */
static unsigned long btf_address, name_address;
module_param(btf_address,ulong,0400);
module_param(name_address,ulong,0400);
static const char *pp_name(const struct btf *b,u32 off)
{return ((const char *(*)(const struct btf *,u32))name_address)(b,off);}
static const struct btf_type *pp_skip(const struct btf *b,u32 id,u32 *result)
{
 const struct btf_type *t=btf_type_by_id(b,id);
 while(t && (BTF_INFO_KIND(t->info)==BTF_KIND_CONST || BTF_INFO_KIND(t->info)==BTF_KIND_VOLATILE || BTF_INFO_KIND(t->info)==BTF_KIND_RESTRICT || btf_type_is_typedef(t) || btf_type_is_type_tag(t))){id=t->type;t=btf_type_by_id(b,id);}
 if(result)*result=id;
 return t;
}
#define btf_name_by_offset pp_name
#define btf_type_skip_modifiers pp_skip
#include "function_contract.h"
#ifdef PP_PROCESS_VIEWS
#include "function_views.h"
#ifdef PP_OPERATIONS_BINDINGS
#include "factory_owner.h"
#include "operations_bindings.h"
#endif
#endif
#undef btf_type_skip_modifiers
#undef btf_name_by_offset
struct binding {struct bpf_prog *program;int (*split)(struct vm_area_struct *,unsigned long);unsigned version;};
struct selection {struct mutex lock;struct binding bound;};
struct mapping {refcount_t references;void *pages;struct binding bound;struct vm_operations_struct operations;struct file *view;};
#if defined(PP_PROCESS_VIEWS) && !defined(PP_BUILTIN)
/* The native oracle's entries reside with the view owner: a table can outlive
 * this consumer module, so its bare callback must not live in this module. */
extern int pp_native_deny(struct vm_area_struct *,unsigned long);
extern int pp_native_allow(struct vm_area_struct *,unsigned long);
#define native_deny pp_native_deny
#define native_allow pp_native_allow
#else
static noinline int native_deny(struct vm_area_struct *v,unsigned long a){asm volatile(""::"r"(v),"r"(a):"memory");return -EINVAL;}
static noinline int native_allow(struct vm_area_struct *v,unsigned long a){asm volatile(""::"r"(v),"r"(a):"memory");return 0;}
#ifdef PP_BUILTIN
#ifdef PP_FIELD_POLICY
#include "field_policy.h"
static_assert(VM_SHARED==8);
static noinline int native_aligned(struct vm_area_struct *v,unsigned long a){return pp_field_split(v,a);}
#else
static noinline int native_aligned(struct vm_area_struct *v,unsigned long a){asm volatile(""::"r"(v):"memory");return (a&65535)?-EINVAL:0;}
#endif
#endif
#endif
static void binding_put(struct binding *b){if(b->program)bpf_prog_put(b->program);memset(b,0,sizeof(*b));}
static __maybe_unused int binding_get(const struct pp_select *request,struct binding *out)
{
 struct btf *types;const struct btf_type *native;struct ebpfos_function_binding lease={};int error;
 if(request->version>1)return -EINVAL;
 if(request->program<0){out->split=request->version?native_allow:native_deny;out->version=request->version;return 0;}
 types=((struct btf *(*)(void))btf_address)();
 if(IS_ERR_OR_NULL(types))return -EINVAL;
 native=btf_type_by_id(types,request->native_function);
 /* The consumer fixes its slot's original function type; the request cannot
  * substitute an unrelated native prototype. */
 if(!native || !btf_type_is_func(native) || strcmp(pp_name(types,native->name_off),"special_mapping_split"))return -EPROTOTYPE;
 error=ebpfos_function_binding_open_pure(&lease,request->program,BPF_PROG_TYPE_RAW_TRACEPOINT,types,native,request->compiled_function);
 if(error)return error;
 out->program=lease.program;out->split=(void *)lease.address;out->version=request->version;return 0;
}
static void mapping_open(struct vm_area_struct *vma)
{struct mapping *m=vma->vm_private_data;refcount_inc(&m->references);}
static void mapping_close(struct vm_area_struct *vma)
{struct mapping *m=vma->vm_private_data;if(refcount_dec_and_test(&m->references)){binding_put(&m->bound);if(m->view)fput(m->view);vfree(m->pages);kfree(m);}}
#ifdef PP_PROCESS_VIEWS
static u32 split_native_id;
#ifdef PP_MEMORY_COMPONENT
static u32 remap_native_id;
#endif
#ifdef PP_SEPARATE_CONSUMER
extern struct file *pp_view_peer_get(u32 descriptor);
#endif
static struct file *current_view(const struct ebpfos_function_binding **binding)
{
 const struct ebpfos_function_view_member *member;
#ifdef PP_SEPARATE_CONSUMER
 struct file *file=pp_view_peer_get(PP_PROCESS_VIEW_FD);
#else
 struct file *file=ebpfos_function_view_get(PP_PROCESS_VIEW_FD);
#endif
 if(IS_ERR(file))return file;
 member=ebpfos_function_view_find(ebpfos_function_view_data(file),split_native_id);
 if(IS_ERR(member)){fput(file);return ERR_CAST(member);}
 *binding=&member->binding;
 return file;
}
static int create_view(const struct pp_select *request)
{
 struct btf *types=((struct btf *(*)(void))btf_address)();
 const struct btf_type *native;
 if(IS_ERR_OR_NULL(types)||request->version>
#ifdef PP_BUILTIN
  2
#else
  1
#endif
 )return -EINVAL;
 native=btf_type_by_id(types,request->native_function);
 if(!native || !btf_type_is_func(native) || strcmp(pp_name(types,native->name_off),"special_mapping_split"))return -EPROTOTYPE;
 if(request->program<0){
  /* Separate native oracle: only these compiled C definitions are selectable.
   * No userspace address or unverified BPF entry can enter a view. */
  struct ebpfos_function_view *view=kvzalloc(struct_size(view,members,1),GFP_KERNEL);int fd;
  if(!view)return -ENOMEM;
  view->count=1;view->generation=request->version;
  view->members[0].native_function=request->native_function;
  view->members[0].binding.address=(unsigned long)(request->version?native_allow:native_deny);
#ifdef PP_BUILTIN
  if(request->version==2)view->members[0].binding.address=(unsigned long)native_aligned;
#endif
  fd=ebpfos_function_view_publish(view);if(fd<0)kvfree(view);return fd;
 }else{
  struct ebpfos_function_view_source source={request->program,request->native_function,request->compiled_function};
  return ebpfos_function_view_open_pure(&source,1,request->version,BPF_PROG_TYPE_RAW_TRACEPOINT,types);
 }
}
#if defined(PP_MEMORY_COMPONENT) && defined(PP_BUILTIN)
static noinline int native_remap_allow(struct vm_area_struct *vma)
{asm volatile(""::"r"(vma):"memory");return 0;}
static noinline int native_remap_shared(struct vm_area_struct *vma)
{return !vma||!(vma->vm_flags&VM_SHARED)?-EINVAL:0;}
static int create_component_view(const struct pp_select *request)
{
 struct ebpfos_function_view *view;int descriptor;
 if(request->program>=0||request->native_function!=split_native_id||
    request->version<1||request->version>2)return -EINVAL;
 view=kvzalloc(struct_size(view,members,2),GFP_KERNEL);if(!view)return -ENOMEM;
 view->count=2;view->generation=request->version;
 view->members[0].native_function=split_native_id;
 view->members[0].binding.address=(unsigned long)(request->version==1?native_allow:native_aligned);
 view->members[1].native_function=remap_native_id;
 view->members[1].binding.address=(unsigned long)(request->version==1?native_remap_allow:native_remap_shared);
 descriptor=ebpfos_function_view_publish(view);if(descriptor<0)kvfree(view);return descriptor;
}
#endif
/* A file owns both its pages and its immutable operation binding. Ordinary
 * vm_file references keep both alive through SCM_RIGHTS, fork and VMA splits;
 * a receiver's process view cannot reinterpret this object's operations.
 */
struct shared_object {
 void *pages;
 struct file *view;
 struct vm_operations_struct operations;
};
static int shared_object_release(struct inode *inode,struct file *file)
{
 struct shared_object *object=file->private_data;
 fput(object->view);vfree(object->pages);kfree(object);return 0;
}
static int shared_object_mmap(struct file *file,struct vm_area_struct *vma)
{
 struct shared_object *object=file->private_data;int error;
 if(vma->vm_end-vma->vm_start!=3*PAGE_SIZE || vma->vm_pgoff)return -EINVAL;
 error=remap_vmalloc_range(vma,object->pages,0);if(error)return error;
 vma->vm_ops=&object->operations;vma->vm_private_data=object;return 0;
}
static const struct file_operations shared_object_operations={
 .owner=THIS_MODULE,.release=shared_object_release,.mmap=shared_object_mmap,
 .llseek=noop_llseek,
};
static int create_shared_object(void)
{
 const struct ebpfos_function_binding *binding;struct shared_object *object;int fd;
 object=kzalloc(sizeof(*object),GFP_KERNEL);if(!object)return -ENOMEM;
 object->view=current_view(&binding);
 if(IS_ERR(object->view)){fd=PTR_ERR(object->view);kfree(object);return fd;}
 object->pages=vmalloc_user(3*PAGE_SIZE);
 if(!object->pages){fput(object->view);kfree(object);return -ENOMEM;}
 object->operations.may_split=(void *)binding->address;
 fd=anon_inode_getfd("pp-memory-object",&shared_object_operations,object,O_CLOEXEC|O_RDWR);
 if(fd<0){fput(object->view);vfree(object->pages);kfree(object);}
 return fd;
}
#ifdef PP_BUILTIN
/* A real regular file can own its immutable view and operations. The mmap
 * constructor installs them before publication; ordinary calls and VMA copies
 * use Linux's existing vm_file references. No post-mmap attachment is needed.
 * Restrict this diagnostic factory to ramfs, whose methods use no private data
 * and have no open/release state to interpose. Keep the actual inode/path,
 * access flags, mapping and all non-mmap file operations. */
#include "factory_owner.h"
/* __fput reads f_op after release, so this table must outlive the file owner. */
static struct file_operations policy_file_operations;
#ifdef PP_CONSTRUCTOR_BINDINGS
extern int pp_owned_mmap_prepare(struct vm_area_desc *description);
#else
static int policy_file_prepare(struct vm_area_desc *description)
{
 struct policy_file *owner=description->file->private_data;
 int error=generic_file_mmap_prepare(description);
 if(!error)description->vm_ops=&owner->mapping_operations;
 return error;
}
#endif
static int policy_file_release(struct inode *inode,struct file *file)
{
 struct policy_file *owner=file->private_data;
#ifdef PP_OPERATIONS_BINDINGS
 ebpfos_release_owned_operations(owner);
#else
 fput(owner->view);
#endif
 kfree(owner);return 0;
}
static void policy_file_fdinfo(struct seq_file *output,struct file *file)
{
 struct policy_file *owner=file->private_data;
 const struct ebpfos_function_view *view=ebpfos_function_view_data(owner->view);
 const struct ebpfos_function_view_member *member=ebpfos_function_view_find(view,split_native_id);
 seq_printf(output,"policy_generation: %llu\npolicy_program: %u\n",
  view->generation,member->binding.program?member->binding.program->aux->id:0);
#ifdef PP_MEMORY_COMPONENT
 member=ebpfos_function_view_find(view,remap_native_id);
 seq_printf(output,"policy_remap_program: %u\n",IS_ERR(member)?~0U:member->binding.program?member->binding.program->aux->id:0);
#endif
#ifdef PP_OPERATIONS_BINDINGS
 seq_printf(output,"policy_table: %zu %u %u %u\n",sizeof(owner->mapping_operations),
  ebpfos_operations_bound_slots,ebpfos_operations_preserved_bytes,
  ebpfos_operations_preserved(&owner->mapping_operations,&generic_file_vm_ops));
#endif
}
static int create_policy_file(const struct pp_file_create *request)
{
 const struct ebpfos_function_binding *binding __maybe_unused;struct policy_file *owner;
 struct file *source,*file;int descriptor,error;
 source=fget(request->source);if(!source)return -EBADF;
 if(source->f_op!=&ramfs_file_operations){fput(source);return -EOPNOTSUPP;}
 owner=kzalloc(sizeof(*owner),GFP_KERNEL);if(!owner){fput(source);return -ENOMEM;}
#ifdef PP_OPERATIONS_BINDINGS
 error=ebpfos_prepare_owned_operations(owner,&generic_file_vm_ops,PP_PROCESS_VIEW_FD);
 if(error)goto free_owner;
#else
 owner->view=current_view(&binding);
 if(IS_ERR(owner->view)){error=PTR_ERR(owner->view);goto free_owner;}
 owner->mapping_operations=generic_file_vm_ops;
 owner->mapping_operations.may_split=(void *)binding->address;
#endif
 /* dentry_open retains the real path, mapping and normal VFS open checks.
  * Copying access flags cannot amplify a read-only source descriptor. */
 file=dentry_open(&source->f_path,source->f_flags,current_cred());
 if(IS_ERR(file)){error=PTR_ERR(file);goto put_view;}
 file->private_data=owner;replace_fops(file,&policy_file_operations);
 descriptor=get_unused_fd_flags(O_CLOEXEC);
 if(descriptor<0){fput(file);fput(source);return descriptor;}
 fd_install(descriptor,file);fput(source);return descriptor;
put_view:
#ifdef PP_OPERATIONS_BINDINGS
 ebpfos_release_owned_operations(owner);
#else
 fput(owner->view);
#endif
free_owner:
 kfree(owner);fput(source);return error;
}
/* Experimental owner for an existing regular-file VMA. Keep its vm_file,
 * private data and every original fault operation. Anonymous and shmem VMAs
 * use vm_ops identity as a classification tag and cannot take this route.
 * The ordinary VMA open/close protocol owns the immutable code lease.
 */
struct file_mapping {
 refcount_t references;
 struct file *view;
 struct vm_operations_struct operations;
};
static void file_mapping_open(struct vm_area_struct *vma)
{
 struct file_mapping *mapping=container_of(vma->vm_ops,struct file_mapping,operations);
 refcount_inc(&mapping->references);
}
static void file_mapping_put(struct file_mapping *mapping)
{
 if(refcount_dec_and_test(&mapping->references)){fput(mapping->view);kfree(mapping);}
}
static void file_mapping_close(struct vm_area_struct *vma)
{file_mapping_put(container_of(vma->vm_ops,struct file_mapping,operations));}
static int bind_file_mapping(const struct pp_file_bind *request)
{
 const struct ebpfos_function_binding *binding;
 struct vm_area_struct *vma;
 struct file_mapping *mapping;
 unsigned long address=request->address,length=request->length;
 int error;
 if(!length || address>ULONG_MAX-length)return -EINVAL;
 mapping=kzalloc(sizeof(*mapping),GFP_KERNEL);if(!mapping)return -ENOMEM;
 mapping->view=current_view(&binding);
 if(IS_ERR(mapping->view)){error=PTR_ERR(mapping->view);kfree(mapping);return error;}
 error=mmap_write_lock_killable(current->mm);if(error)goto fail;
 vma=find_vma(current->mm,address);
 if(!vma || vma->vm_start!=address || vma->vm_end!=address+length){error=-EINVAL;goto unlock;}
 if(!vma->vm_file || vma->vm_ops!=&generic_file_vm_ops){error=-EOPNOTSUPP;goto unlock;}
 mapping->operations=*vma->vm_ops;
 mapping->operations.open=file_mapping_open;
 mapping->operations.close=file_mapping_close;
 mapping->operations.may_split=(void *)binding->address;
 refcount_set(&mapping->references,1);
 vma_start_write(vma);
 vma->vm_ops=&mapping->operations;
 mmap_write_unlock(current->mm);return 0;
unlock:
 mmap_write_unlock(current->mm);
fail:
 fput(mapping->view);kfree(mapping);return error;
}
/* Explicit process update. All target tables are private to the new owner;
 * never mutate an old table that a forked mm can still use. mmap_lock excludes
 * split/close/fork and the measurement reader. Drain every fast VMA reader
 * before the first store. After preparation, the publication loop cannot fail.
 */
static long rebind_file_mappings(void)
{
 const struct ebpfos_function_binding *binding;struct vm_area_struct *vma;
 struct file_mapping *next;unsigned count=0;int error;
 VMA_ITERATOR(iterator,current->mm,0);
 next=kzalloc(sizeof(*next),GFP_KERNEL);if(!next)return -ENOMEM;
 next->view=current_view(&binding);
 if(IS_ERR(next->view)){error=PTR_ERR(next->view);kfree(next);return error;}
 next->operations=generic_file_vm_ops;
 next->operations.open=file_mapping_open;next->operations.close=file_mapping_close;
 next->operations.may_split=(void *)binding->address;
 error=mmap_write_lock_killable(current->mm);if(error)goto fail;
 for_each_vma(iterator,vma)if(vma->vm_ops && vma->vm_ops->close==file_mapping_close){
  struct file_mapping *old=container_of(vma->vm_ops,struct file_mapping,operations);
  vma_start_write(vma);
  if(old->view!=next->view)++count;
 }
 if(!count){mmap_write_unlock(current->mm);error=0;goto fail;}
 refcount_set(&next->references,count);
 vma_iter_set(&iterator,0);
 for_each_vma(iterator,vma)if(vma->vm_ops && vma->vm_ops->close==file_mapping_close){
  struct file_mapping *old=container_of(vma->vm_ops,struct file_mapping,operations);
  if(old->view==next->view)continue;
  vma->vm_ops=&next->operations;
  file_mapping_put(old);
 }
 mmap_write_unlock(current->mm);return count;
fail:
 fput(next->view);kfree(next);return error;
}
static int measure_file_mapping(struct pp_file_measure *request)
{
 struct vm_area_struct *vma;unsigned i;u64 begin;
 int (*split)(struct vm_area_struct *,unsigned long);
 if(mmap_read_lock_killable(current->mm))return -EINTR;
 vma=find_vma(current->mm,request->address);
 if(!vma || vma->vm_start!=request->address || !vma->vm_ops)goto invalid;
 if(vma->vm_ops->close!=file_mapping_close){
  struct policy_file *owner;
  if(!vma->vm_file || vma->vm_file->f_op->release!=policy_file_release)goto invalid;
  owner=vma->vm_file->private_data;
  if(vma->vm_ops!=&owner->mapping_operations)goto invalid;
 }
 split=vma->vm_ops->may_split;
 request->result=(struct pp_measure){.calls=1024,.tsc_khz=tsc_khz};
 preempt_disable();begin=rdtsc_ordered();
 for(i=0;i<request->result.calls;i++)request->result.sum+=split(vma,vma->vm_start+PAGE_SIZE);
 request->result.cycles=rdtsc_ordered()-begin;preempt_enable();
 mmap_read_unlock(current->mm);return 0;
invalid:
 mmap_read_unlock(current->mm);return -EINVAL;
}
#ifdef PP_MEMORY_COMPONENT
static int measure_file_remap(struct pp_file_measure *request)
{
 struct vm_area_struct *vma;struct policy_file *owner;unsigned i;u64 begin;
 int (*remap)(struct vm_area_struct *);
 if(mmap_read_lock_killable(current->mm))return -EINTR;
 vma=find_vma(current->mm,request->address);
 if(!vma||vma->vm_start!=request->address||!vma->vm_file||
    vma->vm_file->f_op->release!=policy_file_release)goto invalid;
 owner=vma->vm_file->private_data;
 if(vma->vm_ops!=&owner->mapping_operations||!vma->vm_ops->mremap)goto invalid;
 remap=vma->vm_ops->mremap;
 request->result=(struct pp_measure){.calls=1024,.tsc_khz=tsc_khz};
 preempt_disable();begin=rdtsc_ordered();
 for(i=0;i<request->result.calls;i++)request->result.sum+=remap(vma);
 request->result.cycles=rdtsc_ordered()-begin;preempt_enable();
 mmap_read_unlock(current->mm);return 0;
invalid:
 mmap_read_unlock(current->mm);return -EINVAL;
}
#endif
#endif
#endif
static int pp_open(struct inode *inode,struct file *file)
{struct selection *s=kzalloc(sizeof(*s),GFP_KERNEL);if(!s)return -ENOMEM;mutex_init(&s->lock);s->bound.split=native_deny;file->private_data=s;return 0;}
static int pp_release(struct inode *inode,struct file *file)
{struct selection *s=file->private_data;binding_put(&s->bound);kfree(s);return 0;}
static long pp_ioctl(struct file *file,unsigned command,unsigned long arg)
{
 struct selection *s __maybe_unused=file->private_data;struct pp_select request __maybe_unused;struct binding next __maybe_unused={};int error __maybe_unused;
#ifdef PP_PROCESS_VIEWS
#ifdef PP_BUILTIN
#ifdef PP_MEMORY_COMPONENT
 if(command==PP_COMPONENT_VIEW_CREATE){
  struct pp_view_create create;int descriptor;
  if(!capable(CAP_SYS_ADMIN))return -EPERM;
  if(copy_from_user(&create,(void __user*)arg,sizeof(create)))return -EFAULT;
  descriptor=create_component_view(&create.source);if(descriptor<0)return descriptor;
  create.descriptor=descriptor;
  if(copy_to_user((void __user*)arg,&create,sizeof(create))){close_fd(descriptor);return -EFAULT;}
  return 0;
 }
 if(command==PP_FILE_REMAP_MEASURE){
  struct pp_file_measure measure;
  if(copy_from_user(&measure,(void __user*)arg,sizeof(measure)))return -EFAULT;
  error=measure_file_remap(&measure);if(error)return error;
  return copy_to_user((void __user*)arg,&measure,sizeof(measure))?-EFAULT:0;
 }
#endif
 if(command==PP_FILE_CREATE){
  struct pp_file_create create;
  if(copy_from_user(&create,(void __user*)arg,sizeof(create)))return -EFAULT;
  return create_policy_file(&create);
 }
 if(command==PP_FILE_REBIND)return rebind_file_mappings();
 if(command==PP_FILE_BIND){
  struct pp_file_bind bind;
  if(copy_from_user(&bind,(void __user*)arg,sizeof(bind)))return -EFAULT;
  return bind_file_mapping(&bind);
 }
 if(command==PP_FILE_MEASURE){
  struct pp_file_measure measure;
  if(copy_from_user(&measure,(void __user*)arg,sizeof(measure)))return -EFAULT;
  error=measure_file_mapping(&measure);if(error)return error;
  return copy_to_user((void __user*)arg,&measure,sizeof(measure))?-EFAULT:0;
 }
#endif
 if(command==PP_OBJECT_CREATE){
  struct pp_object_create response;int fd;
  /* No request pointers or addresses enter the object. Holding a prepared
   * process-view descriptor is the capability needed to create one. */
  fd=create_shared_object();if(fd<0)return fd;
  response=(struct pp_object_create){.descriptor=fd};
  if(copy_to_user((void __user*)arg,&response,sizeof(response))){close_fd(fd);return -EFAULT;}
  return 0;
 }
 if(command==PP_VIEW_BATCH_CREATE){
  struct pp_view_batch batch;struct ebpfos_function_view_source sources[2];
  struct btf *types;int fd;unsigned i;
  if(!capable(CAP_SYS_ADMIN))return -EPERM;
  if(copy_from_user(&batch,(void __user*)arg,sizeof(batch)))return -EFAULT;
  types=((struct btf *(*)(void))btf_address)();
  if(IS_ERR_OR_NULL(types))return -EINVAL;
  for(i=0;i<2;i++)sources[i]=(struct ebpfos_function_view_source){batch.sources[i].program,batch.sources[i].native_function,batch.sources[i].compiled_function};
  fd=ebpfos_function_view_open_pure(sources,2,batch.sources[0].version,BPF_PROG_TYPE_RAW_TRACEPOINT,types);
  if(fd<0)return fd;
  batch.descriptor=fd;
  if(copy_to_user((void __user*)arg,&batch,sizeof(batch))){close_fd(fd);return -EFAULT;}
  return 0;
 }
 if(command==PP_VIEW_CREATE){
  struct pp_view_create create;int fd;
  if(!capable(CAP_SYS_ADMIN))return -EPERM;
  if(copy_from_user(&create,(void __user*)arg,sizeof(create)))return -EFAULT;
  fd=create_view(&create.source);if(fd<0)return fd;
  create.descriptor=fd;
  if(copy_to_user((void __user*)arg,&create,sizeof(create))){close_fd(fd);return -EFAULT;}
  return 0;
 }
 if(command==PP_MEASURE){
  const struct ebpfos_function_binding *binding;struct file *lease=current_view(&binding);
  struct pp_measure result={.calls=1024,.tsc_khz=tsc_khz};unsigned i;u64 begin;
  int (*split)(struct vm_area_struct *,unsigned long);
  if(IS_ERR(lease))return PTR_ERR(lease);
  split=(void *)binding->address;
  preempt_disable();begin=rdtsc_ordered();
  for(i=0;i<result.calls;i++)result.sum+=split(NULL,0);
  result.cycles=rdtsc_ordered()-begin;preempt_enable();fput(lease);
  return copy_to_user((void __user*)arg,&result,sizeof(result))?-EFAULT:0;
 }
 return -ENOTTY;
#else
 if(command==PP_SELECT){
  if(!capable(CAP_SYS_ADMIN))return -EPERM;
  if(copy_from_user(&request,(void __user*)arg,sizeof(request)))return -EFAULT;
  error=binding_get(&request,&next);if(error)return error;
  mutex_lock(&s->lock);binding_put(&s->bound);s->bound=next;mutex_unlock(&s->lock);return 0;
 }
 if(command==PP_MEASURE){
  struct pp_measure result={.calls=1024,.tsc_khz=tsc_khz};unsigned i;u64 begin;
  mutex_lock(&s->lock);preempt_disable();begin=rdtsc_ordered();
  for(i=0;i<result.calls;i++)result.sum+=s->bound.split(NULL,0);
  result.cycles=rdtsc_ordered()-begin;preempt_enable();mutex_unlock(&s->lock);
  return copy_to_user((void __user*)arg,&result,sizeof(result))?-EFAULT:0;
 }
 return -ENOTTY;
#endif
}
static int pp_mmap(struct file *file,struct vm_area_struct *vma)
{
 struct selection *s __maybe_unused=file->private_data;struct mapping *m;int error;
 if(vma->vm_end-vma->vm_start!=3*PAGE_SIZE || vma->vm_pgoff)return -EINVAL;
 m=kzalloc(sizeof(*m),GFP_KERNEL);if(!m)return -ENOMEM;
 m->pages=vmalloc_user(3*PAGE_SIZE);if(!m->pages){kfree(m);return -ENOMEM;}
#ifdef PP_PROCESS_VIEWS
 {
 const struct ebpfos_function_binding *binding;
 m->view=current_view(&binding);
 if(IS_ERR(m->view)){error=PTR_ERR(m->view);m->view=NULL;vfree(m->pages);kfree(m);return error;}
 m->bound.split=(void *)binding->address;
 m->bound.version=ebpfos_function_view_data(m->view)->generation;
 }
#else
 mutex_lock(&s->lock);m->bound=s->bound;if(m->bound.program)bpf_prog_inc(m->bound.program);mutex_unlock(&s->lock);
#endif
 refcount_set(&m->references,1);m->operations.open=mapping_open;m->operations.close=mapping_close;m->operations.may_split=m->bound.split;
 error=remap_vmalloc_range(vma,m->pages,0);
 if(error){binding_put(&m->bound);if(m->view)fput(m->view);vfree(m->pages);kfree(m);return error;}
 vma->vm_private_data=m;vma->vm_ops=&m->operations;return 0;
}
static const struct file_operations operations={.owner=THIS_MODULE,.open=pp_open,.release=pp_release,.unlocked_ioctl=pp_ioctl,.mmap=pp_mmap};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="pp-versions",.fops=&operations,.mode=0600};
static int __init pp_init(void){
#ifdef PP_BUILTIN
 btf_address=(unsigned long)bpf_get_btf_vmlinux;
 name_address=(unsigned long)btf_name_by_offset;
#endif
 if(!btf_address||!name_address)return -EINVAL;
#ifdef PP_PROCESS_VIEWS
 {
 struct btf *types=((struct btf *(*)(void))btf_address)();u32 id;
 if(IS_ERR_OR_NULL(types))return -EINVAL;
 for(id=1;;id++){
  const struct btf_type *type=btf_type_by_id(types,id);
  if(!type)break;
  if(type && btf_type_is_func(type) && !strcmp(pp_name(types,type->name_off),"special_mapping_split")){
   if(split_native_id)return -EPROTOTYPE;
   split_native_id=id;
  }
#ifdef PP_MEMORY_COMPONENT
  if(type && btf_type_is_func(type) && !strcmp(pp_name(types,type->name_off),"special_mapping_mremap")){
   if(remap_native_id)return -EPROTOTYPE;remap_native_id=id;
  }
#endif
 }
 if(!split_native_id)return -ENOENT;
#ifdef PP_MEMORY_COMPONENT
 if(!remap_native_id)return -ENOENT;
#endif
 }
#endif
#if defined(PP_BUILTIN) && defined(PP_PROCESS_VIEWS)
 policy_file_operations=ramfs_file_operations;
 policy_file_operations.owner=THIS_MODULE;
#ifdef PP_CONSTRUCTOR_BINDINGS
 policy_file_operations.mmap_prepare=pp_owned_mmap_prepare;
#else
 policy_file_operations.mmap_prepare=policy_file_prepare;
#endif
 policy_file_operations.release=policy_file_release;
 policy_file_operations.show_fdinfo=policy_file_fdinfo;
#endif
 return misc_register(&device);
}
static void __exit pp_exit(void){misc_deregister(&device);}
#ifdef PP_BUILTIN
late_initcall(pp_init);
#else
module_init(pp_init);
#endif
module_exit(pp_exit);MODULE_LICENSE("GPL");

MODULE_DESCRIPTION("Private VMA policy binding KVM diagnostic");
