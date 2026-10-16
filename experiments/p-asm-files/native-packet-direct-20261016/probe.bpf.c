// SPDX-License-Identifier: GPL-2.0-only
// One ABI family, one invocation per native boundary; no clock or timing loop.
struct __ebpfos_native_scalar_tail_2 { unsigned long slot0, slot1; };
extern void nop_func(void) __attribute__((section(".ksyms")));
extern unsigned long __ebpfos_native_packet_bitmap_find_next_zero_area_off(
 unsigned long *, unsigned long, unsigned long, unsigned int,
 const struct __ebpfos_native_scalar_tail_2 *) __attribute__((section(".ksyms")));
__attribute__((section("syscall"),used)) int packet_direct(void *context) {
 unsigned long map=15;
 struct __ebpfos_native_scalar_tail_2 tail={0,0};
 nop_func();
 return __ebpfos_native_packet_bitmap_find_next_zero_area_off(&map,64,0,3,&tail);
}
char LICENSE[] __attribute__((section("license"),used))="GPL";
