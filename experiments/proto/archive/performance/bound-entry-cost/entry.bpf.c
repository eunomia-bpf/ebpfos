// SPDX-License-Identifier: GPL-2.0-only
#include "activation.h"
extern void entry_pause(void) __attribute__((section(".ksyms")));
__attribute__((section("raw_tp/entry_fixture"),used)) unsigned entry(U64 *ctx)
{
#if HELD
 entry_pause();
#endif
 return ((ctx[0]+ctx[1])&65535U)|(GENERATION<<16);
}
char entry_license[] __attribute__((section("license"),used))="GPL";
