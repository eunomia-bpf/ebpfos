// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long u64;
struct private_child { struct private_child *next,*prev; u64 left,words[4],right; };
struct returned_record {u64 left;void *pointer;u64 marker,right;};
struct returned_input {u64 choose,value,result,prefix;};
struct returned_record writer_record;
struct returned_input writer_input;
u64 stage_marker;
#ifdef NATIVE
#include <stdlib.h>
#else
#define __ksym __attribute__((section(".ksyms")))
extern void *bpf_obj_new_impl(u64 local_type_id,void *meta) __ksym;
extern void bpf_obj_drop_impl(void *pointer,void *meta) __ksym;
#endif
// Standard test allocator attribute; no production field annotation.
__attribute__((malloc,noinline)) static struct private_child *source_allocate(void) {
#ifdef NATIVE
 return calloc(1,sizeof(struct private_child));
#else
 return bpf_obj_new_impl(__builtin_btf_type_id(*(struct private_child *)0,0),0);
#endif
}
__attribute__((noinline)) static void source_drop(struct private_child *p) {
#ifdef NATIVE
 free(p);
#else
 bpf_obj_drop_impl(p,0);
#endif
}
__attribute__((noinline)) static void initialize(struct private_child *p,u64 value) {
 p->left=value^0x715cd193;
 p->words[0]=value;p->words[1]=value+1;
 p->words[2]=value^0x931ac73;p->words[3]=value-1;
 p->right=value^0x51c2337;
}
__attribute__((noinline)) static void stage(u64 value) {stage_marker=value;}
__attribute__((noinline)) static u64 construct(u64 value) {
 struct private_child *p=source_allocate();
 if(!p)return ~0UL;
 *(struct private_child *volatile *)&p->next=p;
 *(struct private_child *volatile *)&p->prev=p;
 initialize(p,value);
 stage(value);
 u64 result=value;
 if(p->next!=p || p->prev!=p || p->left!=(value^0x715cd193) ||
    p->words[0]!=value || p->words[1]!=value+1 ||
    p->words[2]!=(value^0x931ac73) || p->words[3]!=value-1 ||
    p->right!=(value^0x51c2337) || stage_marker!=value)result=~0UL;
 source_drop(p);return result;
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
