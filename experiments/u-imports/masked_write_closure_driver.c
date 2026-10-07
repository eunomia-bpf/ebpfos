/* SPDX-License-Identifier: GPL-2.0-only */
/* Original packet decoders: full record state, including alias-sensitive updates. */
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name),used))
struct psmouse;
extern int alps_decode_pinnacle(struct alps_fields *,unsigned char *,struct psmouse *);
extern int alps_decode_rushmore(struct alps_fields *,unsigned char *,struct psmouse *);
_Static_assert(sizeof(struct alps_fields)==40,"source record layout");
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[40]; };
struct answer closure_answer SEC(".bss.answer");
struct fixture { unsigned long before; struct alps_fields fields; unsigned long after; unsigned char packet[8]; };
static struct fixture active;
static unsigned long word(const unsigned char *bytes) {
  unsigned long value=0;
  for (unsigned int i=0;i<8;++i)value|=(unsigned long)bytes[i]<<(8*i);
  return value;
}
SEC("syscall") int write_closure_driver(const struct request *request) {
  unsigned int seed=request->seed&511;
  if (request->function>1)return 1;
  unsigned long guard=0xfedcba9876543210UL^seed;
  active.before=active.after=guard;
  unsigned char *bytes=(unsigned char *)&active.fields;
  for (unsigned int i=0;i<40;++i)bytes[i]=(unsigned char)(seed*13+i*29+(seed>>8));
  for (unsigned int i=0;i<8;++i)active.packet[i]=(unsigned char)(seed*7+i*31);
  bytes[36]=(unsigned char)seed;
  unsigned char *packet=seed&256 ? bytes+33 : active.packet;
  for (unsigned int i=0;i<5;++i)closure_answer.values[i]=word(bytes+8*i);
  closure_answer.values[5]=word(active.packet);
  int first=request->function ? alps_decode_rushmore(&active.fields,packet,0) :
      alps_decode_pinnacle(&active.fields,packet,0);
  for (unsigned int i=0;i<5;++i)closure_answer.values[6+i]=word(bytes+8*i);
  int second=request->function ? alps_decode_pinnacle(&active.fields,packet,0) :
      alps_decode_rushmore(&active.fields,packet,0);
  for (unsigned int i=0;i<5;++i)closure_answer.values[11+i]=word(bytes+8*i);
  closure_answer.values[16]=word(active.packet);
  closure_answer.values[17]=active.before;closure_answer.values[18]=active.after;
  closure_answer.values[19]=(unsigned int)first;closure_answer.values[20]=(unsigned int)second;
  closure_answer.values[21]=seed&256;closure_answer.values[22]=seed;
  closure_answer.values[23]=request->function;
  for (unsigned int i=24;i<40;++i)closure_answer.values[i]=0;
  unsigned int untouched=active.before!=guard || active.after!=guard;
  for (unsigned int i=0;i<8;++i)
    untouched|=active.packet[i]!=(unsigned char)(seed*7+i*31);
  closure_answer.result=first|second;closure_answer.untouched=untouched;
  return closure_answer.result || untouched ? 1 : 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license")="GPL";
#else
int main(void) {
  for (unsigned int function=0;function<2;++function)
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      if (write_closure_driver(&request))return 1;
      printf("CASE %u %u %d %u",function,seed,closure_answer.result,closure_answer.untouched);
      for (unsigned int i=0;i<40;++i)printf(" %lu",closure_answer.values[i]);
      puts("");
    }
  return 0;
}
#endif
