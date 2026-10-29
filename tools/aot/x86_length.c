// SPDX-License-Identifier: GPL-2.0-only
/* Use the kernel's instruction decoder for native PC-relative field lengths. */
#include <asm/insn.h>

int aot_x86_length(const unsigned char *bytes, unsigned int length)
{
 struct insn insn;
 if (length > MAX_INSN_SIZE) length = MAX_INSN_SIZE;
 return insn_decode(&insn, bytes, length, INSN_MODE_64) ? -1 : insn.length;
}
