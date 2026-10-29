// SPDX-License-Identifier: GPL-2.0-only
extern const unsigned char source_local_table[32];
__attribute__((noinline)) unsigned long local_static_read(unsigned long input)
{
 return source_local_table[input&31]+257UL*source_local_table[(input>>5)&31];
}
