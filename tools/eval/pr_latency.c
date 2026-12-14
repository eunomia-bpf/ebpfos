// SPDX-License-Identifier: GPL-2.0-only
/* Guest-only timing for the two-entry diagnostic component. */
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <errno.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#include "component_version.h"

static void check(int result, const char *stage)
{
    if (result < 0) {
        fprintf(stderr, "%s failed (%d, errno %d)\n", stage, result, errno);
        exit(1);
    }
}

static unsigned long long now(void)
{
    struct timespec t;

    check(clock_gettime(CLOCK_MONOTONIC_RAW, &t), "clock");
    return t.tv_sec * 1000000000ULL + t.tv_nsec;
}

static double ordinary(int calls)
{
    long total = 0, pid = getpid();
    unsigned long long start = now();

    for (int i = 0; i < calls; i++)
        total += syscall(SYS_getpid);
    double elapsed = now() - start;
    check(total == pid * calls ? 0 : -1, "getpid");
    return elapsed / calls;
}

static struct rt_component_version *load(enum bpf_safety_policy policy,
                                         unsigned long long *elapsed)
{
    const char *names[] = {"__x64_sys_getpgid", "__x64_sys_getsid"};
    struct rt_component_version *v;

    check(rt_component_version_open("/pair.o", names, 2, names, 2, &v), "open");
    check(rt_component_version_set_policy(v, policy), "policy");
    unsigned long long start = now();
    check(rt_component_version_load(v, NULL, NULL), "load");
    *elapsed = now() - start;
    for (int i = 0; i < 2; i++) {
        struct bpf_prog_info info = {};
        unsigned int size = sizeof(info);
        int fd = rt_component_version_program(v, i);

        check(bpf_prog_get_info_by_fd(fd, &info, &size), "info");
        check(info.tier == BPF_PROG_TIER_VERIFIED && info.safety_policy == policy
              ? 0 : -1, "tier or policy");
    }
    return v;
}

static void verify_pair(long expected_pgid, long expected_sid)
{
    long pgid = syscall(SYS_getpgid, 0), sid = syscall(SYS_getsid, 0);
    if (pgid != expected_pgid || sid != expected_sid) {
        fprintf(stderr, "expected (%ld,%ld), got (%ld,%ld)\n",
                expected_pgid, expected_sid, pgid, sid);
        exit(1);
    }
}

int main(int argc, char **argv)
{
    if (argc != 3)
        return 2;
    int rounds = atoi(argv[1]), calls = atoi(argv[2]);
    cpu_set_t cpus;
    CPU_ZERO(&cpus);
    CPU_SET(0, &cpus);
    check(sched_setaffinity(0, sizeof(cpus), &cpus), "affinity");
    long pgid = syscall(SYS_getpgid, 0), sid = syscall(SYS_getsid, 0);
    check(pgid >= 0 && sid >= 0 && pgid != 63001 && sid != 63002 ? 0 : -1, "initial");
    puts("round,ordinary,active,safe,livepatch,publish,rollback");
    for (int i = 0; i < rounds; i++) {
        struct rt_component_version *v[2];
        unsigned long long ns[2], start, publish, rollback;
        double before = ordinary(calls);

        /* Alternate which profile pays for the first load. */
        for (int j = 0; j < 2; j++) {
            int p = (i + j) % 2 ? BPF_POLICY_SAFE : BPF_POLICY_LIVEPATCH;
            v[p] = load(p, &ns[p]);
        }
        start = now();
        int link = rt_component_version_bind_cgroup(v[BPF_POLICY_SAFE], "/sys/fs/cgroup/pair");
        publish = now() - start;
        check(link, "publish");
        verify_pair(63001, 63002);
        double active = ordinary(calls);

        start = now();
        check(rt_component_link_detach(link), "rollback");
        rollback = now() - start;
        verify_pair(pgid, sid);
        close(link);
        rt_component_version_close(v[BPF_POLICY_SAFE]);
        rt_component_version_close(v[BPF_POLICY_LIVEPATCH]);
        printf("%d,%.6f,%.6f,%llu,%llu,%llu,%llu\n", i, before, active,
               ns[BPF_POLICY_SAFE], ns[BPF_POLICY_LIVEPATCH], publish, rollback);
        fflush(stdout);
    }
    return 0;
}
