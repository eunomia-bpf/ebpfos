// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long u64;
struct returned_record {u64 left; void *pointer; u64 marker,right;};
struct returned_input {u64 choose,value,result,prefix;};
struct returned_record writer_record;
struct returned_input writer_input;
__attribute__((noinline)) static void *source_storage(u64 choose) {
 return choose ? &writer_record : (void *)0;
}
__attribute__((noinline)) static void write_marker(struct returned_record *p,u64 value) {
 p->marker=value;
}
__attribute__((noinline)) static struct returned_record *construct(u64 choose,u64 value) {
 struct returned_record *p=source_storage(choose);
 if(!p)return 0;
 p->pointer=0;
 write_marker(p,value);
 return p;
}
__attribute__((noinline)) void returned_compare_complete(void) {
 struct returned_record *p=construct(writer_input.choose,writer_input.value);
 ++writer_input.prefix;
 writer_input.result=p ? p->marker : ~0UL;
}
int __attribute__((section("syscall"))) returned_object_entry(void *unused) {
 returned_compare_complete();return 0;
}
char returned_object_license[] __attribute__((section("license")))="GPL";
