// SPDX-License-Identifier: GPL-2.0-only
/* Use the kernel's instruction decoder for native PC-relative field lengths. */
#include <asm/insn.h>

int aot_x86_length(const unsigned char *bytes, unsigned int length)
{
 struct insn insn;
 if (length > MAX_INSN_SIZE) length = MAX_INSN_SIZE;
 return insn_decode(&insn, bytes, length, INSN_MODE_64) ? -1 : insn.length;
}

/* Describe native control-flow edges for link-time orphan-code retirement.
 * The upstream decoder supplies the opcode, signed immediate and length.
 * flags: bit 0 = relative edge, bit 1 = ordinary fallthrough.
 */
int aot_x86_flow(const unsigned char *bytes, unsigned int length,
                 int *displacement, unsigned int *flags)
{
 struct insn insn;
 unsigned char first, second;
 if (length > MAX_INSN_SIZE) length = MAX_INSN_SIZE;
 if (insn_decode(&insn, bytes, length, INSN_MODE_64)) return -1;
 first = insn.opcode.bytes[0];
 second = insn.opcode.bytes[1];
 *flags = 2;
 *displacement = 0;
 if (insn.vex_prefix.nbytes) return insn.length;
 if (first == 0xe8 || first == 0xe9 || first == 0xeb ||
     (first >= 0x70 && first <= 0x7f) ||
     (first >= 0xe0 && first <= 0xe3) ||
     (first == 0x0f && second >= 0x80 && second <= 0x8f) ||
     (first == 0xc7 && insn.modrm.value == 0xf8)) {
  *flags |= 1;
  *displacement = insn.immediate.value;
 }
 if (first == 0xe9 || first == 0xeb || first == 0xc2 || first == 0xc3 ||
     first == 0xca || first == 0xcb || first == 0xcf ||
     (first == 0xff && (X86_MODRM_REG(insn.modrm.value) == 4 ||
                       X86_MODRM_REG(insn.modrm.value) == 5)) ||
     (first == 0x0f && (second == 0x07 || second == 0x35)))
  *flags &= ~2U;
 return insn.length;
}

/* Resolved assembler branches and RIP-relative data/address operands have no
 * ELF relocation. Expose their fields so a section edit can give them one.
 */
int aot_x86_relative(const unsigned char *bytes, unsigned int length,
                     int *displacement, unsigned int *offset,
                     unsigned int *width, unsigned int *control_flow)
{
 struct insn insn;
 unsigned int flags;
 int size = aot_x86_flow(bytes, length, displacement, &flags);
 *offset = *width = *control_flow = 0;
 if (size < 0) return size;
 if (length > MAX_INSN_SIZE) length = MAX_INSN_SIZE;
 if (insn_decode(&insn, bytes, length, INSN_MODE_64)) return -1;
 if (flags & 1) {
  *offset = insn_offset_immediate(&insn);
  *width = insn.immediate.nbytes;
  *control_flow = 1;
 } else if (insn_rip_relative(&insn)) {
  *displacement = insn.displacement.value;
  *offset = insn_offset_displacement(&insn);
  *width = insn.displacement.nbytes;
 }
 return size;
}
