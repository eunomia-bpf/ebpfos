/* SPDX-License-Identifier: GPL-2.0 */
/* BTF arena map consumed by the generic LLVM frame/argument lowering pass. */
struct {
    int (*type)[33];
    int (*map_flags)[1 << 10];
    int (*max_entries)[64];
} ebpfos_component_arena __attribute__((section(".maps"), used));
