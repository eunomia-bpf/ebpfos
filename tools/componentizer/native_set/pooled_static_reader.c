// SPDX-License-Identifier: GPL-2.0-only
#ifndef POOL_SIZE
#define POOL_SIZE 4
#endif
extern const unsigned char source_local_table[POOL_SIZE];
__attribute__((noinline)) unsigned long local_static_read(unsigned long input)
{
 return source_local_table[input&3]+257UL*source_local_table[(input>>5)&3];
}
