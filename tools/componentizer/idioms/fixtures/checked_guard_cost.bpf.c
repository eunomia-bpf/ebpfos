// SPDX-License-Identifier: GPL-2.0-only
#define SEC(x) __attribute__((section(x),used))
struct payload { unsigned long value, elapsed, sum, low, high; };
struct { int (*type)[1]; int (*max_entries)[1]; int *key;
    struct payload *value; } values SEC(".maps");
static void *(*lookup)(void *,void *)=(void *)1;
static unsigned long (*clock_ns)(void)=(void *)5;
#ifdef NULL_CONTROL
SEC("syscall") unsigned long null_control(void *ctx)
{
    int key=0;
    struct payload *value=lookup(&values,&key);
    return value->value;
}
#elif defined(LOOP_CONTROL)
SEC("syscall") unsigned long loop_control(void *ctx)
{
    int key=0;
    struct payload *value=lookup(&values,&key);
    if (!value) return 14;
    while (*(volatile unsigned long *)&value->value) { }
    return 0;
}
#elif defined(TYPED_CONTROL)
static volatile unsigned char guard_array[8]={37,38,39,40,41,42,43,44};
SEC("syscall") unsigned long index_control(void *ctx)
{
    int key=0;
    struct payload *value=lookup(&values,&key);
    if (!value) return 14;
    return guard_array[value->value];
}
#else
#ifdef CHECKED_INDEX
#define INPUT
#else
#define INPUT __attribute__((btf_decl_tag("arg:max:0")))
#endif
#ifdef TYPED_INDEX
static volatile unsigned char guard_array[8]={37,38,39,40,41,42,43,44};
#else
static volatile unsigned long guard_word=37;
#endif
__attribute__((noinline)) unsigned long read_value(unsigned long input INPUT)
{
#ifdef TYPED_INDEX
    return guard_array[input];
#else
    return *(&guard_word+input);
#endif
}
SEC("syscall") unsigned long sample(void *ctx)
{
    int key=0;
    struct payload *value=lookup(&values,&key);
    if (!value) return 14;
    value->low=read_value(0);
    unsigned long sum=0, begin=clock_ns();
#pragma clang loop unroll(disable)
    for (unsigned i=0;i<512;++i) sum+=read_value(0);
    value->elapsed=clock_ns()-begin;
    value->sum=sum;
    value->high=read_value(0);
    return 0;
}
#ifdef CHECKED_INDEX
SEC("syscall") unsigned long fault_probe(void *ctx)
{
#ifdef TYPED_INDEX
    return read_value(8);
#else
    return read_value(1);
#endif
}
#endif
#endif
char _license[] SEC("license")="GPL";
