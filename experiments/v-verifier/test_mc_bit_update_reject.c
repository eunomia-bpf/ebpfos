// SPDX-License-Identifier: GPL-2.0-only
unsigned long *published;
void bit_update_reject(unsigned long *shared, long index) {
#if defined(CASE_SHARED)
  __asm__ volatile("btsq %1,%0" : : "m"(*shared), "Ir"(index) : "memory", "cc");
#elif defined(CASE_ESCAPED)
  unsigned long local = 0;
  published = &local;
  __asm__ volatile("btsq %1,%0" : : "m"(local), "Ir"(index) : "memory", "cc");
#elif defined(CASE_UNALIGNED)
  struct __attribute__((packed)) { char padding; unsigned long word; } local = {};
  __asm__ volatile("btsq %1,%0" : : "m"(local.word), "Ir"(index) : "memory", "cc");
#elif defined(CASE_LOCKED)
  unsigned long local = 0;
  __asm__ volatile("lock; btsq %1,%0" : : "m"(local), "Ir"(index) : "memory", "cc");
#elif defined(CASE_CHAIN_ESCAPE)
  unsigned long local = 0;
  __asm__ volatile("btsq %1,%0" : : "m"(local), "Ir"(index) : "memory", "cc");
  published = &local;
  __asm__ volatile("btrq %1,%0" : : "m"(local), "Ir"(index) : "memory", "cc");
#elif defined(CASE_CHAIN_CALL)
  extern void unknown_capture(unsigned long *);
  unsigned long local = 0;
  __asm__ volatile("btsq %1,%0" : : "m"(local), "Ir"(index) : "memory", "cc");
  unknown_capture(&local);
  __asm__ volatile("btrq %1,%0" : : "m"(local), "Ir"(index) : "memory", "cc");
#elif defined(CASE_ORIGINAL_VOLATILE)
  unsigned long local = 0;
  (void)*(volatile unsigned long *)&local;
  __asm__ volatile("btsq %1,%0" : : "m"(local), "Ir"(index) : "memory", "cc");
#endif
}
