// SPDX-License-Identifier: GPL-2.0-only
#ifndef DRIVER
#ifndef BIT64
#define BIT64 bit64
#define BIT32 bit32
#endif
#define JOIN_INNER(a, b) a##b
#define JOIN(a, b) JOIN_INNER(a, b)
void JOIN(BIT64, _chain)(unsigned long *input, unsigned long *output, long index) {
  unsigned long local[16];
  for (int i = 0; i < 16; ++i) local[i] = input[i];
  unsigned long *memory = local + 8;
  long second = index ^ 1, third = index ^ 63;
  __asm__ volatile("btsq %1,%0" : : "m"(*memory), "Ir"(index) : "memory", "cc");
  __asm__ volatile("btrq %1,%0" : : "m"(*memory), "Ir"(second) : "memory", "cc");
  __asm__ volatile("btcq %1,%0" : : "m"(*memory), "Ir"(third) : "memory", "cc");
  for (int i = 0; i < 16; ++i) output[i] = local[i];
}
void JOIN(BIT32, _chain)(unsigned int *input, unsigned int *output, int index) {
  unsigned int local[16];
  for (int i = 0; i < 16; ++i) local[i] = input[i];
  unsigned int *memory = local + 8;
  int second = index ^ 1, third = index ^ 31;
  __asm__ volatile("btsl %1,%0" : : "m"(*memory), "Ir"(index) : "memory", "cc");
  __asm__ volatile("btrl %1,%0" : : "m"(*memory), "Ir"(second) : "memory", "cc");
  __asm__ volatile("btcl %1,%0" : : "m"(*memory), "Ir"(third) : "memory", "cc");
  for (int i = 0; i < 16; ++i) output[i] = local[i];
}
void BIT64(unsigned long *input, unsigned long *output, long index, int operation) {
  unsigned long local[16];
  for (int i = 0; i < 16; ++i) local[i] = input[i];
  unsigned long *memory = local + 8;
  if (operation == 0)
    __asm__ volatile("btsq %1,%0" : : "m"(*memory), "Ir"(index) : "memory", "cc");
  else if (operation == 1)
    __asm__ volatile("btrq %1,%0" : : "m"(*memory), "Ir"(index) : "memory", "cc");
  else
    __asm__ volatile("btcq %1,%0" : : "m"(*memory), "Ir"(index) : "memory", "cc");
  for (int i = 0; i < 16; ++i) output[i] = local[i];
}
void BIT32(unsigned int *input, unsigned int *output, int index, int operation) {
  unsigned int local[16];
  for (int i = 0; i < 16; ++i) local[i] = input[i];
  unsigned int *memory = local + 8;
  if (operation == 0)
    __asm__ volatile("btsl %1,%0" : : "m"(*memory), "Ir"(index) : "memory", "cc");
  else if (operation == 1)
    __asm__ volatile("btrl %1,%0" : : "m"(*memory), "Ir"(index) : "memory", "cc");
  else
    __asm__ volatile("btcl %1,%0" : : "m"(*memory), "Ir"(index) : "memory", "cc");
  for (int i = 0; i < 16; ++i) output[i] = local[i];
}
#else
#include <stdio.h>
#include <string.h>
void original64(unsigned long *, unsigned long *, long, int);
void lowered64(unsigned long *, unsigned long *, long, int);
void original32(unsigned int *, unsigned int *, int, int);
void lowered32(unsigned int *, unsigned int *, int, int);
void original64_chain(unsigned long *, unsigned long *, long);
void lowered64_chain(unsigned long *, unsigned long *, long);
void original32_chain(unsigned int *, unsigned int *, int);
void lowered32_chain(unsigned int *, unsigned int *, int);
static unsigned long random_word(unsigned long *state) {
  *state ^= *state << 13; *state ^= *state >> 7; *state ^= *state << 17;
  return *state;
}
int main(void) {
  unsigned long state = 0x46a47bd395ea0741UL;
  unsigned int pairs = 0;
  const int edges[] = {-256, -129, -128, -65, -64, -33, -32, -1,
                        0, 1, 31, 32, 63, 64, 127, 255};
  for (unsigned int trial = 0; trial < 2016; ++trial)
    for (int operation = 0; operation < 3; ++operation) {
      unsigned long input64[16], a64[16], b64[16];
      unsigned int input32[16], a32[16], b32[16];
      int index = trial < 16 ? edges[trial] : (int)(random_word(&state) & 511) - 256;
      for (int i = 0; i < 16; ++i) {
        input64[i] = random_word(&state);
        input32[i] = (unsigned int)random_word(&state);
      }
      original64(input64, a64, index, operation); lowered64(input64, b64, index, operation);
      original32(input32, a32, index, operation); lowered32(input32, b32, index, operation);
      if (memcmp(a64, b64, sizeof(a64)) || memcmp(a32, b32, sizeof(a32))) {
        printf("MC_BIT_DIFFERENCE trial=%u operation=%d index=%d\n", trial, operation, index);
        return 1;
      }
      pairs += 2;
      original64_chain(input64, a64, index); lowered64_chain(input64, b64, index);
      original32_chain(input32, a32, index); lowered32_chain(input32, b32, index);
      if (memcmp(a64, b64, sizeof(a64)) || memcmp(a32, b32, sizeof(a32))) {
        printf("MC_BIT_CHAIN_DIFFERENCE trial=%u operation=%d index=%d\n", trial, operation, index);
        return 1;
      }
      pairs += 2;
    }
  printf("MC_BIT_HOST_DIAGNOSTIC pairs=%u differences=0\n", pairs);
  return 0;
}
#endif
