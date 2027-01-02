// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdarg.h>
#include "native_va_list_fixture.h"

#ifdef NATIVE_ORACLE
unsigned long native_va_oracle(unsigned skip, ...) {
 va_list original, copy;
 va_start(original, skip);
 for (unsigned i=0; i<skip; ++i) (void)va_arg(original, unsigned long);
 va_copy(copy, original);
 unsigned long sum=va_arg(copy, unsigned long);
 sum ^= va_arg(copy, unsigned long) * 3;
 sum += va_arg(copy, unsigned long) * 7;
 va_end(copy);va_end(original);
 return sum;
}
#else
// The fixture constructs the same INTEGER-only SysV list as the native
// variadic caller, including transitions from saved registers to stack.
struct native_va_layout {
 unsigned gp_offset, fp_offset;
 void *overflow_arg_area, *reg_save_area;
};
__attribute__((section("syscall"))) int native_va_lists(struct native_va_context *ctx) {
 unsigned long registers[6]={0,ctx->values[0],ctx->values[1],ctx->values[2],ctx->values[3],ctx->values[4]};
 unsigned long stack[5]={ctx->values[5],ctx->values[6],ctx->values[7],ctx->values[8],ctx->values[9]};
 unsigned skip=ctx->skip;
 if (skip>7) return 1;
 struct native_va_layout original={skip<5?(skip+1)*8:48,48,stack+(skip>5?skip-5:0),registers};
 va_list copy;
 va_copy(copy, *(va_list *)&original);
 unsigned long sum=va_arg(copy, unsigned long);
 sum ^= va_arg(copy, unsigned long) * 3;
 sum += va_arg(copy, unsigned long) * 7;
 va_end(copy);
 ctx->sum=sum;
 return 0;
}
char native_va_license[] __attribute__((section("license")))="GPL";
#endif
