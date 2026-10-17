// SPDX-License-Identifier: GPL-2.0-only
// Host reference-accounting diagnostic; Linux file/VMA ownership runs in KVM.
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#define static_assert _Static_assert
#define IS_ERR(p) ((uintptr_t)(p)>=(uintptr_t)-4095)
#define PTR_ERR(p) ((int)(intptr_t)(p))
struct object_a {unsigned long value;};
struct diagnostic_ops {
 unsigned long flags;
 int (*first)(struct object_a *,unsigned long);
 int (*second)(struct object_a *,unsigned long);
 struct object_a *context;
};
struct other_ops {unsigned long bytes[4];};
struct ebpfos_function_view_member {unsigned native_function;struct {unsigned long address;} binding;};
struct ebpfos_function_view {unsigned count;struct ebpfos_function_view_member members[3];};
struct file {unsigned references;struct ebpfos_function_view view;};
struct diagnostic_owner {
 unsigned long unrelated;
#ifdef LEASE_OVERLAP
 union {struct file *view;struct diagnostic_ops operations;};
#else
#ifdef LEASE_BAD_VIEW
 void *view;
#else
 struct file *view;
#endif
#ifdef LEASE_BAD_TABLE
 struct other_ops operations;
#else
 struct diagnostic_ops operations;
#endif
#endif
 unsigned long tail;
};
static unsigned get_calls,put_calls;
static struct file files[2],*descriptors[2];
static struct file *ebpfos_function_view_get(unsigned descriptor) {
 ++get_calls;
 if(descriptor>=2||!descriptors[descriptor])return (void *)(intptr_t)-EBADF;
 ++descriptors[descriptor]->references;return descriptors[descriptor];
}
static void fput(struct file *file){assert(file->references);--file->references;++put_calls;}
static const struct ebpfos_function_view *ebpfos_function_view_data(const struct file *file){return &file->view;}
static const struct ebpfos_function_view_member *ebpfos_function_view_find(
 const struct ebpfos_function_view *view,unsigned native) {
 const struct ebpfos_function_view_member *found=NULL;
 for(unsigned i=0;i<view->count;i++)if(view->members[i].native_function==native){
  if(found)return (void *)(intptr_t)-ENOTUNIQ;found=&view->members[i];
 }
 return found?found:(void *)(intptr_t)-ENOENT;
}
#include OPS_BINDINGS_HEADER
static int one(struct object_a *object,unsigned long address){return object->value+address;}
static int two(struct object_a *object,unsigned long address){return object->value-address;}
static void row(const char *name) {
 printf("%s,1,%u,%u,%u,%u\n",name,get_calls,put_calls,files[0].references,files[1].references);
}
int main(void) {
 struct object_a object={41};
 struct diagnostic_ops original={.flags=0x12345678,.first=two,.second=one,.context=&object};
 struct diagnostic_owner owner,second,before;
 memset(&owner,0xa5,sizeof(owner));memcpy(&before,&owner,sizeof(owner));
 printf("case,passed,get_calls,put_calls,old_view_references,new_view_references\n");
 assert(ebpfos_prepare_owned_operations(&owner,&original,0)==-EBADF);
 assert(!memcmp(&owner,&before,sizeof(owner)));row("bad-descriptor-all-old");
 descriptors[0]=&files[0];files[0].references=1;
 files[0].view=(struct ebpfos_function_view){.count=1,.members={{FIRST_ID,{(unsigned long)one}}}};
 assert(ebpfos_prepare_owned_operations(&owner,&original,0)==-ENOENT);
 assert(!memcmp(&owner,&before,sizeof(owner))&&files[0].references==1&&put_calls==1);row("missing-second-export-no-leak");
 files[0].view.count=3;
 files[0].view.members[1]=(struct ebpfos_function_view_member){SECOND_ID,{(unsigned long)two}};
 files[0].view.members[2]=files[0].view.members[1];
 assert(ebpfos_prepare_owned_operations(&owner,&original,0)==-ENOTUNIQ);
 assert(!memcmp(&owner,&before,sizeof(owner))&&files[0].references==1&&put_calls==2);row("ambiguous-second-export-no-leak");
 files[0].view.count=2;
 assert(!ebpfos_prepare_owned_operations(&owner,&original,0));
 assert(owner.view==&files[0]&&files[0].references==2);
 assert(owner.unrelated==before.unrelated&&owner.tail==before.tail);
 assert(ebpfos_operations_preserved(&owner.operations,&original));
 assert(owner.operations.first(&object,1)==42&&owner.operations.second(&object,1)==40);row("prepare-retains-view-and-table");
 descriptors[0]=NULL;fput(&files[0]);assert(files[0].references==1);
 assert(owner.operations.first(&object,1)==42);row("closed-selector-retains-owner");
 files[1].references=1;files[1].view=files[0].view;
 files[1].view.members[0].binding.address=(unsigned long)two;
 files[1].view.members[1].binding.address=(unsigned long)one;descriptors[0]=&files[1];
 memset(&second,0x5a,sizeof(second));
 assert(!ebpfos_prepare_owned_operations(&second,&original,0));
 assert(second.view==&files[1]&&owner.view==&files[0]&&files[1].references==2);
 assert(second.operations.first(&object,1)==40&&owner.operations.first(&object,1)==42);row("reused-selector-captures-new-view");
 ebpfos_release_owned_operations(&owner);assert(!owner.view&&!files[0].references);row("release-drops-owner-reference");
 unsigned count=put_calls;ebpfos_release_owned_operations(&owner);assert(put_calls==count);row("release-twice-does-not-put-twice");
 ebpfos_release_owned_operations(&second);assert(files[1].references==1);
 second.operations=original;
 assert(!ebpfos_prepare_owned_operations(&second,&second.operations,0));
 assert(ebpfos_operations_preserved(&second.operations,&original)&&files[1].references==2);row("unpublished-table-source-alias");
 ebpfos_release_owned_operations(&second);descriptors[0]=NULL;fput(&files[1]);
 assert(!files[0].references&&!files[1].references&&get_calls==6&&put_calls==7);row("all-references-balanced");
 return 0;
}
