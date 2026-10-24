// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/syscall.h>
#include <unistd.h>

#ifndef SCHED_EXT
#define SCHED_EXT 7
#endif
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr, "priority check line=%d errno=%d\n", __LINE__, errno); _exit(1); } } while (0)

#include "state_fields.h"

static unsigned query(int policy)
{
    unsigned checks = 0;
    int minimum = -1, maximum = -1;
    switch (policy) {
    case SCHED_FIFO: case SCHED_RR: minimum = 1; maximum = 99; break;
    case SCHED_OTHER: case SCHED_BATCH: case SCHED_IDLE:
    case SCHED_DEADLINE: case SCHED_EXT: minimum = maximum = 0; break;
    }
    errno = 0;
    CHECK(syscall(SYS_sched_get_priority_min, policy) == minimum);
    CHECK(errno == (minimum < 0 ? EINVAL : 0));
    errno = 0;
    CHECK(sched_get_priority_min(policy) == minimum);
    CHECK(errno == (minimum < 0 ? EINVAL : 0));
    errno = 0;
    CHECK(syscall(SYS_sched_get_priority_max, policy) == maximum);
    CHECK(errno == (maximum < 0 ? EINVAL : 0));
    errno = 0;
    CHECK(sched_get_priority_max(policy) == maximum);
    CHECK(errno == (maximum < 0 ? EINVAL : 0));
    return checks;
}

struct job { unsigned checks, state_checks; };
static void *worker(void *opaque)
{
    unsigned checks = 0;
    struct job *job = opaque;
    struct sched_param parameter = {0}, observed = {0};
    int policy = -1;
    CHECK(pthread_getschedparam(pthread_self(), &policy, &observed) == 0 && policy == SCHED_OTHER && observed.sched_priority == 0);
    CHECK(sched_getscheduler(0) == SCHED_OTHER);
    CHECK(pthread_setschedparam(pthread_self(), SCHED_OTHER, &parameter) == 0);
    CHECK(sched_getparam(0, &observed) == 0 && observed.sched_priority == 0);
    CHECK(syscall(SYS_sched_get_priority_min, policy) == 0);
    CHECK(sched_get_priority_max(policy) == 0);
    job->state_checks = state_worker();
    job->checks = checks;
    fprintf(stderr, "PRIORITY_THREAD parent=%d tid=%ld checks=%u errors=0\n", getpid(), syscall(SYS_gettid), checks);
    return NULL;
}

int main(void)
{
    const int policies[] = { SCHED_OTHER, SCHED_FIFO, SCHED_RR, SCHED_BATCH,
        SCHED_IDLE, SCHED_DEADLINE, SCHED_EXT, 4, -1, INT_MIN, INT_MAX,
        SCHED_OTHER | SCHED_RESET_ON_FORK, SCHED_FIFO | SCHED_RESET_ON_FORK,
        SCHED_RR | SCHED_RESET_ON_FORK };
    const int attribute_policies[] = { SCHED_OTHER, SCHED_FIFO, SCHED_RR };
    puts("case,policy_tests,checks,attribute_policies,normal_threads,worker_checks,state_checks,errors");
    for (unsigned round = 0; round < 64; ++round) {
        unsigned checks = 0;
        for (unsigned i = 0; i < sizeof(policies) / sizeof(*policies); ++i)
            checks += query(policies[i]);
        pthread_attr_t attribute;
        CHECK(pthread_attr_init(&attribute) == 0);
        for (unsigned i = 0; i < sizeof(attribute_policies) / sizeof(*attribute_policies); ++i) {
            int policy = attribute_policies[i], read_policy = -1;
            int minimum = policy == SCHED_OTHER ? 0 : 1, maximum = policy == SCHED_OTHER ? 0 : 99;
            struct sched_param parameter = { .sched_priority = minimum }, observed = {0};
            CHECK(pthread_attr_setschedpolicy(&attribute, policy) == 0);
            CHECK(pthread_attr_getschedpolicy(&attribute, &read_policy) == 0 && read_policy == policy);
            CHECK(pthread_attr_setschedparam(&attribute, &parameter) == 0);
            CHECK(pthread_attr_getschedparam(&attribute, &observed) == 0 && observed.sched_priority == minimum);
            parameter.sched_priority = minimum - 1;
            CHECK(pthread_attr_setschedparam(&attribute, &parameter) == EINVAL);
            CHECK(pthread_attr_getschedparam(&attribute, &observed) == 0 && observed.sched_priority == minimum);
            parameter.sched_priority = maximum;
            CHECK(pthread_attr_setschedparam(&attribute, &parameter) == 0);
            CHECK(pthread_attr_getschedparam(&attribute, &observed) == 0 && observed.sched_priority == maximum);
            parameter.sched_priority = maximum + 1;
            CHECK(pthread_attr_setschedparam(&attribute, &parameter) == EINVAL);
            CHECK(pthread_attr_getschedparam(&attribute, &observed) == 0 && observed.sched_priority == maximum);
            CHECK(pthread_attr_setschedpolicy(&attribute, policy | SCHED_RESET_ON_FORK) == EINVAL);
            CHECK(pthread_attr_getschedpolicy(&attribute, &read_policy) == 0 && read_policy == policy);
        }
        struct sched_param parameter = {0};
        CHECK(pthread_attr_setschedpolicy(&attribute, SCHED_OTHER) == 0);
        CHECK(pthread_attr_setschedparam(&attribute, &parameter) == 0);
        CHECK(pthread_attr_setinheritsched(&attribute, PTHREAD_EXPLICIT_SCHED) == 0);
        struct field_state field = state_begin();
        struct job job = {0};
        pthread_t thread;
        CHECK(pthread_create(&thread, &attribute, worker, &job) == 0);
        CHECK(pthread_join(thread, NULL) == 0);
        CHECK(job.checks == 6);
        checks += job.checks;
        CHECK(pthread_attr_destroy(&attribute) == 0);
        unsigned state_checks = field.checks + job.state_checks + state_finish(&field);
        printf("%u,14,%u,3,1,%u,%u,0\n", round, checks, job.checks, state_checks);
    }
    return 0;
}
