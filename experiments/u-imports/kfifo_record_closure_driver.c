/* SPDX-License-Identifier: GPL-2.0-only */
/* Original record constructor/producer/consumers, private nonaliasing storage. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
extern int __kfifo_init(struct __kfifo *,void *,unsigned int,unsigned long);
extern unsigned int __kfifo_in_r(struct __kfifo *,const void *,unsigned int,unsigned long);
extern unsigned int __kfifo_out_r(struct __kfifo *,void *,unsigned int,unsigned long);
extern unsigned int __kfifo_out_peek_r(struct __kfifo *,void *,unsigned int,unsigned long);
extern unsigned int __kfifo_len_r(struct __kfifo *,unsigned long);
extern void __kfifo_skip_r(struct __kfifo *,unsigned long);
#ifdef KFIFO_LINEAR
extern unsigned int __kfifo_out_linear(struct __kfifo *,unsigned int *,unsigned int);
extern unsigned int __kfifo_out_linear_r(struct __kfifo *,unsigned int *,unsigned int,unsigned long);
#endif
_Static_assert(sizeof(struct __kfifo)==24,"source descriptor layout");
struct request { unsigned int function,seed; };
#ifdef KFIFO_LINEAR
#define ANSWER_WORDS 72
#else
#define ANSWER_WORDS 48
#endif
struct answer { int result; unsigned int untouched; unsigned long values[ANSWER_WORDS]; };
struct answer closure_answer SEC(".bss.answer");
#ifndef KFIFO_BACKING_BYTES
#define KFIFO_BACKING_BYTES 64
#endif
struct bytes { unsigned long before; unsigned char data[16]; unsigned long after; };
static struct { unsigned long before; unsigned char data[KFIFO_BACKING_BYTES]; unsigned long after; } backing;
static struct bytes input,output;
static unsigned long word(const unsigned char *bytes) {
  unsigned long value=0;
  for(unsigned int i=0;i<8;++i)value|=(unsigned long)bytes[i]<<(i*8);
  return value;
}
static void observe(unsigned int slot,const struct __kfifo *fifo) {
  closure_answer.values[slot]=fifo->in;
  closure_answer.values[slot+1]=fifo->out;
  closure_answer.values[slot+2]=word(backing.data);
  closure_answer.values[slot+3]=word(backing.data+8);
  closure_answer.values[slot+4]=word(output.data);
  closure_answer.values[slot+5]=word(output.data+8);
}
#ifdef KFIFO_LINEAR
static unsigned int observe_linear(unsigned int slot,struct __kfifo *fifo,
    unsigned int count,unsigned long recsize,unsigned int seed) {
  unsigned int guard=0xa5f03c96U^seed;
  struct { unsigned int before,tail,after; } cell={guard,0xdeadbeefU,guard};
  closure_answer.values[slot]=__kfifo_out_linear(fifo,&cell.tail,count);
  closure_answer.values[slot+1]=cell.tail;
  closure_answer.values[slot+2]=__kfifo_out_linear(fifo,(void *)0,count);
  cell.tail=0xdeadbeefU;
  closure_answer.values[slot+3]=__kfifo_out_linear_r(fifo,&cell.tail,count,recsize);
  closure_answer.values[slot+4]=cell.tail;
  closure_answer.values[slot+5]=__kfifo_out_linear_r(fifo,(void *)0,count,recsize);
  closure_answer.values[slot+6]=cell.before;
  closure_answer.values[slot+7]=cell.after;
  return cell.before!=guard || cell.after!=guard;
}
#endif
SEC("syscall") int write_closure_driver(const struct request *request) {
  if(request->function>1)return 1;
  unsigned int seed=request->seed&511;
  unsigned long recsize=request->function+1;
  unsigned long guard=0xfedcba9876543210UL^seed;
  backing.before=backing.after=input.before=input.after=output.before=output.after=guard;
  for(unsigned int i=0;i<16;++i) {
    input.data[i]=(unsigned char)(seed*13+i*29);
    output.data[i]=(unsigned char)(seed*17+i*19);
  }
  for(unsigned int i=0;i<KFIFO_BACKING_BYTES;++i)backing.data[i]=(unsigned char)(seed*7+i*31);
  struct { unsigned long before; struct __kfifo fifo; unsigned long after; } active;
  active.before=active.after=guard;
  int initialized=__kfifo_init(&active.fifo,backing.data,(seed&1)?15:16,1);
  unsigned int a=__kfifo_in_r(&active.fifo,input.data,seed%17,recsize);
  unsigned int first_length=active.fifo.in==active.fifo.out?0:__kfifo_len_r(&active.fifo,recsize);
#ifdef KFIFO_LINEAR
  unsigned int bad_tail=observe_linear(48,&active.fifo,seed%19,recsize,seed);
#endif
  unsigned int b=__kfifo_out_r(&active.fifo,output.data,(seed/3)%17,recsize);
  observe(0,&active.fifo);
  unsigned int c=__kfifo_in_r(&active.fifo,input.data,(seed/5)%17,recsize);
  unsigned int second_length=active.fifo.in==active.fifo.out?0:__kfifo_len_r(&active.fifo,recsize);
  unsigned int d=__kfifo_out_peek_r(&active.fifo,output.data,(seed/7)%17,recsize);
  observe(6,&active.fifo);
#ifdef KFIFO_LINEAR
  bad_tail|=observe_linear(56,&active.fifo,(seed/3)%19,recsize,seed);
#endif
  unsigned int old_out=active.fifo.out;
  if(active.fifo.in!=active.fifo.out)__kfifo_skip_r(&active.fifo,recsize);
  unsigned int skipped=active.fifo.out-old_out;
  unsigned int e=__kfifo_out_r(&active.fifo,output.data,16,recsize);
  observe(12,&active.fifo);
#ifdef KFIFO_LINEAR
  bad_tail|=observe_linear(64,&active.fifo,(seed/7)%19,recsize,seed);
#endif
  closure_answer.values[18]=initialized;
  closure_answer.values[19]=a;closure_answer.values[20]=b;
  closure_answer.values[21]=c;closure_answer.values[22]=d;closure_answer.values[23]=e;
  closure_answer.values[24]=active.fifo.mask;closure_answer.values[25]=active.fifo.esize;
  closure_answer.values[26]=active.fifo.data==backing.data;
  closure_answer.values[27]=word(input.data);closure_answer.values[28]=word(input.data+8);
  closure_answer.values[29]=active.before;closure_answer.values[30]=active.after;
  closure_answer.values[31]=backing.before;closure_answer.values[32]=backing.after;
  closure_answer.values[33]=input.before;closure_answer.values[34]=input.after;
  closure_answer.values[35]=output.before;closure_answer.values[36]=output.after;
  closure_answer.values[37]=first_length;closure_answer.values[38]=second_length;
  closure_answer.values[39]=skipped;
  for(unsigned int i=0;i<6;++i)
    closure_answer.values[40+i]=16+i*8<KFIFO_BACKING_BYTES?word(backing.data+16+i*8):0;
  closure_answer.values[46]=active.fifo.in;closure_answer.values[47]=active.fifo.out;
  unsigned int bad=initialized || active.before!=guard || active.after!=guard ||
      backing.before!=guard || backing.after!=guard || input.before!=guard || input.after!=guard ||
      output.before!=guard || output.after!=guard || active.fifo.data!=backing.data;
#ifdef KFIFO_LINEAR
  bad|=bad_tail;
#endif
  closure_answer.result=initialized;closure_answer.untouched=bad;
  return bad?1:0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for(unsigned int function=0;function<2;++function)
    for(unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if(write_closure_driver(&request))return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for(unsigned int i=0;i<ANSWER_WORDS;++i)printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif
