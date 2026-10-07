// SPDX-License-Identifier: GPL-2.0-only
// Native compiler-unit oracle for modular offsets, including negative indices.
#include <stdio.h>
#include <stdint.h>
extern uint64_t byte_offset(void *, int32_t);
extern uint64_t typed_offset(void *, int32_t);
extern uint64_t unknown_alignment(void *, int32_t);
extern uint64_t non_tag_mask(void *, int32_t);
extern uint64_t insufficient_alignment(void *, int32_t);
extern uint64_t loaded_encoding(void *);
extern void *encode(void *, uint64_t);
extern void *unknown_encoder_alignment(void *, uint64_t);
extern void *unbounded_encoder_tag(void *, uint64_t);
extern uint64_t integer_or(void *, uint64_t, uint64_t *);
extern uint64_t integer_add(void *, uint64_t);
extern uint64_t integer_unknown_alignment(void *, uint64_t);
extern uint64_t integer_unbounded_tag(void *, uint64_t);
int main(void) {
  _Alignas(16) unsigned char storage[128] = {};
  void *base = storage + 64;
  for (int32_t index = -31; index <= 31; ++index) {
    void *encoded = (char *)base + index;
    uint64_t slot = 0;
    uint64_t word = integer_or(base, (uint64_t)index, &slot);
    if (slot != word || word != ((uintptr_t)base | ((uint64_t)index & 15)))
      return 1;
    if (integer_add(base, (uint64_t)index) != (uintptr_t)base + ((uint64_t)index & 15) ||
        integer_unknown_alignment((char *)base + 1, (uint64_t)index) !=
            (((uintptr_t)base + 1) | ((uint64_t)index & 15)) ||
        integer_unbounded_tag(base, (uint64_t)index) != (uintptr_t)base + (uint64_t)index)
      return 1;
    printf("%d %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu %llu\n", index,
      (unsigned long long)byte_offset(base, index),
      (unsigned long long)typed_offset(base, index),
      (unsigned long long)unknown_alignment((char *)base + 1, index),
      (unsigned long long)non_tag_mask(base, index),
      (unsigned long long)insufficient_alignment((char *)base + 8, index),
      (unsigned long long)loaded_encoding(&encoded),
      (unsigned long long)((uintptr_t)encode(base, (uint64_t)index) & 15),
      (unsigned long long)((uintptr_t)unknown_encoder_alignment(
          (char *)base + 1, (uint64_t)index) & 15),
      (unsigned long long)((uintptr_t)unbounded_encoder_tag(
          base, (uint64_t)index) & 15),
      (unsigned long long)(word & 15),
      (unsigned long long)(slot & 15),
      (unsigned long long)(integer_add(base, (uint64_t)index) & 15),
      (unsigned long long)(integer_unknown_alignment((char *)base + 1,
          (uint64_t)index) & 15),
      (unsigned long long)(integer_unbounded_tag(base, (uint64_t)index) & 15));
  }
  return 0;
}
