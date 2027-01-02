// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long u64;
typedef unsigned int u32;
struct returned_record {u64 left;void *pointer;u64 marker,right;};
struct returned_input {u64 choose,value,result,prefix;};
struct returned_record writer_record;
struct returned_input writer_input;
struct progress {u32 words[7];unsigned char cursor,increment;};
__attribute__((noinline)) static int byte_step(unsigned char *p,unsigned char goal) {
 ++*p;return *p==goal;
}
__attribute__((noinline)) static unsigned char byte_scan(unsigned char goal) {
 unsigned char value=0;
 do {} while(!byte_step(&value,goal));
 return value;
}
__attribute__((noinline)) static int source_step(struct progress *p,u32 value,unsigned char goal) {
 p->cursor+=p->increment;
 u32 count=++p->words[4];
 p->words[0]+=3;p->words[1]^=value;p->words[2]+=count;
 p->words[3]+=value;p->words[5]+=count&7;p->words[6]+=count>>3;
 return p->cursor==goal;
}
__attribute__((noinline)) static u64 mutable_scan(u64 value) {
 struct progress p={0};unsigned char goal=value;
 p.increment=2*((value>>8)&7)+1;
 do {} while(!source_step(&p,value,goal));
 // Independently derive the count using the inverse of the odd increment
 // modulo 256. Four exact Newton updates cover the byte's complete width.
 unsigned char inverse=1;
 inverse*=2-p.increment*inverse;
 inverse*=2-p.increment*inverse;
 inverse*=2-p.increment*inverse;
 inverse*=2-p.increment*inverse;
 u32 count=(unsigned char)(goal*inverse);if(!count)count=256;
 u32 q=count/8,r=count%8;
 if(byte_scan(goal)!=goal || p.cursor!=goal || p.words[0]!=count*3 ||
    p.words[1]!=((count&1)?(u32)value:0) || p.words[2]!=count*(count+1)/2 ||
    p.words[3]!=count*(u32)value || p.words[4]!=count ||
    p.words[5]!=q*28+r*(r+1)/2 || p.words[6]!=8*q*(q-1)/2+q*(r+1))return ~0UL;
 return value;
}
__attribute__((noinline)) void returned_compare_complete(void) {
 ++writer_input.prefix;
 writer_input.result=writer_input.choose ? mutable_scan(writer_input.value) : ~0UL;
 if(writer_input.choose)writer_record.marker=writer_input.result;
}
int __attribute__((section("syscall"))) returned_object_entry(void *unused) {
 returned_compare_complete();return 0;
}
char returned_object_license[] __attribute__((section("license")))="GPL";
