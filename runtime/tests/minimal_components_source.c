// SPDX-License-Identifier: GPL-2.0-only
#define INTERNAL __attribute__((noinline,optnone))
#define ENTRY __attribute__((noinline,optnone,patchable_function_entry(5,0)))
#define MINIMAL_SOURCE_TABLE
#include "minimal_functions.h"
/* Same reserved type/declaration records emitted by the source frontend. */
static long (*const __ebpfos_source_function_type_fixture__rt_min_bridge)(long)
 __attribute__((used)) = rt_min_bridge;
static long (*const __ebpfos_source_decl_rt_min_noinstr)(long)
 __attribute__((used)) = rt_min_noinstr;
static const void *const entries[] = {rt_min_a,rt_min_b,rt_min_c};
const void *const *const ebpfos_native_entry_functions = entries;
const unsigned ebpfos_native_entry_function_count = 3;
static const unsigned char offsets[] = {0,0,0};
const unsigned char *const ebpfos_native_entry_offsets = offsets;
#ifdef NATIVE_INLINE_HOLDER
long rt_min_native_holder(long x) { return rt_min_inline(x)+3; }
#endif
#ifndef SOURCE_IR
int main(void) { return rt_min_a(7)!=200 || rt_min_b(7)!=10 || rt_min_c(7)!=14; }
#endif
