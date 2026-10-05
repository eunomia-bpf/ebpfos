// SPDX-License-Identifier: GPL-2.0-only
#include "slot-body.h"
#ifdef S_SLOT_NULLABLE
struct frame { unsigned long long args[12]; };
struct s_native_object { unsigned long long value; };
#ifdef S_SLOT_NULLABLE_CALLER
struct bpf_prog_aux {};
extern int bpf_ebpfos_component_caller(unsigned long long *, unsigned,
    struct bpf_prog_aux *) __attribute__((section(".ksyms")));
extern void bpf_ebpfos_component_fault(int) __attribute__((section(".ksyms")));
#endif
__attribute__((noinline)) unsigned long long ebpfos_function_entry(
    struct s_native_object *object
#ifdef S_SLOT_NONNULL
        __attribute__((btf_decl_tag("arg:nonnull")))
#endif
    , int tag)
{
    asm volatile("" : "+r" (tag)); /* Keep the diagnostic admission call. */
#ifdef S_SLOT_NULLABLE_CALLER
    unsigned long long caller = 0;
    if (!bpf_ebpfos_component_caller(&caller, sizeof(caller), (void *)0) ||
        caller != 0x53534c4f54000001ULL) {
        bpf_ebpfos_component_fault(-71);
        return 0;
    }
#endif
#ifdef S_SLOT_NULLABLE_UNCHECKED
    return object->value + (long long)tag;
#else
    return (object ? object->value : 100) + (long long)tag;
#endif
}
__attribute__((section("fentry/s_slot_nullable_body"), used)) int ebpfos_program(struct frame *ctx)
{
    ebpfos_function_entry((void *)ctx->args[0], (int)ctx->args[1]);
    return 0;
}
#elif defined(S_SLOT_OWNED_RETURN)
struct frame { unsigned long long args[12]; };
struct task_struct {} __attribute__((preserve_access_index));
struct bpf_map {};
struct bpf_prog_aux {};
struct owned_result { struct task_struct __attribute__((btf_type_tag("kptr"))) *value; };
struct {
    int (*type)[6];
    int (*max_entries)[1];
    unsigned *key;
    struct owned_result *value;
} ebpfos_result __attribute__((section(".maps"), used));
#ifdef S_SLOT_OWNED_WRONG_MAP
/* A valid service argument, but not the published typed-result channel. */
struct {
    int (*type)[6];
    int (*max_entries)[1];
    unsigned *key;
    unsigned long long *value;
} wrong_result __attribute__((section(".maps"), used));
#endif
static void *(*lookup)(void *, const void *) = (void *)1;
static void *(*kptr_xchg)(void *, void *) = (void *)194;
static struct task_struct *(*current_task)(void) = (void *)158;
extern struct task_struct *bpf_task_acquire(struct task_struct *) __attribute__((section(".ksyms")));
extern void bpf_task_release(struct task_struct *) __attribute__((section(".ksyms")));
extern void bpf_ebpfos_component_pointer_result(struct bpf_map *, struct bpf_prog_aux *) __attribute__((section(".ksyms")));
extern void bpf_ebpfos_component_fault(int) __attribute__((section(".ksyms")));
extern void bpf_s_slot_hold(void) __attribute__((section(".ksyms")));
extern int bpf_s_slot_step_read(void *, unsigned, struct bpf_prog_aux *) __attribute__((section(".ksyms")));
extern void bpf_s_slot_step_save(const void *, unsigned, struct bpf_prog_aux *) __attribute__((section(".ksyms")));
__attribute__((section("fentry/s_slot_owned_return_body"), used)) int s_slot_program(struct frame *ctx)
{
    volatile unsigned result_type = __builtin_btf_type_id(*(struct task_struct *)0, 0);
    (void)result_type;
    unsigned key = 0;
    struct owned_result *result = lookup(&ebpfos_result, &key);
    if (!result) return 0;
    for (unsigned i = 0; i <
#ifdef S_SLOT_OWNED_RECAPTURE
        2
#else
        1
#endif
        ; ++i) {
        /* A tracing context argument is borrowed, not KF_RCU/trusted.
         * Stock current_task supplies the acquire service's required root.
         * The native diagnostic caller passes exactly its current task.
         */
        struct task_struct *task = current_task();
#ifndef S_SLOT_OWNED_BORROWED
        task = (int)ctx->args[1] ? bpf_task_acquire(task) : (void *)0;
#endif
#ifdef S_SLOT_OWNED_LEAK
        if (task) return 0;
#else
        /* OBJ_RELEASE requires a proven non-null reference. NULL results
         * need no store: the native invocation cleared the channel first.
         */
        if (task) {
            struct task_struct *old = kptr_xchg(&result->value, task);
            if (old) bpf_task_release(old);
        }
#endif
#ifndef S_SLOT_OWNED_OMIT
#ifdef S_SLOT_OWNED_WRONG_MAP
#ifdef S_SLOT_OWNED_FAULT
        bpf_ebpfos_component_fault(-5);
#endif
        bpf_ebpfos_component_pointer_result((void *)&wrong_result, (void *)0);
#else
        bpf_ebpfos_component_pointer_result((void *)&ebpfos_result, (void *)0);
#endif
#endif
    }
#ifdef S_SLOT_OWNED_FAULT
    bpf_ebpfos_component_fault(-5);
#endif
#ifdef S_SLOT_OWNED_HOLD
    bpf_s_slot_hold();
#endif
#ifdef S_SLOT_OWNED_STEP
    unsigned saved = 0;
    if (!bpf_s_slot_step_read(&saved, sizeof(saved), (void *)0)) {
        saved = 1;
        bpf_s_slot_step_save(&saved, sizeof(saved), (void *)0);
    }
#endif
    return 0;
}
#elif defined(S_SLOT_TYPED_EXPORT)
struct frame { unsigned long long args[12]; };
extern void bpf_s_slot_hold(void) __attribute__((section(".ksyms")));
extern void bpf_ebpfos_component_fault(int) __attribute__((section(".ksyms")));
/* Diagnostic export of the native oracle's actual C prototype. */
__attribute__((noinline)) unsigned ebpfos_function_entry(unsigned long long seed)
{
#ifdef S_SLOT_HOLD_BODY
    bpf_s_slot_hold();
#endif
#ifdef S_SLOT_EXPORT_FAULT
    bpf_ebpfos_component_fault(-5);
    bpf_ebpfos_component_fault(-22); /* The first fault must survive. */
#endif
#ifdef S_SLOT_REPLACEMENT
    return s_slot_mix(seed) + 1;
#else
    return s_slot_mix(seed);
#endif
}
__attribute__((section("fentry/s_slot_native_body"), used)) int ebpfos_program(struct frame *ctx)
{
    ebpfos_function_entry(ctx->args[0]);
    return 0;
}
#elif defined(S_SLOT_LINKED)
#include "slot-linked.h"
#ifndef S_SLOT_LINKED_CALLS
#define S_SLOT_LINKED_CALLS 32
#endif
struct {
    int (*type)[2]; /* BPF_MAP_TYPE_ARRAY */
    int (*max_entries)[1];
    unsigned *key;
    struct s_slot_linked_state *value;
} slot_timer __attribute__((section(".maps"), used));
static void *(*lookup)(void *, const void *) = (void *)1;
static unsigned long long (*ktime_ns)(void) = (void *)5;
static unsigned long long (*pid_tid)(void) = (void *)14;
__attribute__((section("raw_tracepoint/sys_enter"), used)) int s_slot_linked(void *ctx)
{
    unsigned key = 0;
    struct s_slot_linked_state *state = lookup(&slot_timer, &key);
    if (!state || !state->armed || (pid_tid() >> 32) != state->owner_pid)
        return 0;
    state->armed = 0;
    unsigned long long sum = 0, start = ktime_ns();
    for (unsigned i = 0; i < S_SLOT_LINKED_CALLS; i++)
        sum += s_slot_mix(state->seed);
    state->checksum = sum;
    state->ns = ktime_ns() - start;
    state->runs++;
    return 0;
}
#else
struct frame { unsigned long long args[12]; };
#if defined(S_SLOT_TYPED_POINTER) || defined(S_SLOT_TYPED_AGGREGATE) || defined(S_SLOT_TYPED_SCALAR) || defined(S_SLOT_TYPED_ZERO) || defined(S_SLOT_POINTER_RESULT_NEGATIVE) || defined(S_SLOT_POINTER_RETURN)
struct bpf_prog_aux {};
extern void bpf_ebpfos_component_result(unsigned long long, struct bpf_prog_aux *) __attribute__((section(".ksyms")));
#endif
#ifdef S_SLOT_STEP_SUBPROGRAM
struct {
    int (*type)[6]; /* BPF_MAP_TYPE_PERCPU_ARRAY */
    int (*max_entries)[1];
    unsigned *key;
    unsigned long long *value;
} slot_step_entries __attribute__((section(".maps"), used));
static void *(*lookup)(void *, const void *) = (void *)1;
/* Only the type name is used: stock verification supplies the implicit owner.
 * A STRUCT definition matches the kernel BTF; a FWD is not libbpf-compatible.
 */
struct bpf_prog_aux {};
extern int bpf_s_slot_step_read(void *, unsigned, struct bpf_prog_aux *) __attribute__((section(".ksyms")));
extern void bpf_s_slot_step_save(const void *, unsigned, struct bpf_prog_aux *) __attribute__((section(".ksyms")));
/* Keep the service calls out of the entry function. First entry checkpoints;
 * second entry must restore that exact seed and finish through the same scope.
 */
__attribute__((noinline)) static unsigned s_slot_checkpoint(unsigned long long seed)
{
    unsigned long long saved = 0;
    if (!bpf_s_slot_step_read(&saved, sizeof(saved), (void *)0)) {
        saved = seed;
        bpf_s_slot_step_save(&saved, sizeof(saved), (void *)0);
        return 0;
    }
    return s_slot_mix(saved);
}
#endif
#ifdef S_SLOT_POINTER_RETURN
struct bpf_map {};
struct s_native_object { unsigned long long value; } __attribute__((preserve_access_index));
struct s_pointer_result {
#ifdef S_SLOT_POINTER_RETURN_WRONG_TYPE
    struct bpf_prog_aux __attribute__((btf_type_tag("kptr_untrusted"))) *value;
#else
    struct s_native_object __attribute__((btf_type_tag("kptr_untrusted"))) *value;
#endif
}
#if defined(S_SLOT_POINTER_RETURN_SAME_MAP) && !defined(S_SLOT_POINTER_RETURN_UNDECLARED)
__attribute__((btf_decl_tag("ebpfos.component.pointer_result")))
#endif
;
struct {
    int (*type)[6]; /* PERCPU_ARRAY */
    int (*max_entries)[1];
    unsigned *key;
    struct s_pointer_result *value;
} ebpfos_result __attribute__((section(".maps"), used));
#ifdef S_SLOT_POINTER_RETURN_SAME_MAP
/* Ordinary provider state can have the same kptr shape as its return slot. */
struct s_ordinary_pointer {
    struct s_native_object __attribute__((btf_type_tag("kptr_untrusted"))) *value;
}
#ifdef S_SLOT_POINTER_RETURN_AMBIGUOUS
__attribute__((btf_decl_tag("ebpfos.component.pointer_result")))
#endif
;
struct {
    int (*type)[6];
    int (*max_entries)[1];
    unsigned *key;
    struct s_ordinary_pointer *value;
} ordinary_pointer __attribute__((section(".maps"), used));
#endif
static void *(*lookup)(void *, const void *) = (void *)1;
extern void bpf_ebpfos_component_pointer_result(struct bpf_map *, struct bpf_prog_aux *)
    __attribute__((section(".ksyms")));
__attribute__((section("fentry/s_slot_pointer_return_body"), used)) int s_slot_program(struct frame *ctx)
{
    /* Retain the complete result type for stock kptr metadata. A bare
     * pointer-only debug reference is otherwise emitted as a FWD by Clang.
     */
    volatile unsigned result_type = __builtin_btf_type_id(*(struct s_native_object *)0, 0);
    (void)result_type;
    unsigned key = 0;
    struct s_pointer_result *result = lookup(&ebpfos_result, &key);
    if (!result) return 0;
#ifdef S_SLOT_POINTER_RETURN_SAME_MAP
    struct s_ordinary_pointer *ordinary = lookup(&ordinary_pointer, &key);
    if (ordinary) ordinary->value = (void *)0;
#endif
#ifdef S_SLOT_POINTER_RETURN_STACK
    struct s_native_object local = {.value = 123};
    result->value = &local;
#elif defined(S_SLOT_POINTER_RETURN_FORGED)
    result->value = (void *)1;
#elif defined(S_SLOT_POINTER_RETURN_WRONG_TYPE)
    result->value = (void *)0;
#elif defined(S_SLOT_POINTER_RETURN_STALE)
    if (!(int)ctx->args[1]) {
        result->value = (void *)ctx->args[0];
        return 0;
    }
#else
    result->value = (int)ctx->args[1] ? (void *)ctx->args[0] : (void *)0;
#endif
    bpf_ebpfos_component_pointer_result((void *)&ebpfos_result, (void *)0);
    return 0;
}
#elif defined(S_SLOT_POINTER_RESULT_NEGATIVE)
__attribute__((section("fentry/s_slot_pointer_body"), used)) int s_slot_program(struct frame *ctx)
{
    bpf_ebpfos_component_result(ctx->args[0], (void *)0);
    return 0;
}
#elif defined(S_SLOT_TYPED_ZERO)
static unsigned long long (*function_ip)(void *) = (void *)173;
static unsigned long long (*argument_count)(void *) = (void *)185;
static long (*function_argument)(void *, unsigned, unsigned long long *) = (void *)183;
__attribute__((section("fentry/s_slot_zero_body"), used)) int s_slot_program(struct frame *ctx)
{
    unsigned long long unused;
    long error = function_argument(ctx, 0, &unused);
    bpf_ebpfos_component_result((function_ip(ctx) ^ 0xfedcba9812345678ULL) +
        argument_count(ctx) + (error != -22), (void *)0);
    return 0;
}
#elif defined(S_SLOT_TYPED_SCALAR)
static unsigned long long (*function_ip)(void *) = (void *)173;
static unsigned long long (*argument_count)(void *) = (void *)185;
extern unsigned long long bpf_s_slot_expected_ip(void) __attribute__((section(".ksyms")));
#ifdef S_SLOT_HOLD_BODY
extern void bpf_s_slot_hold(void) __attribute__((section(".ksyms")));
#endif
#ifdef S_SLOT_EXPORT_FAULT
extern void bpf_ebpfos_component_fault(int) __attribute__((section(".ksyms")));
#endif
__attribute__((section("fentry/s_slot_native_body"), used)) int s_slot_program(struct frame *ctx)
{
    unsigned result = s_slot_mix(ctx->args[0]);
#ifdef S_SLOT_TYPED_TAIL
    result += ctx->args[11];
#endif
    if (function_ip(ctx) != bpf_s_slot_expected_ip() || argument_count(ctx) != 1)
        result = ~result;
#ifdef S_SLOT_HOLD_BODY
    bpf_s_slot_hold();
#endif
#ifdef S_SLOT_REPLACEMENT
    ++result;
#endif
    bpf_ebpfos_component_result(result, (void *)0);
#ifdef S_SLOT_EXPORT_FAULT
    bpf_ebpfos_component_fault(-5);
    bpf_ebpfos_component_fault(-22);
#endif
    return 0;
}
#elif defined(S_SLOT_TYPED_POINTER)
struct s_native_object { unsigned long long value; };
__attribute__((section("fentry/s_slot_pointer_body"), used)) int s_slot_program(struct frame *ctx)
{
    struct s_native_object *object = (void *)ctx->args[0];
    bpf_ebpfos_component_result(object->value + (long long)(int)ctx->args[1], (void *)0);
    return 0;
}
#elif defined(S_SLOT_AGGREGATE)
#ifdef S_SLOT_TYPED_AGGREGATE
__attribute__((section("fentry/s_slot_aggregate_body"), used)) int s_slot_program(struct frame *ctx)
#else
__attribute__((section("raw_tracepoint"), used)) unsigned long long s_slot_program(struct frame *ctx)
#endif
{
    unsigned long long result = ctx->args[0] + ctx->args[1] * 3 + ctx->args[2] * 5 + ctx->args[3] * 7 +
           ctx->args[4] * 11 + ctx->args[5] * 13 + ctx->args[6] * 17 + ctx->args[7] * 19;
#ifdef S_SLOT_TYPED_AGGREGATE
    bpf_ebpfos_component_result(result, (void *)0);
    return 0;
#else
    return result;
#endif
}
#else
__attribute__((section("raw_tracepoint"), used)) int s_slot_program(struct frame *ctx)
{
#ifdef S_SLOT_STEP_SUBPROGRAM
    unsigned key = 0;
    unsigned long long *entries = lookup(&slot_step_entries, &key);
    if (!entries)
        return 0;
    ++*entries;
    return s_slot_checkpoint(ctx->args[0]);
#elif defined(S_SLOT_PARENT) || defined(S_SLOT_RECURSION)
    extern unsigned long long bpf_s_slot_import(unsigned long long seed) __attribute__((section(".ksyms")));
#ifdef S_SLOT_RECURSION
    return bpf_s_slot_import(ctx->args[0]) >> 32;
#else
    unsigned sum = 0;
    for (unsigned i = 0; i < 32; i++) {
        unsigned long long result = bpf_s_slot_import(ctx->args[0]);
        if (result >> 32)
            return -1;
        sum += (unsigned)result;
    }
    return sum;
#endif
#else
#ifdef S_SLOT_HOLD_BODY
    extern void bpf_s_slot_hold(void) __attribute__((section(".ksyms")));
    bpf_s_slot_hold();
#endif
#ifdef S_SLOT_REPLACEMENT
    return s_slot_mix(ctx->args[0]) + 1;
#elif defined(S_SLOT_RAW_TAIL)
    return s_slot_mix(ctx->args[0]) + !!ctx->args[11];
#else
    return s_slot_mix(ctx->args[0]);
#endif
#endif
}
#endif
#endif
char s_slot_license[] __attribute__((section("license"), used)) = "GPL";
