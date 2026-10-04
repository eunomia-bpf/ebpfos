// SPDX-License-Identifier: GPL-2.0-only
/* Exercise real root lease drain, closed-gate fallback and close-to-resume. */
#define _GNU_SOURCE
#include "bench.h"
#include <linux/ebpfos_root.h>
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

static int bench;
static struct s_lease_probe_request hold;
static int hold_error;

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
    if (ioctl(bench, S_LEASE_HOLD, &hold)) hold_error = errno;
    return NULL;
}

static struct ebpfos_ioc_function_route stats(int control, const char *symbol)
{
    struct ebpfos_ioc_function_route request = {
        .enable = 1,
    };
    snprintf(request.symbol, sizeof(request.symbol), "%s", symbol);
    if (ioctl(control, EBPFOS_IOC_FUNCTION_ROUTE, &request)) fail("stats");
    return request;
}

int main(int argc, char **argv)
{
    struct ebpfos_ioc_root_quiesce gate = {};
    struct s_lease_probe_request state = {};
    struct s_bench_request call = {.calls = 1};
    struct ebpfos_ioc_function_route before, after;
    uint64_t start, returned, checksum;
    pthread_t worker;
    int control, other;
    if (argc < 4 || argc > 15) return 2;
    alarm(10);
    hold.object_id = gate.object_id = strtoull(argv[1], NULL, 0);
    hold.role = strtoull(argv[2], NULL, 0);
    hold.usecs = 200000;
    gate.expected_epoch = 1;
    for (int i = 4; i < argc; i++) call.args[i-4] = strtoull(argv[i], NULL, 0);
    bench = open("/dev/s-composed-bench", O_RDWR | O_CLOEXEC);
    control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
    other = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
    if (bench < 0 || control < 0 || other < 0) fail("open");
    pin(0);
    if (pthread_create(&worker, NULL, holder, NULL)) fail("thread");
    start = now();
    do {
        if (ioctl(bench, S_LEASE_STATE, &state)) fail("lease state");
        if (now() - start > 2000000000) fail("lease did not start");
        if (state.state != 1) usleep(1000);
    } while (state.state != 1);
    start = now();
    if (ioctl(control, EBPFOS_IOC_ROOT_QUIESCE, &gate)) fail("quiesce");
    returned = now();
    if (ioctl(bench, S_LEASE_STATE, &state)) fail("drain state");
    if (!state.exited_ns || state.exited_ns > returned || state.entered_ns > start)
        fail("premature root drain");
    if (pthread_join(worker, NULL) || hold_error) fail("lease holder");
    if (ioctl(other, EBPFOS_IOC_ROOT_QUIESCE, &gate) != -1 || errno != EBUSY)
        fail("second root quiesce not busy");
    before = stats(control, argv[3]);
    if (ioctl(bench, S_BENCH_CALL, &call)) fail("closed call");
    checksum = call.result;
    after = stats(control, argv[3]);
    if (before.component_calls != after.component_calls ||
        after.native_fallbacks <= before.native_fallbacks)
        fail("closed root entered compiled provider");
    if (ioctl(control, EBPFOS_IOC_ROOT_RESUME)) fail("resume");
    if (ioctl(control, EBPFOS_IOC_ROOT_QUIESCE, &gate)) fail("requiesce");
    close(control); /* Owning control-session release resumes admission. */
    before = stats(other, argv[3]);
    if (ioctl(bench, S_BENCH_CALL, &call)) fail("resumed call");
    after = stats(other, argv[3]);
    if (call.result != checksum || after.component_calls <= before.component_calls)
        fail("root did not resume on close");
    printf("S_ROOT_RCU_DRAIN_PASS held_ns=%llu drain_ns=%llu closed_fallback=1 close_resumed=1 checksum=%llu\n",
           (unsigned long long)(state.exited_ns-state.entered_ns),
           (unsigned long long)(returned-start), (unsigned long long)checksum);
    close(other);
    close(bench);
    return 0;
}
