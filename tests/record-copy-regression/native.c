// SPDX-License-Identifier: GPL-2.0-only
// Link the original canonical IR function; this file supplies private inputs.
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern void copy_irq_alloc_info(void *, void *);
// The canonical native entry attribute is retained on the oracle object.
// Its diagnostic userspace carrier has no tracing work to perform.
__asm__(".text\n.globl __fentry__\n__fentry__:\nret\n");
int main(void) {
  for (unsigned mode = 0; mode != 2; ++mode)
    for (unsigned n = 0; n != 256; ++n) {
      _Alignas(8) unsigned char dst[88], src[88];
      memset(dst, 0xa5, sizeof(dst)); memset(src, 0x5a, sizeof(src));
      for (unsigned i = 0; i != 72; ++i) src[8+i] = (n * 37 + i * 13) & 255;
      unsigned char saved[88]; memcpy(saved, src, sizeof(src));
      copy_irq_alloc_info(dst+8, mode ? NULL : src+8);
      if (memcmp(src, saved, sizeof(src))) return 1;
      for (unsigned i = 0; i != 8; ++i)
        if (dst[i] != 0xa5 || dst[80+i] != 0xa5) return 1;
      printf("COPY mode=%u input=%u output=", mode, n);
      for (unsigned i = 0; i != 72; ++i) printf("%02x", dst[8+i]);
      putchar('\n');
    }
  puts("COPY_NATIVE_DONE cases=512");
}
