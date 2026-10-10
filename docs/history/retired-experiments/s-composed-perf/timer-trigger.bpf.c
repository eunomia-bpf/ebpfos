// SPDX-License-Identifier: GPL-2.0-only
/* Stock raw-tracepoint trigger for a generated, directly linked source timer. */
#include "timer-state.h"
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) value *name
static void *(*map_lookup)(void *, const void *) = (void *)1;
static unsigned long long (*current_pid_tgid)(void) = (void *)14;
struct {
    __uint(type, 2); /* BPF_MAP_TYPE_ARRAY */
    __uint(max_entries, 1);
    __type(key, unsigned int);
    __type(value, struct s_timer_state);
} s_timer_state SEC(".maps");
extern int s_source_entry(void *input);
SEC("raw_tracepoint/sys_enter")
int s_timer_trigger(unsigned long long *context)
{
    unsigned int key = 0;
    struct s_timer_state *state = map_lookup(&s_timer_state, &key);
    if (!state || !state->armed || context[1] != state->syscall_number ||
        current_pid_tgid() >> 32 != state->owner_pid)
        return 0;
    state->armed = 0;
    s_source_entry(&state->input);
    state->runs++;
    return 0;
}
