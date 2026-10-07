/* SPDX-License-Identifier: GPL-2.0-only */
unsigned long dynamic_pointer(const unsigned char *input,unsigned char *output,unsigned count) {
  if (!count) return 0;
  const unsigned char *end=input+2UL*count;
  unsigned long sum=0;
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
  do {
    sum=(sum*33)^*input;
    *output++=(unsigned char)sum;
    input+=2;
  } while (input!=end);
  return sum;
}
unsigned long data_dependent(const volatile unsigned char *input) {
  unsigned long count=0;
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
  while (*input++) ++count;
  return count;
}
unsigned long early_exit(const unsigned char *input,unsigned count) {
  unsigned long sum=0;
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
  for (unsigned i=0;i<count;++i) {
    if (input[i]==7) break;
    sum=(sum*33)^input[i];
  }
  return sum;
}
