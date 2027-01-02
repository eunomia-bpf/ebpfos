// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long u64;
struct child { u64 left,words[4],right; };
struct parent { struct child *child; void *reserved; u64 marker; };
struct returned_record {u64 left; void *pointer; u64 marker,right;};
struct returned_input {u64 choose,value,result,prefix;};
struct returned_record writer_record;
struct returned_input writer_input;
#ifdef NATIVE
#include <stdlib.h>
#else
#define __ksym __attribute__((section(".ksyms")))
extern void *bpf_obj_new_impl(u64 local_type_id,void *meta) __ksym;
extern void bpf_obj_drop_impl(void *pointer,void *meta) __ksym;
#endif
// This one standard test attribute describes the real allocation provider;
// it grants no non-null or pointee contract to the compiler field analysis.
__attribute__((malloc,noinline)) static struct child *source_allocate(void) {
#ifdef NATIVE
 return calloc(1,sizeof(struct child));
#else
 return bpf_obj_new_impl(__builtin_btf_type_id(*(struct child *)0,0),0);
#endif
}
__attribute__((noinline)) static void source_drop(struct child *p) {
#ifdef NATIVE
 free(p);
#else
 bpf_obj_drop_impl(p,0);
#endif
}
__attribute__((noinline)) static void initialize_child(struct parent *p,u64 value) {
 struct child *child=p->child;
 child->left=value^0x715cd193;
 child->words[0]=value;
 child->words[1]=value+1;
 child->words[2]=value^0x931ac73;
 child->words[3]=value-1;
 child->right=value^0x51c2337;
 p->marker=value;
}
__attribute__((noinline)) static u64 construct(u64 value) {
 struct parent parent={0};
 struct child *child=source_allocate();
 if(!child)return ~0UL;
 parent.child=child;
 parent.reserved=0;
 initialize_child(&parent,value);
 u64 result=parent.marker;
 if(parent.reserved || child->left!=(value^0x715cd193) ||
    child->words[0]!=value || child->words[1]!=value+1 ||
    child->words[2]!=(value^0x931ac73) || child->words[3]!=value-1 ||
    child->right!=(value^0x51c2337))result=~0UL;
 source_drop(child);
 return result;
}
__attribute__((noinline)) void returned_compare_complete(void) {
 ++writer_input.prefix;
 writer_input.result=writer_input.choose ? construct(writer_input.value) : ~0UL;
 if(writer_input.choose)writer_record.marker=writer_input.result;
}
int __attribute__((section("syscall"))) returned_object_entry(void *unused) {
 returned_compare_complete();return 0;
}
char returned_object_license[] __attribute__((section("license")))="GPL";
