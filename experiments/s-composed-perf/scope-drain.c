// SPDX-License-Identifier: GPL-2.0-only
/* Disable waits for actual output commit, beyond the nested root lease. */
#define _GNU_SOURCE
#include "bench.h"
#include <linux/ebpfos.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

static int bench, hold_error;
static struct s_bench_request call = {.calls = 1};

static void fail(const char *message)
{
    perror(message);
    exit(1);
}

static uint64_t now(void)
{
    struct timespec time;
    if (clock_gettime(CLOCK_MONOTONIC, &time)) fail("clock");
    return (uint64_t)time.tv_sec * 1000000000 + time.tv_nsec;
}

static void pin(unsigned cpu)
{
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu, &set);
    if (sched_setaffinity(0, sizeof(set), &set)) fail("affinity");
}

static void *holder(void *unused)
{
    (void)unused;
    pin(1);
    if (ioctl(bench, S_SCOPE_HOLD, &call)) hold_error = errno;
    return NULL;
}

static void route(int control, struct ebpfos_ioc_function_route *request)
{
    if (ioctl(control, EBPFOS_IOC_FUNCTION_ROUTE, request)) fail("route");
}

int main(int argc, char **argv)
{
    struct s_lease_probe_request state = {};
    struct ebpfos_ioc_function_route request = {.enable = 1}, saved;
    uint64_t start, returned, checksum, entries;
    pthread_t worker;
    int control;
    if (argc < 2 || argc > 13) return 2;
    alarm(10);
    snprintf(request.symbol, sizeof(request.symbol), "%s", argv[1]);
    for (int i = 2; i < argc; i++) call.args[i-2] = strtoull(argv[i], NULL, 0);
    bench = open("/dev/s-composed-bench", O_RDWR | O_CLOEXEC);
    control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
    if (bench < 0 || control < 0) fail("open");
    pin(0);
    route(control, &request);
    saved = request;
    if (pthread_create(&worker, NULL, holder, NULL)) fail("thread");
    start = now();
    do {
        if (ioctl(bench, S_SCOPE_STATE, &state)) fail("scope state");
        if (now() - start > 2000000000) fail("scope did not start");
        if (state.state != 1) usleep(1000);
    } while (state.state != 1);
    start = now();
    request.enable = 0;
    route(control, &request);
    returned = now();
    if (ioctl(bench, S_SCOPE_STATE, &state)) fail("drain state");
    if (!state.exited_ns || state.exited_ns > returned || state.entered_ns > start)
        fail("premature scope drain");
    if (pthread_join(worker, NULL) || hold_error) fail("scope holder");
    if (request.component_calls <= saved.component_calls) fail("missing held commit");
    entries = request.component_calls;
    checksum = call.result;
    if (ioctl(bench, S_BENCH_CALL, &call)) fail("disabled call");
    route(control, &request);
    if (call.result != checksum || request.component_calls != entries)
        fail("disabled route committed");
    saved.enable = 1;
    route(control, &saved);
    if (ioctl(bench, S_BENCH_CALL, &call)) fail("reenabled call");
    route(control, &saved);
    if (call.result != checksum || saved.component_calls <= entries)
        fail("route did not resume");
    printf("S_SCOPE_RCU_DRAIN_PASS held_ns=%llu drain_ns=%llu after_root_before_commit=1 native_after_disable=1 restored=1 checksum=%llu\n",
           (unsigned long long)(state.exited_ns-state.entered_ns),
           (unsigned long long)(returned-start), (unsigned long long)checksum);
    close(control);
    close(bench);
    return 0;
}
