// SPDX-License-Identifier: GPL-2.0-only
/* Fixed test body; the actual C++ producers emit both entries. */
#include <stdint.h>
struct published_state {
        uint64_t starts, completed, iterations, value;
        uint32_t cpu, cpu_errors;
};
volatile struct published_state state;
static unsigned (*cpu_id)(void) = (void *)8;
__attribute__((noinline)) uint64_t retry(uint64_t limit, uint64_t seed)
{
        ++state.starts;
        state.cpu = cpu_id();
        uint64_t i = 0, value = seed;
        do {
                value += ++i;
                state.value = value;
                ++state.iterations;
                if (cpu_id() != state.cpu) ++state.cpu_errors;
        } while (i < limit);
        ++state.completed;
        return value;
}
