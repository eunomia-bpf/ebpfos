/* SPDX-License-Identifier: GPL-2.0-only */
#define SEC(name) __attribute__((section(name), used))
struct operations { long (*run)(long); };
struct copied_operations { long (*run)(long); };
struct request { unsigned function, seed; };
struct answer { long input, result, add, xor_value; };
extern const struct operations *get_operations(unsigned);
extern const struct operations *get_mutable_operations(unsigned);
extern long ops_caller(const struct operations *,long);
extern long stack_ops_caller(long);
extern long callback_caller(unsigned,long);
extern const struct copied_operations *get_copied_operations(unsigned);
extern long copy_ops_caller(const struct copied_operations *,long);
extern long object_copy_caller(long);
extern long immutable_ops_caller(long);
extern long target_add(long),target_xor(long);
struct five_operations { long (*run)(long,long,long,long,long); };
extern const struct five_operations *get_five_operations(unsigned);
extern long five_ops_caller(const struct five_operations *,long);
struct answer ops_answer SEC(".bss.answer");
SEC("syscall") int ops_driver(const struct request *request)
{
    long x = (long)request->seed - 256;
    ops_answer.input = x;
    if (request->function == 17) ops_answer.result = immutable_ops_caller(x);
    else if (request->function >= 14) ops_answer.result = five_ops_caller(get_five_operations(request->function-14),x);
    else if (request->function == 13) ops_answer.result = object_copy_caller(x);
    else if (request->function >= 10) ops_answer.result = copy_ops_caller(get_copied_operations(request->function-10),x);
    else if (request->function >= 7) ops_answer.result = callback_caller(request->function-7,x);
    else if (request->function == 6) ops_answer.result = stack_ops_caller(x);
    else {
        const struct operations *ops = request->function < 3 ?
            get_operations(request->function) : get_mutable_operations(request->function - 3);
        ops_answer.result = ops_caller(ops,x);
    }
    ops_answer.add = target_add(x);
    ops_answer.xor_value = target_xor(x);
    return 0;
}
char ops_license[] SEC("license") = "GPL";
#ifdef NATIVE_ORACLE
#include <stdio.h>
int main(void)
{
    for (unsigned function = 0; function < 18; ++function)
        for (unsigned seed = 0; seed < 512; ++seed) {
            struct request request = {function,seed};
            if (ops_driver(&request)) return 1;
            printf("CASE %u %u %ld %ld %ld %ld\n",function,seed,
                   ops_answer.input,ops_answer.result,ops_answer.add,ops_answer.xor_value);
        }
    return 0;
}
#endif
