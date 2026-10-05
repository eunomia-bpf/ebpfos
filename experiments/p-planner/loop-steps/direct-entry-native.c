// SPDX-License-Identifier: GPL-2.0-only
/* Native oracle for the actual compiler-emitted typed entry, not an ABI stub. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#ifdef RESULT_ENTRY
#ifdef RESULT_SIGNED
typedef int8_t source_result;
#else
typedef uint64_t source_result;
#endif
extern source_result baseline(volatile uint64_t *, volatile uint64_t *, uint64_t,
                         uint64_t);
extern source_result ebpfos_function_entry(volatile uint64_t *, volatile uint64_t *,
                                     uint64_t, uint64_t);
#else
extern void baseline(volatile uint64_t *, volatile uint64_t *, uint64_t);
extern void ebpfos_function_entry(volatile uint64_t *, volatile uint64_t *,
                                  uint64_t);
#endif
extern uint64_t prelude, baseline_prelude;
#ifdef PUBLISHED_ENTRY
extern int ebpfos_program(const uint64_t *);
#endif
static unsigned char frame[64];
static unsigned frame_size, valid, pending, saves;

int bpf_ebpfos_function_step_read(void *dst, unsigned size, void *aux)
{
        if (!valid || size != frame_size) return 0;
        memcpy(dst, frame, size);
        return 1;
}

void bpf_ebpfos_function_step_save(const void *src, unsigned size, void *aux)
{
        if (!size || size > sizeof(frame)) __builtin_trap();
        memcpy(frame, src, size);
        frame_size = size;
        valid = pending = 1;
        ++saves;
}

int main(void)
{
        uint64_t seed = 7;
        for (unsigned case_id = 0; case_id < 1000; ++case_id) {
                const unsigned edges[] = {0, 1, 63, 64, 65, 128, 129, 1024};
                seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
                uint64_t n = case_id < 8 ? edges[case_id] : seed % 1024 + 1;
                uint64_t stop = 0;
#ifdef RESULT_ENTRY
                if (n && case_id > 7 && case_id % 3 == 0) stop = seed % n;
#else
                if (!n) n = 1; /* The void source has a do-while loop. */
#endif
                uint64_t a[2] = {77, n}, b[2] = {77, n};
                uint64_t x[2] = {99, 0}, y[2] = {99, 0};
                prelude = baseline_prelude = valid = saves = 0;
#ifdef RESULT_ENTRY
                source_result expected = baseline(a, x, seed, stop), result;
#else
                baseline(a, x, seed);
#endif
                do {
                        pending = 0;
#ifdef PUBLISHED_ENTRY
                        const uint64_t context[] = {(uintptr_t)b, (uintptr_t)y, seed, stop};
                        if (ebpfos_program(context)) {
                                fputs("published context status is not zero\n", stderr);
                                return 1;
                        }
#elif defined(RESULT_ENTRY)
                        result = ebpfos_function_entry(b, y, seed, stop);
                        if (pending && result) {
                                fputs("yield exposed a source result\n", stderr);
                                return 1;
                        }
#else
                        ebpfos_function_entry(b, y, seed);
#endif
                } while (pending);
                unsigned iterations = n - stop;
                unsigned expected_saves = iterations ? (iterations - 1) / 64 : 0;
                if (memcmp(a, b, sizeof(a)) || memcmp(x, y, sizeof(x)) ||
                    a[0] != 77 || x[0] != 99 || prelude != 1 ||
                    baseline_prelude != 1 || saves != expected_saves
#if defined(RESULT_ENTRY) && !defined(PUBLISHED_ENTRY)
                    || result != expected
#endif
                ) {
                        fprintf(stderr, "direct entry mismatch case=%u n=%llu saves=%u\n",
                                case_id, (unsigned long long)n, saves);
                        return 1;
                }
        }
#ifdef PUBLISHED_ENTRY
        puts("LOOP_PUBLISHED_PASS cases=1000 context=unchanged prelude=once");
#elif defined(RESULT_ENTRY)
#ifdef RESULT_SIGNED
        puts("LOOP_DIRECT_SIGNED_PASS cases=1000 result=final-only");
#else
        puts("LOOP_DIRECT_RESULT_PASS cases=1000 result=final-only");
#endif
#else
        puts("LOOP_DIRECT_VOID_PASS cases=1000 prelude=once");
#endif
        return 0;
}
