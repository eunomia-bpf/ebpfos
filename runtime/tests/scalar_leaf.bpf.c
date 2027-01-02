// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Whole native-callable leaves, compiled by the ordinary LLVM backend. */
#ifdef PROFILE_RESULT
__attribute__((__noinline__)) int probes_profile_seq_show(void) { return PROFILE_RESULT; }
#else
#ifndef FIRST
#define FIRST 63001
#endif
#ifndef SECOND
#define SECOND 63002
#endif
#ifdef NATIVE_CONTEXT
#include <asm/ptrace.h>
#define SCALAR_LEAF_FRAME const struct pt_regs *
#else
#define SCALAR_LEAF_FRAME unsigned long
#endif
__attribute__((__noinline__)) long __x64_sys_getpgid(SCALAR_LEAF_FRAME frame) { return FIRST; }
__attribute__((__noinline__)) long __x64_sys_getsid(SCALAR_LEAF_FRAME frame) { return SECOND; }

#ifdef CONTROL_ENTRY
__attribute__((__noinline__)) long __x64_sys_bpf(SCALAR_LEAF_FRAME frame) { return FIRST; }
#endif

#endif /* PROFILE_RESULT */
