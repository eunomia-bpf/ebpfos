/* SPDX-License-Identifier: GPL-2.0-only */
unsigned long fixed_pointer_loop(const unsigned long *input,unsigned long *output) {
  const unsigned long *end=input+8;
  unsigned long answer=0;
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
  do {
    answer=(answer*33)^*input++;
    *output++=answer;
  } while (input!=end);
  return answer;
}
unsigned long variable_loop(const unsigned long *input,unsigned long count) {
  unsigned long answer=0;
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
  for (unsigned long i=0;i<count;++i) answer=(answer*33)^input[i];
  return answer;
}
unsigned long early_exit(const unsigned long *input) {
  unsigned long answer=0;
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
  for (unsigned long i=0;i<8;++i) {
    if (input[i]==7) break;
    answer=(answer*33)^input[i];
  }
  return answer;
}
unsigned long nested_fixed(const unsigned long *input,unsigned long rows) {
  unsigned long answer=0;
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
  for (unsigned long i=0;i<rows;++i) {
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
    for (unsigned long j=0;j<8;++j) answer=(answer*33)^input[i*8+j];
  }
  return answer;
}
