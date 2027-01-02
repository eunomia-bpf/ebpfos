// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long u64;
struct returned_record {u64 left;void *pointer;u64 marker,right;};
struct returned_input {u64 choose,value,result,prefix;};
struct returned_record writer_record;
struct returned_input writer_input;
u64 reader_table[256];
__attribute__((noinline)) static u64 *reader_scan(u64 *table,unsigned char increment,u64 target) {
 unsigned char a=0,b=0;
 do {a+=increment;b+=a;} while(table[a]!=target);
 if(target & (1UL<<10))return (u64 *)0;
 return &table[b];
}
__attribute__((noinline)) static u64 checked_value(u64 value) {
 unsigned char goal=value,increment=2*((value>>8)&7)+1,inverse=1;
 inverse*=2-increment*inverse;inverse*=2-increment*inverse;
 inverse*=2-increment*inverse;inverse*=2-increment*inverse;
 unsigned count=(unsigned char)(goal*inverse);if(!count)count=256;
 unsigned char expected=increment*count*(count+1)/2;
 for(unsigned i=0;i<256;++i)reader_table[i]=value^i;
 u64 *found=reader_scan(reader_table,increment,value^goal);
 return !found || *found==(value^expected) ? value : ~0UL;
}
__attribute__((noinline)) void returned_compare_complete(void) {
 ++writer_input.prefix;
 writer_input.result=writer_input.choose ? checked_value(writer_input.value) : ~0UL;
 if(writer_input.choose)writer_record.marker=writer_input.result;
}
int __attribute__((section("syscall"))) returned_object_entry(void *unused) {
 returned_compare_complete();return 0;
}
char returned_object_license[] __attribute__((section("license")))="GPL";
