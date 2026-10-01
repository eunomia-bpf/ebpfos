/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _ASM_EBPF_CMPXCHG_H
#define _ASM_EBPF_CMPXCHG_H
#define arch_cmpxchg(ptr, old, new) \
({ __typeof__(*(ptr)) expected = (old); \
   __atomic_compare_exchange_n((ptr), &expected, (new), 0, \
                               __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST); expected; })
#define arch_xchg(ptr, new) __atomic_exchange_n((ptr), (new), __ATOMIC_SEQ_CST)
#define cmpxchg(ptr, old, new) arch_cmpxchg(ptr, old, new)
#define xchg(ptr, new) arch_xchg(ptr, new)
#endif
