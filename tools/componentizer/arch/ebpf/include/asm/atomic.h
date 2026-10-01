/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_ATOMIC_H
#define _ASM_EBPF_ATOMIC_H
#include <linux/types.h>
#include <asm/cmpxchg.h>

#define ATOMIC_INIT(i) { (i) }
#define ATOMIC64_INIT(i) { (i) }
#define arch_atomic_read(v) (*(volatile int *)&(v)->counter)
#define arch_atomic_set(v, i) (*(volatile int *)&(v)->counter = (i))
#define arch_atomic64_read(v) (*(volatile s64 *)&(v)->counter)
#define arch_atomic64_set(v, i) (*(volatile s64 *)&(v)->counter = (i))

#define EBPF_ATOMIC_OPS(width, type, op, builtin)                         \
static inline void arch_atomic##width##_##op(type i, atomic##width##_t *v) \
{ __atomic_fetch_##builtin(&(v)->counter, i, __ATOMIC_SEQ_CST); }        \
static inline type arch_atomic##width##_fetch_##op(type i, atomic##width##_t *v) \
{ return __atomic_fetch_##builtin(&(v)->counter, i, __ATOMIC_SEQ_CST); }

#define EBPF_ATOMIC_ARITH(width, type, op, builtin, sign)                \
EBPF_ATOMIC_OPS(width, type, op, builtin)                                 \
static inline type arch_atomic##width##_##op##_return(type i, atomic##width##_t *v) \
{ return arch_atomic##width##_fetch_##op(i, v) sign i; }

EBPF_ATOMIC_ARITH(, int, add, add, +)
static inline void arch_atomic_sub(int i, atomic_t *v)
{ __atomic_fetch_add(&v->counter, -i, __ATOMIC_SEQ_CST); }
static inline int arch_atomic_fetch_sub(int i, atomic_t *v)
{ return __atomic_fetch_add(&v->counter, -i, __ATOMIC_SEQ_CST); }
static inline int arch_atomic_sub_return(int i, atomic_t *v)
{ return arch_atomic_fetch_sub(i, v) - i; }
EBPF_ATOMIC_OPS(, int, and, and)
EBPF_ATOMIC_OPS(, int, or, or)
EBPF_ATOMIC_OPS(, int, xor, xor)
EBPF_ATOMIC_ARITH(64, s64, add, add, +)
static inline void arch_atomic64_sub(s64 i, atomic64_t *v)
{ __atomic_fetch_add(&v->counter, -i, __ATOMIC_SEQ_CST); }
static inline s64 arch_atomic64_fetch_sub(s64 i, atomic64_t *v)
{ return __atomic_fetch_add(&v->counter, -i, __ATOMIC_SEQ_CST); }
static inline s64 arch_atomic64_sub_return(s64 i, atomic64_t *v)
{ return arch_atomic64_fetch_sub(i, v) - i; }
EBPF_ATOMIC_OPS(64, s64, and, and)
EBPF_ATOMIC_OPS(64, s64, or, or)
EBPF_ATOMIC_OPS(64, s64, xor, xor)

#define arch_atomic_cmpxchg(v, old, new) \
({ int expected = (old); __atomic_compare_exchange_n(&(v)->counter, &expected, \
    (new), 0, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST); expected; })
#define arch_atomic64_cmpxchg(v, old, new) \
({ s64 expected = (old); __atomic_compare_exchange_n(&(v)->counter, &expected, \
    (new), 0, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST); expected; })
#define arch_atomic_xchg(v, new) __atomic_exchange_n(&(v)->counter, (new), __ATOMIC_SEQ_CST)
#define arch_atomic64_xchg(v, new) __atomic_exchange_n(&(v)->counter, (new), __ATOMIC_SEQ_CST)

/* The kernel fallback header selects available operations with #if defined. */
#define arch_atomic_add arch_atomic_add
#define arch_atomic_add_return arch_atomic_add_return
#define arch_atomic_fetch_add arch_atomic_fetch_add
#define arch_atomic_sub arch_atomic_sub
#define arch_atomic_sub_return arch_atomic_sub_return
#define arch_atomic_fetch_sub arch_atomic_fetch_sub
#define arch_atomic_and arch_atomic_and
#define arch_atomic_fetch_and arch_atomic_fetch_and
#define arch_atomic_or arch_atomic_or
#define arch_atomic_fetch_or arch_atomic_fetch_or
#define arch_atomic_xor arch_atomic_xor
#define arch_atomic_fetch_xor arch_atomic_fetch_xor
#define arch_atomic64_add arch_atomic64_add
#define arch_atomic64_add_return arch_atomic64_add_return
#define arch_atomic64_fetch_add arch_atomic64_fetch_add
#define arch_atomic64_sub arch_atomic64_sub
#define arch_atomic64_sub_return arch_atomic64_sub_return
#define arch_atomic64_fetch_sub arch_atomic64_fetch_sub
#define arch_atomic64_and arch_atomic64_and
#define arch_atomic64_fetch_and arch_atomic64_fetch_and
#define arch_atomic64_or arch_atomic64_or
#define arch_atomic64_fetch_or arch_atomic64_fetch_or
#define arch_atomic64_xor arch_atomic64_xor
#define arch_atomic64_fetch_xor arch_atomic64_fetch_xor
#endif
