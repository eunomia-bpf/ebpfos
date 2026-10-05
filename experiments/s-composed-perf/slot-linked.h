/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef S_SLOT_LINKED_H
#define S_SLOT_LINKED_H
struct s_slot_linked_state {
    unsigned long long seed, ns, checksum;
    unsigned owner_pid, armed, runs, reserved;
};
#endif
