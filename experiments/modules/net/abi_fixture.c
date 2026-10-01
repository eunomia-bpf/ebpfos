/* SPDX-License-Identifier: GPL-2.0 */
/* Backend probe for call packing and an over-512-byte local frame. */
struct {
    int (*type)[33];
    int (*max_entries)[64];
} ebpfos_component_arena __attribute__((section(".maps"), used));

extern long imported_six(long, long, long, long, long, long);
extern void consume_frame(volatile unsigned char *);

long net_abi_fixture(long input)
{
    volatile unsigned char scratch[600];

    scratch[0] = input;
    scratch[599] = input + 1;
    consume_frame(scratch);
    return imported_six(input, scratch[0], scratch[599], 4, 5, 6);
}
