// SPDX-License-Identifier: GPL-2.0-only
/* Test entry, not a production ABI generator. Clang emits its fixed ABI. */
#include <stdint.h>

extern void *ebpfos_function_arg_0(uint64_t token);
extern void *ebpfos_function_arg_1(uint64_t token);
extern void ebpfos_function_output(uint64_t token, uint64_t value);

#ifdef SCALAR_RESULT
extern uint64_t retry(volatile uint64_t *, volatile uint64_t *, uint64_t,
                      uint64_t);
#else
extern void retry(volatile uint64_t *, volatile uint64_t *, uint64_t);
#endif

__attribute__((section("raw_tracepoint")))
int ebpfos_function_entry(uint64_t *ctx)
{
        uint64_t token = ctx[11];
        volatile uint64_t *a = ebpfos_function_arg_0(token);
        volatile uint64_t *b = ebpfos_function_arg_1(token);
#ifdef SCALAR_RESULT
        uint64_t result = retry(a, b, ctx[2], ctx[3]);
        ebpfos_function_output(token, result);
#else
        retry(a, b, ctx[2]);
#endif
        return 0;
}
