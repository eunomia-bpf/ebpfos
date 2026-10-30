// SPDX-License-Identifier: GPL-2.0-only
/* Link and execute the actual exported JIT objects with native ABI providers. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

struct copy_context { uint64_t source[2], destination[2]; };
unsigned long init_stack[512];
void *memcpy_orig(void *destination, const void *source, unsigned long bytes)
{
  return memcpy(destination, source, bytes);
}
asm(".text\n.globl __x86_return_thunk\n.type __x86_return_thunk,@function\n"
    "__x86_return_thunk: ret\n.size __x86_return_thunk,.-__x86_return_thunk\n");
extern unsigned copy_case(struct copy_context *), address_case(void *),
                function_address_case(void *);

int main(void)
{
  for (unsigned n = 0; n < 256; n++) {
    struct copy_context context = { { n * UINT64_C(0x9e3779b97f4a7c15), ~(uint64_t)n << 17 }, {} };
    if (copy_case(&context) != 1 ||
        memcmp(context.destination, context.source, sizeof(context.source))) return 1;
  }
  if (address_case(NULL) != (uint32_t)(uintptr_t)init_stack ||
      function_address_case(NULL) != (uint32_t)(uintptr_t)memcpy_orig) return 2;
  puts("exported-call-and-address-relocations,matched");
  return 0;
}
