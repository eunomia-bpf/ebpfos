/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef S_TIMER_STATE_H
#define S_TIMER_STATE_H
struct s_timer_input {
    unsigned long long args[12], checksum, elapsed_ns, result;
};
struct s_timer_state {
    struct s_timer_input input;
    unsigned long long owner_pid, syscall_number, runs, armed;
};
#endif
