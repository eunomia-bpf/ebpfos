// SPDX-License-Identifier: GPL-2.0-only OR MIT
#define SEC(name) __attribute__((section(name), used))
typedef unsigned long word;
struct { word input, result; } state;
const volatile word values[8] = {
 0x751fc023ab6095d1UL, 0xa9310d54fca720e6UL,
 0x24fb89a163d05ce7UL, 0xe8ac3719265bd004UL,
 0x5902d6cfe431ab87UL, 0x807b15d2ac639ef0UL,
 0x632ae7d45f901bc8UL, 0xbf04c8593a76de21UL,
};
#define CANARY 0xa35912f0e4b76c8dUL
#define FRAME(name, count) \
 SEC("syscall") int name(void *ctx) { \
  volatile word slots[count]; \
  asm volatile("" : : "r"(slots) : "memory"); \
  slots[0] = state.input & 7; \
  slots[count / 2] = state.input; \
  slots[count - 1] = state.input ^ CANARY; \
  state.result = values[slots[0]] ^ slots[count / 2] ^ slots[count - 1]; \
  return 0; \
 }
FRAME(frame256, 32)
FRAME(frame1024, 128)
FRAME(frame4096, 512)
FRAME(frame8192, 1024)
FRAME(over_budget, 2048)

__attribute__((noinline)) word part(word input)
{
 volatile word slots[64];
 asm volatile("" : : "r"(slots) : "memory");
 slots[0] = input & 7;
 return values[slots[0]];
}

SEC("syscall") int nested(void *ctx)
{
 volatile word slots[64];
 asm volatile("" : : "r"(slots) : "memory");
 slots[0] = state.input;
 state.result = part(slots[0]) ^ slots[0];
 return 0;
}

SEC("syscall") int nested_over_budget(void *ctx)
{
 volatile word slots[1024];
 asm volatile("" : : "r"(slots) : "memory");
 slots[0] = state.input;
 state.result = part(slots[0]) ^ slots[0];
 return 0;
}

SEC("syscall") int bad_precision(void *ctx)
{
 volatile word slots[512];
 asm volatile("" : : "r"(slots) : "memory");
 slots[0] = state.input;
 slots[256] = state.input & 7;
 state.result = values[slots[0]];
 return 0;
}

SEC("syscall") int linked_precision(void *ctx)
{
 volatile word slots[1024];
 asm volatile("" : : "r"(slots) : "memory");
 word index = state.input;
 slots[0] = index;
 slots[64] = index;
 slots[128] = index;
 slots[192] = index;
 slots[256] = index;
 if (index >= 8) {
  state.result = 0;
  return 0;
 }
 state.result = values[slots[0]] ^ values[slots[64]] ^ values[slots[128]] ^
                values[slots[192]] ^ values[slots[256]];
 return 0;
}

char _license[] SEC("license") = "GPL";
