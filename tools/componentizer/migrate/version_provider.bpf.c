// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic accessor for the migrated exported graph, not kernel methods.
 * Arena compatibility provides isolation, not verification. */
#define G_ARENA_LIBRARY
#include "../../../experiments/g-migrate/arena-probe.bpf.c"
#include "gm-version-layout.h"
#if GM_ADDED_SIZE != 8 || (GM_OBSERVED_SIZE != 4 && GM_OBSERVED_SIZE != 8)
#error "diagnostic needs an eight-byte addition and a scalar observation"
#endif
#ifdef GM_PROVIDER_OLD
#undef GM_NEW_SIZE
#define GM_NEW_SIZE GM_OLD_SIZE
#undef GM_OBSERVED_OFFSET
#define GM_OBSERVED_OFFSET GM_OBSERVED_OLD_OFFSET
#endif
struct gm_frame {
  u32 version, flags; u64 method_id, object_id, epoch;
  u32 input_size, output_capacity; u8 input[128];
  int status; u32 output_size; u8 output[128];
};
SEC("syscall") int gm_version_provider(struct gm_frame *frame)
{
  u64 handle = frame->object_id, owner_handle = handle + 1;
  u32 *offset = map_lookup(&z_component_roots, &handle);
  u32 *owner_offset = map_lookup(&z_component_roots, &owner_handle);
  u8 __arena *root;
  u64 start, added = 0, copied;
  if (frame->version != 1 || frame->input_size || frame->output_capacity < 8 ||
      (frame->method_id != 1 && frame->method_id != 2) ||
      !offset || !*offset || !owner_offset || !*owner_offset) return 22;
  asm volatile("" : : "r"(&arena) : "memory");
  start = *(u64 __arena *)(arena_address(*owner_offset) + GM_OWNER_POINTER_OFFSET);
  if (*offset < start || *offset - start >= 4096 ||
      (*offset - start) % GM_NEW_SIZE) return 22;
  root = arena_address(*offset);
#if GM_OBSERVED_SIZE == 4
  copied = *(u32 __arena *)(root + GM_OBSERVED_OFFSET);
#else
  copied = *(u64 __arena *)(root + GM_OBSERVED_OFFSET);
#endif
#ifndef GM_PROVIDER_OLD
  added = *(u64 __arena *)(root + GM_ADDED_OFFSET);
  if (frame->method_id == 2) {
    copied++; added++;
    *(u64 __arena *)(root + GM_ADDED_OFFSET) = added;
#if GM_OBSERVED_SIZE == 4
    *(u32 __arena *)(root + GM_OBSERVED_OFFSET) = copied;
#else
    *(u64 __arena *)(root + GM_OBSERVED_OFFSET) = copied;
#endif
  }
#else
  if (frame->method_id == 2) return 22;
#endif
  copied ^= added;
  frame->status = 0;
  frame->output_size = 8;
  __builtin_memcpy(frame->output, &copied, 8);
  return 0;
}
char gm_license[] SEC("license") = "GPL";
