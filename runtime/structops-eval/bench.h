// SPDX-License-Identifier: MIT
#ifndef EBPFOS_STRUCTOPS_BENCH_H
#define EBPFOS_STRUCTOPS_BENCH_H

#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>

static inline uint64_t bench_now_ns(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &ts)) return 0;
    return (uint64_t)ts.tv_sec * 1000000000ULL + ts.tv_nsec;
}

static inline void bench_report(const char *kind, const char *phase, unsigned int n,
                         uint64_t a, uint64_t b, uint64_t c)
{
    uint64_t middle = a < b ? (b < c ? b : (a < c ? c : a))
                            : (a < c ? a : (b < c ? c : b));
    printf("L1_BENCH kind=%s phase=%s calls=%u median_ns=%llu samples_ns=%llu,%llu,%llu\n",
           kind, phase, n, (unsigned long long)middle,
           (unsigned long long)a, (unsigned long long)b,
           (unsigned long long)c);
}

static inline int bench_null_write(int fd, const char *phase)
{
    const unsigned int n = 50000;
    uint64_t samples[3];
    char byte = 'x';
    unsigned int i, pass;

    for (i = 0; i < 1000; i++)
        if (write(fd, &byte, 1) != 1) return -1;
    for (pass = 0; pass < 3; pass++) {
        uint64_t start = bench_now_ns();
        for (i = 0; i < n; i++)
            if (write(fd, &byte, 1) != 1) return -1;
        samples[pass] = (bench_now_ns() - start) / n;
    }
    bench_report("mem-null-write", phase, n,
                 samples[0], samples[1], samples[2]);
    return 0;
}

#endif
