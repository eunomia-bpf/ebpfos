// SPDX-License-Identifier: GPL-2.0-only
/* Normal loads only: the deliberately invalid addresses are never executed. */
#include "kops_fixture.h"
typedef unsigned long long u64;
struct kops_words { u64 words[8]; };
#if CASE == 11
static const struct kops_words readonly_words = {};
#endif
#if CASE == 24
extern void bpf_rcu_read_lock(void) __attribute__((section(".ksyms")));
extern void bpf_rcu_read_unlock(void) __attribute__((section(".ksyms")));
#endif
KOPS_ENTRY u64 kops_control(struct kops_words *input)
{
    if (!input)
        return 0;
    u64 count = 8;
    void *to = &input->words[0];
    const void *from = &input->words[2];
#if CASE == 11
    to = (void *)&readonly_words;
#elif CASE == 12
    count = input->words[7];
#elif CASE == 13 || CASE == 15
    to = (void *)input->words[7];
    from = to;
#elif CASE == 14
    u64 local = 0;
    to = &local;
#elif CASE == 18
    count = 80;
#elif CASE == 19
    from = &input->words[7];
    count = 16;
#endif
#if CASE == 15 || CASE == 24
    count = 0;
#endif
#if CASE == 24
    u64 value;
    bpf_rcu_read_lock();
#endif
#if CASE == 1 || CASE == 3 || CASE == 5 || CASE == 7 || CASE == 17 || CASE == 21 || CASE == 25
    __asm__ volatile("1: rep stosb\n"
#else
    __asm__ volatile("1: rep movsb\n"
#endif
#if (CASE >= 4 && CASE <= 8) || CASE >= 20
        "nop; nop; nop\n"
        ".pushsection .altinstr_replacement,\"ax\"\n"
        "3: "
#if CASE == 6 || (CASE >= 20 && CASE != 21)
        "call rep_movs_alternative"
#if CASE == 23
        "+1"
#endif
        "\n"
#elif CASE == 7 || CASE == 21
        "call rep_stos_alternative\n"
#else
        "ud2\n"
#endif
        "4:\n.popsection\n"
        ".pushsection .altinstructions,\"a\"\n"
        ".long 1b-.,3b-.\n"
#if CASE == 6
        ".long 65536+580\n"
#elif CASE == 7
        ".long 65536+395\n"
#elif CASE == 8 || CASE >= 20
        ".long 117\n"
#else
        ".long 65536+117\n"
#endif
        ".byte 5,4b-3b\n.popsection\n"
#endif
        "2:\n"
#if (CASE >= 2 && CASE <= 10) || CASE == 17 || CASE >= 20
        ".pushsection __ex_table,\"a\"\n"
        ".balign 4\n.long 1b-.,"
#if CASE == 10
        "1b-.\n"
#else
        "2b-.\n"
#endif
#if CASE == 9
        ".long 2\n"
#else
        ".long 3\n"
#endif
        ".popsection\n"
#endif
#if CASE == 24
        : "=r"(value), "+r"(to), "+r"(from), "+r"(count) : : "memory");
    bpf_rcu_read_unlock();
    return value;
#elif CASE == 1 || CASE == 3 || CASE == 5 || CASE == 7 || CASE == 17 || CASE == 21 || CASE == 25
        : "+r"(to), "+r"(count) : "r"((u64)0) : "memory");
#else
        : "+r"(to), "+r"(from), "+r"(count) : : "memory"
#if CASE == 6 || CASE >= 20
        , "rax"
#endif
        );
#endif
#if CASE == 22
    __asm__ volatile(".globl rep_movs_alternative\nrep_movs_alternative:\nnop" : : : "memory");
#endif
#if CASE == 16 || CASE == 17
    return *(volatile u64 *)to;
#endif
    return count;
}
