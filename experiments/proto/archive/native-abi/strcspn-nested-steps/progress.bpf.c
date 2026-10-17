// SPDX-License-Identifier: GPL-2.0-only
#include "scan.h"
struct fixture { struct cursor cursor; unsigned char input[512], reject[512]; };
struct fixture state;
char _license[] __attribute__((section("license"),used))="GPL";
__attribute__((section("syscall"),used)) int entry(void *unused) {
 int result=-1;
 #pragma clang loop unroll(disable)
 for(unsigned int n=0;n<BUDGET;++n) {
  result=action(&state.cursor,state.input,state.reject,512,0);
  if(result!=-1)break;
 }
 return result;
}
