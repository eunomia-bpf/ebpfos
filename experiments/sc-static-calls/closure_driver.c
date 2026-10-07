/* SPDX-License-Identifier: GPL-2.0-only */
/* A compiled eBPF caller and both permitted target bodies; no native imports. */
#define SEC(name) __attribute__((section(name), used))
struct request { unsigned int function, seed; };
struct answer { long input, result, add, xor_value; };
extern long caller(long);
extern long target_add(long);
extern long target_xor(long);
struct answer static_answer SEC(".bss.answer");
SEC("syscall") int static_call_driver(const struct request *request)
{
    long input = (long)request->seed - 256;
    static_answer.input = input;
    static_answer.result = caller(input);
    /* Both permitted functions belong to this admitted program, including
     * the target that this publication has not selected. */
    static_answer.add = target_add(input);
    static_answer.xor_value = target_xor(input);
    return 0;
}
char static_license[] SEC("license") = "GPL";
#ifdef NATIVE_ORACLE
#include <stdio.h>
extern void update(int);
int main(void)
{
    for (unsigned int function = 0; function < 2; ++function) {
        update(function == 0);
        for (unsigned int seed = 0; seed < 512; ++seed) {
            struct request request = {function, seed};
            if (static_call_driver(&request)) return 1;
            printf("CASE %u %u %ld %ld %ld %ld\n", function, seed,
                   static_answer.input, static_answer.result,
                   static_answer.add, static_answer.xor_value);
        }
    }
    return 0;
}
#endif
