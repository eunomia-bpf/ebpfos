// SPDX-License-Identifier: GPL-2.0-only
// Host diagnostic only: view ownership/publication are exercised in KVM.
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#define static_assert _Static_assert
#define IS_ERR(p) ((uintptr_t)(p) >= (uintptr_t)-4095)
#define PTR_ERR(p) ((int)(intptr_t)(p))
struct object_a {unsigned long value;};
struct diagnostic_ops {
 unsigned long flags;
 int (*first)(struct object_a *,unsigned long);
 int (*second)(struct object_a *,unsigned long);
 struct object_a *context;
};
struct ebpfos_function_view_member {unsigned native_function;struct {unsigned long address;} binding;};
struct ebpfos_function_view {unsigned count;struct ebpfos_function_view_member members[3];};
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
int main(void) {
 struct object_a object={41};
 struct diagnostic_ops original={.flags=0x12345678,.first=two,.second=one,.context=&object}, output;
 memset(&output,0xa5,sizeof(output));struct diagnostic_ops before=output;
 struct ebpfos_function_view view={.count=1,.members={{FIRST_ID,{(unsigned long)one}}}};
 assert(ebpfos_bind_operations(&output,&original,&view)==-ENOENT);
 assert(!memcmp(&output,&before,sizeof(output)));
 view.count=2;view.members[1]=(struct ebpfos_function_view_member){SECOND_ID,{(unsigned long)two}};
 assert(!ebpfos_bind_operations(&output,&original,&view));
 assert(output.first(&object,1)==42&&output.second(&object,1)==40);
 assert(output.flags==original.flags&&output.context==original.context);
 assert(ebpfos_operations_preserved(&output,&original));
 output.flags++;assert(!ebpfos_operations_preserved(&output,&original));output.flags--;
 before=output;view.count=3;view.members[2]=view.members[1];
 assert(ebpfos_bind_operations(&output,&original,&view)==-ENOTUNIQ);
 assert(!memcmp(&output,&before,sizeof(output)));
 // The original can also be the unpublished destination.
 view.count=2;assert(!ebpfos_bind_operations(&output,&output,&view));
 assert(output.first(&object,1)==42&&output.second(&object,1)==40);
 return 0;
}
