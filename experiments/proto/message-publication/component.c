// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
struct cell { volatile unsigned long long value; char pad[56]; } __attribute__((aligned(64)));
struct state { struct cell data, ready, fence; } shared;
__attribute__((section("socket"), used))
unsigned component(struct __sk_buff *ctx)
{
 switch (ctx->len) {
 case 0: shared.data.value = shared.ready.value = 0; return 0;
 case 1:
  shared.data.value = 1;
#if defined(BUILTIN) || defined(STORE_ONLY)
  __atomic_store_n(&shared.ready.value, 1, __ATOMIC_RELEASE);
#else
  __sync_fetch_and_add(&shared.fence.value, 0);
  shared.ready.value = 1;
#endif
  return 0;
 case 2: {
#if defined(BUILTIN) || defined(LOAD_ONLY)
  unsigned long long ready = __atomic_load_n(&shared.ready.value, __ATOMIC_ACQUIRE);
#else
  unsigned long long ready = shared.ready.value;
  __sync_fetch_and_add(&shared.fence.value, 0);
#endif
  return ready ? (shared.data.value ? 1 : 2) : 0;
 }
 case 3:
  shared.data.value = 1;
  asm volatile("" ::: "memory");
  shared.ready.value = 1;
  return 0;
 case 4: {
  unsigned long long ready = shared.ready.value;
  asm volatile("" ::: "memory");
  return ready ? (shared.data.value ? 1 : 2) : 0;
 }
 /* Deliberately broken publication, split across two carrier calls. */
 case 5: shared.ready.value = 1; return 0;
 case 6: shared.data.value = 1; return 0;
 }
 return 0;
}
__attribute__((section("license"), used)) char component_license[] = "GPL";
