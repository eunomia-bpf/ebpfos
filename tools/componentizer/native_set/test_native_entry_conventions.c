// SPDX-License-Identifier: GPL-2.0-only
// Link against the generated native padding family. The C callers deliberately
// have no LLVM visibility of the fastcc bodies: this checks the machine ABI.
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
extern uint64_t entry_family_input, entry_family_output;
#define DECLARE(width,type) extern type fast_before_##width(void); extern type fast_zero_##width(void)
DECLARE(1,bool); DECLARE(8,uint8_t); DECLARE(16,uint16_t);
DECLARE(32,uint32_t); DECLARE(64,uint64_t); DECLARE(0,void);
int main(void) {
  unsigned differences=0,checks=0;
  puts("case,width,input,initial_output,c_result,fast_result,c_output,fast_output,equal");
  for(uint64_t row=0;row<8192;++row) {
    uint64_t input=row*UINT64_C(0x9e3779b97f4a7c15),initial=~(row*17);
#define COMPARE(width) do { \
    entry_family_input=input;entry_family_output=initial; \
    uint64_t before=fast_before_##width(),a=entry_family_output; \
    entry_family_input=input;entry_family_output=initial; \
    uint64_t after=fast_zero_##width(),b=entry_family_output; \
    unsigned equal=before==after && a==b;differences+=!equal;++checks; \
    if(row<16)printf("%llu,%u,%llu,%llu,%llu,%llu,%llu,%llu,%u\n", \
      (unsigned long long)row,width,(unsigned long long)input,(unsigned long long)initial, \
      (unsigned long long)before,(unsigned long long)after,(unsigned long long)a,(unsigned long long)b,equal); \
  } while(0)
    COMPARE(1);COMPARE(8);COMPARE(16);COMPARE(32);COMPARE(64);
    entry_family_input=input;entry_family_output=initial;fast_before_0();
    uint64_t a=entry_family_output;
    entry_family_input=input;entry_family_output=initial;fast_zero_0();
    uint64_t b=entry_family_output;unsigned equal=a==b;differences+=!equal;++checks;
    if(row<16)printf("%llu,0,%llu,%llu,0,0,%llu,%llu,%u\n",(unsigned long long)row,
      (unsigned long long)input,(unsigned long long)initial,(unsigned long long)a,(unsigned long long)b,equal);
  }
  fprintf(stderr,"checks=%u differences=%u native_machine_abi=1 bpf_execution=0\n",checks,differences);
  return differences?1:0;
}
