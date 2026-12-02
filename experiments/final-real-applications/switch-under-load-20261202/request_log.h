#ifndef SWITCHPAUSE_REQUEST_LOG_H
#define SWITCHPAUSE_REQUEST_LOG_H
#include <errno.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

/* Observation in the existing benchmark, never in a kernel call path. */
static uint64_t switchpause_now_ns(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) { perror("clock_gettime"); exit(2); }
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static int switchpause_finished(void) {
    static __thread int initialized;
    static __thread uint64_t deadline;
    if (!initialized) {
        const char *value = getenv("SWITCHPAUSE_END_NS");
        deadline = value ? strtoull(value, NULL, 10) : 0;
        initialized = 1;
    }
    return deadline && switchpause_now_ns() >= deadline;
}

static void switchpause_record(const char *client, uint64_t latency_ns, int status) {
    static __thread FILE *stream;
    static __thread uint64_t last_flush;
    const char *directory = getenv("SWITCHPAUSE_LOG_DIR");
    uint64_t now;
    if (!directory) return;
    now = switchpause_now_ns();
    if (!stream) {
        char name[4096];
        int count = snprintf(name, sizeof(name), "%s/%s-%ld-%lu.csv", directory,
                             client, (long)getpid(), (unsigned long)pthread_self());
        if (count < 0 || (size_t)count >= sizeof(name)) { fputs("request log path too long\n", stderr); exit(2); }
        stream = fopen(name, "a");
        if (!stream) { perror("request log"); exit(2); }
        if (setvbuf(stream, NULL, _IOFBF, 1024 * 1024)) { perror("setvbuf"); exit(2); }
        if (fputs("completion_ns,benchmark_latency_ns,status\n", stream) < 0) { perror("request log header"); exit(2); }
    }
    if (fprintf(stream, "%llu,%llu,%d\n", (unsigned long long)now,
                (unsigned long long)latency_ns, status) < 0) { perror("request log write"); exit(2); }
    if (now - last_flush >= 100000000ULL) {
        if (fflush(stream)) { perror("request log flush"); exit(2); }
        last_flush = now;
    }
}
#endif
