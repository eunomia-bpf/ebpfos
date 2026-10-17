// SPDX-License-Identifier: GPL-2.0-only
// Proposed address-hint policies. Linux still validates and commits the mmap.
// No fixed mapping, implicit-ASLR request, or other mmap argument is changed.
typedef unsigned long word;
word compact(word addr, word len, word prot, word flags)
{
 if (!addr || (flags & (0x10 | 0x100000))) return addr;
 if (addr > ~0UL - 4095UL) return addr;
 return (addr + 4095UL) & ~4095UL;
}
word segregated(word addr, word len, word prot, word flags)
{
 if (!addr || (flags & (0x10 | 0x100000))) return addr;
 word size = (len > 4096 && len <= 2097152) ? len : 4096;
 // Next power of two gives each allocation its own size-aligned region.
 size -= 1;
 size |= size >> 1; size |= size >> 2; size |= size >> 4;
 size |= size >> 8; size |= size >> 16; size |= size >> 32;
 size += 1;
 if (addr > ~0UL - (size - 1)) return addr;
 return (addr + size - 1) & ~(size - 1);
}
