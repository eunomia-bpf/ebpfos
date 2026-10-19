// SPDX-License-Identifier: GPL-2.0-only
// One INTEGER-record ABI family and independent raw-word state oracle.
#include <stdint.h>
#include <string.h>
#include <stdio.h>
struct padded {uint32_t m;uint8_t a,b;};
struct pair {uint32_t a,b;};
struct bytes {uint8_t a[8];};
struct mixed {uint32_t a;uint8_t b;_Bool c;};
union integer {uint64_t a;uint32_t b;};
struct nested {struct pair a;};
struct pointer {void *p;};
struct floating {float a,b;};
struct unaligned {uint8_t a;uint32_t b;uint8_t c[3];} __attribute__((packed));
struct packed_leaf {uint16_t a;uint8_t b;} __attribute__((packed));
struct strided {struct packed_leaf a[2];uint8_t tail[2];};
struct large {uint64_t a,b;};
#define ID(name,type) __attribute__((noinline,used)) type name(type value){return value;}
ID(allowed_padded,struct padded)
ID(allowed_pair,struct pair)
ID(allowed_bytes,struct bytes)
ID(allowed_mixed,struct mixed)
ID(allowed_union,union integer)
ID(allowed_nested,struct nested)
ID(excluded_pointer,struct pointer)
ID(excluded_float,struct floating)
ID(excluded_unaligned,struct unaligned)
ID(excluded_large,struct large)
ID(excluded_stride,struct strided)
static uint64_t native_state,word_state;
__attribute__((noinline)) static struct padded native_family(struct padded value,uint64_t salt)
{
 native_state=(native_state^value.m)+value.a*17+value.b*31+salt;
 return value;
}
__attribute__((noinline)) static uint64_t word_family(uint64_t value,uint64_t salt)
{
 word_state=(word_state^(uint32_t)value)+((value>>32)&255)*17+((value>>40)&255)*31+salt;
 return value;
}
int main(void)
{
 uint64_t seed=0xf37ce568a451209bULL;
 _Static_assert(sizeof(struct padded)==8,"one native register");
 for(unsigned i=0;i<4096;++i) {
  seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
  uint64_t input=i<64?UINT64_C(1)<<i:seed,actual=0;
  struct padded object;memcpy(&object,&input,8);
  object=native_family(object,seed);memcpy(&actual,&object,8);
  uint64_t expected=word_family(input,seed);
  if(actual!=expected||native_state!=word_state)return 1;
 }
 puts("INTEGER_RECORD_ABI_PAIRS_4096_OK");
 return 0;
}
