/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");
unsigned char alignment_source[192] __attribute__((aligned(8)));
unsigned char alignment_destination[192] __attribute__((aligned(8)));
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 for(unsigned i=0;i<192;++i) {
  alignment_source[i]=(i*29+seed*71)^0x3e;
  alignment_destination[i]=0xa5;
 }
 unsigned long count=request->function?95-seed%96:seed%96,original=count;
 unsigned long offset=(seed>>4)&7;
 unsigned char *destination=alignment_destination+8+offset;
 unsigned char *source=alignment_source+8+(((seed>>6)+4*request->function)&7);
 unsigned char *initial_destination=destination,*initial_source=source;
 asm volatile("call alignment_transfer" : "+c"(count),"+D"(destination),"+S"(source)
     : "d"(offset) : "rax","r8","r9","r10","r11","memory","cc");
 unsigned long source_hash=0,destination_hash=0;
 for(unsigned i=0;i<192;++i) {
  source_hash=source_hash*131+alignment_source[i];
  destination_hash=destination_hash*131+alignment_destination[i];
 }
 closure_answer.result=0;
 closure_answer.untouched=(destination!=initial_destination+original-count ||
                         source!=initial_source+original-count);
 closure_answer.values[0]=count;
 closure_answer.values[1]=(destination-initial_destination)|((source-initial_source)<<32);
 closure_answer.values[2]=source_hash;
 closure_answer.values[3]=destination_hash;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 for(unsigned function=0;function<2;++function) for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
