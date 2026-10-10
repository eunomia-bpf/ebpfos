/* SPDX-License-Identifier: GPL-2.0-only */
#ifdef NATIVE_ORACLE
#include <stdio.h>
#include <sys/io.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct request {unsigned function,seed;};
struct answer {int result;unsigned untouched;unsigned long values[4];};
struct answer closure_answer SEC(".bss.answer");

#define ACCESS(repetition,suffix,reload) \
 asm volatile("cmpq %9,%%rax; " repetition "outs" suffix "; " reload \
              repetition "ins" suffix "; setc %5; setz %6; sets %7" \
  : "+&S"(source),"+&D"(destination),"+&a"(accumulator),"+&d"(dx),"+&c"(count), \
    "=q"(carry),"=q"(zero),"=q"(sign) \
  : "r"(original_count),"r"(compare) : "memory","cc")

SEC("syscall") __attribute__((noinline)) int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511,width=seed%3,bytes=width==0?1:width==1?2:4;
 struct buffer {unsigned char before,bytes[64],after;} __attribute__((packed));
 struct buffer input_storage={.before=0x81,.after=0x19},output_storage={.before=0x37,.after=0x73};
 unsigned char *input=input_storage.bytes,*output=output_storage.bytes;
 for(unsigned i=0;i<64;++i) {input[i]=(seed*31+i*17)^0xa5;output[i]=0x5a^i;}
 unsigned offset=(seed>>4)%3;
 unsigned char *source=input+offset,*destination=output+offset;
 unsigned long count=(seed>>2)%9,original_count=count;
 unsigned long accumulator=0xabcdef0123456789UL^(seed*0x100010101UL),before=accumulator;
 unsigned long compare=(seed&1)?accumulator:accumulator+((seed&2)?1UL:~0UL);
 unsigned short port=request->function?0xe8:0xe0;
 unsigned long dx=0xdeadbeef12340000UL|port,original_dx=dx;
 unsigned initial=0xfedcba98U^(seed*0x9e3779b9U),observed;
 unsigned char carry,zero,sign;
 asm volatile("outl %%eax,%%dx" : : "a"(initial),"d"(port) : "memory");
#ifdef STRING_PORTS_OOB
 unsigned char guard[1]={0};destination=guard;
 asm volatile("insl" : "+D"(destination) : "d"(port) : "memory");
 closure_answer.values[0]=guard[0];return 0;
#endif
 if(request->function) {
  if(width==0) {ACCESS("rep ","b","movq %8,%%rcx; ");}
  else if(width==1) {ACCESS("rep ","w","movq %8,%%rcx; ");}
  else {ACCESS("rep ","l","movq %8,%%rcx; ");}
 } else {
  if(width==0) {ACCESS("","b","");}
  else if(width==1) {ACCESS("","w","");}
  else {ACCESS("","l","");}
 }
 asm volatile("inl %%dx,%%eax" : "=a"(observed) : "d"(port) : "memory");
 unsigned long input_hash=0,output_hash=0;
 for(unsigned i=0;i<64;++i) {input_hash=input_hash*131+input[i];output_hash=output_hash*131+output[i];}
 unsigned expected_step=bytes*(request->function?original_count:1);
 unsigned expected_count=request->function?0:original_count;
 closure_answer.result=0;
 closure_answer.untouched=input_storage.before!=0x81||input_storage.after!=0x19||
  output_storage.before!=0x37||output_storage.after!=0x73||(accumulator!=before)||(dx!=original_dx)||
  source!=input+offset+expected_step||destination!=output+offset+expected_step||count!=expected_count;
 closure_answer.values[0]=input_hash;closure_answer.values[1]=output_hash;
 closure_answer.values[2]=carry|(zero<<1)|(sign<<2)|(count<<8);
 closure_answer.values[3]=observed;
 return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
 if(ioperm(0xe0,12,1)){perror("ioperm");return 1;}
 for(unsigned function=0;function<2;++function)for(unsigned seed=0;seed<512;++seed) {
  struct request request={function,seed};write_closure_driver(&request);
  printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,
   closure_answer.result,closure_answer.untouched,closure_answer.values[0],
   closure_answer.values[1],closure_answer.values[2],closure_answer.values[3]);
 }
 return 0;
}
#endif
