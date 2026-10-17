// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#define SC_SLOT_BPF
#include "entry_slot_shapes.h"
SEC("syscall") int source(void *context)
{
 return sc_slot_fixture_0() + sc_slot_fixture_1(2) + sc_slot_fixture_2(3, 4) +
 sc_slot_fixture_3(5, 6, 7) + sc_slot_fixture_4(8, 9, 10, 11) +
 sc_slot_fixture_5(12, 13, 14, 15, 16) + sc_slot_fixture_6(-17, 18) +
 sc_slot_fixture_7(19, 20) + sc_slot_ftrace(21);
}
char LICENSE[] SEC("license") = "GPL";
