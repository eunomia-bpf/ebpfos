// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <dirent.h>
#include <fcntl.h>
#include <sched.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include "../../../runtime/link/include/cooperative_views.h"

#define REQUIRE(x) do { if (!(x)) { fprintf(stderr, "shared fs line=%d errno=%d\n", __LINE__, errno); _exit(2); } } while (0)
#define EXPECT(x) do { ++checks; REQUIRE(x); } while (0)
#define ROUNDS 64U
struct record { pid_t pid, group; uint64_t begin_ns, end_ns; unsigned checks, files; };
struct shared {
    pthread_barrier_t begin, end;
    atomic_uint handoff_closed, turn;
    unsigned original_mask;
    struct record result[2];
};
struct argument { struct shared *shared; unsigned group; int compiled; };
static uint64_t timestamp(void)
{
    struct timespec t;
    REQUIRE(clock_gettime(CLOCK_MONOTONIC, &t) == 0);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
static void boundary(pthread_barrier_t *barrier)
{
    int rc = pthread_barrier_wait(barrier);
    REQUIRE(rc == 0 || rc == PTHREAD_BARRIER_SERIAL_THREAD);
}
static unsigned file_mode(const char *phase, unsigned mode)
{
    unsigned checks = 0;
    char path[128];
    snprintf(path, sizeof(path), "/output/shared-fs-%d-%s", getpid(), phase);
    int fd = open(path, O_CREAT | O_EXCL | O_WRONLY | O_CLOEXEC, 0777);
    EXPECT(fd >= 0);
    struct stat info;
    EXPECT(fstat(fd, &info) == 0 && (info.st_mode & 0777) == mode);
    EXPECT(close(fd) == 0);
    EXPECT(unlink(path) == 0);
    return checks;
}
static void await_turn(struct shared *shared, unsigned turn)
{
    while (atomic_load_explicit(&shared->turn, memory_order_acquire) != turn) usleep(100);
}
static void next_turn(struct shared *shared, unsigned turn)
{
    atomic_store_explicit(&shared->turn, turn, memory_order_release);
}
static int caller(void *opaque)
{
    struct argument *argument = opaque;
    struct shared *shared = argument->shared;
    unsigned group = argument->group, checks = 0, files = 0;
    alarm(25);
    REQUIRE(setpgid(0, 0) == 0);
    struct rt_cooperative_views views = {0};
    if (argument->compiled) {
        REQUIRE(rt_cooperative_open(&views, "/task-manager.o") == 0 && views.count == 2);
        REQUIRE(rt_cooperative_begin(&views, group) == 0);
        int offered[2] = {views.descriptors[0], views.descriptors[1]};
        REQUIRE(rt_cooperative_retire(&views, 0) == 0 && rt_cooperative_retire(&views, 1) == 0);
        for (unsigned i = 0; i < 2; ++i) {
            errno = 0;
            REQUIRE(fcntl(offered[i], F_GETFD) == -1 && errno == EBADF);
        }
    }
    long original_personality = syscall(SYS_personality, 0xffffffffUL);
    EXPECT(original_personality >= 0);
    unsigned personality_value = group ? PER_LINUX : PER_LINUX32;
    EXPECT(personality(personality_value) == original_personality);
    shared->result[group].pid = getpid();
    shared->result[group].group = getpgrp();
    while (!atomic_load_explicit(&shared->handoff_closed, memory_order_acquire)) usleep(100);
    shared->result[group].begin_ns = timestamp();
    boundary(&shared->begin);
    for (unsigned round = 0; round < ROUNDS; ++round) {
        if (!group) {
            await_turn(shared, 0);
            EXPECT(syscall(SYS_personality, 0xffffffffUL) == PER_LINUX32);
            long previous = syscall(SYS_umask, 010077);
            EXPECT(previous >= 0 && previous <= 0777);
            if (!round) shared->original_mask = previous;
            EXPECT((unsigned)previous == shared->original_mask);
            checks += file_mode("writer-original", 0700); ++files;
            next_turn(shared, 1);
            await_turn(shared, 2);
            EXPECT(syscall(SYS_personality, 0xffffffffUL) == PER_LINUX32);
            checks += file_mode("reader-original", 0750); ++files;
            EXPECT(syscall(SYS_umask, shared->original_mask) == 0027);
            next_turn(shared, 3);
        } else {
            await_turn(shared, 1);
            checks += file_mode("reader-replacement", 0700); ++files;
            EXPECT(syscall(SYS_personality, 0xffffffffUL) == PER_LINUX);
            EXPECT(umask(0170027) == 0077);
            checks += file_mode("writer-replacement", 0750); ++files;
            EXPECT(personality(PER_LINUX32) == PER_LINUX);
            EXPECT(syscall(SYS_personality, 0xffffffffUL) == PER_LINUX32);
            EXPECT(personality(PER_LINUX) == PER_LINUX32);
            EXPECT(syscall(SYS_personality, 0xffffffffUL) == PER_LINUX);
            next_turn(shared, 2);
            await_turn(shared, 3);
            checks += file_mode("restored-replacement", 0777 & ~shared->original_mask); ++files;
            next_turn(shared, 0);
        }
    }
    boundary(&shared->end);
    shared->result[group].end_ns = timestamp();
    EXPECT(personality(original_personality) == personality_value);
    shared->result[group].checks = checks;
    shared->result[group].files = files;
    if (argument->compiled) {
        REQUIRE(rt_cooperative_finish(&views, 0) == 0);
        REQUIRE(rt_cooperative_close(&views) == 0);
    }
    return 0;
}
int main(void)
{
    alarm(30);
    const char *text = getenv("RT_WORKLOAD_VIEW_FDS");
    int compiled = text != NULL, offered[2] = {-1, -1};
    if (compiled) {
        char extra;
        REQUIRE(sscanf(text, "%d,%d%c", &offered[0], &offered[1], &extra) == 2);
        REQUIRE(offered[0] >= 0 && offered[1] >= 0 && offered[0] != offered[1]);
    }
    struct shared *shared = mmap(NULL, sizeof(*shared), PROT_READ | PROT_WRITE,
        MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    REQUIRE(shared != MAP_FAILED);
    atomic_init(&shared->handoff_closed, 0);
    atomic_init(&shared->turn, 0);
    pthread_barrierattr_t attribute;
    REQUIRE(pthread_barrierattr_init(&attribute) == 0);
    REQUIRE(pthread_barrierattr_setpshared(&attribute, PTHREAD_PROCESS_SHARED) == 0);
    REQUIRE(pthread_barrier_init(&shared->begin, &attribute, 2) == 0);
    REQUIRE(pthread_barrier_init(&shared->end, &attribute, 2) == 0);
    REQUIRE(pthread_barrierattr_destroy(&attribute) == 0);
    pid_t children[2];
    struct argument arguments[2];
    void *stacks[2];
    const size_t stack_bytes = 1024 * 1024;
    for (unsigned group = 0; group < 2; ++group) {
        stacks[group] = mmap(NULL, stack_bytes, PROT_READ | PROT_WRITE,
            MAP_PRIVATE | MAP_ANONYMOUS | MAP_STACK, -1, 0);
        REQUIRE(stacks[group] != MAP_FAILED);
        arguments[group] = (struct argument){shared, group, compiled};
        children[group] = clone(caller, (char *)stacks[group] + stack_bytes, CLONE_FS | SIGCHLD, &arguments[group]);
        REQUIRE(children[group] >= 0);
    }
    if (compiled) for (unsigned i = 0; i < 2; ++i) REQUIRE(close(offered[i]) == 0);
    atomic_store_explicit(&shared->handoff_closed, 1, memory_order_release);
    for (unsigned group = 0; group < 2; ++group) {
        int status = 0;
        REQUIRE(waitpid(children[group], &status, 0) == children[group]);
        REQUIRE(WIFEXITED(status) && WEXITSTATUS(status) == 0);
        REQUIRE(munmap(stacks[group], stack_bytes) == 0);
    }
    unsigned parent_checks = file_mode("parent-restored", 0777 & ~shared->original_mask);
    REQUIRE(parent_checks > 0);
    FILE *ids = fopen("/output/shared-fs-ids.csv", "w");
    REQUIRE(ids != NULL);
    fputs("group,pid,pgrp,begin_ns,end_ns,original_mask,offered_fds_closed,errors\n", ids);
    puts("group,rounds,state_checks,files_checked,shared_fs,private_task,errors");
    for (unsigned group = 0; group < 2; ++group) {
        struct record *record = &shared->result[group];
        REQUIRE(record->pid == children[group] && record->group == children[group]);
        fprintf(ids, "%u,%d,%d,%llu,%llu,%u,1,0\n", group, record->pid, record->group,
            (unsigned long long)record->begin_ns, (unsigned long long)record->end_ns, shared->original_mask);
        printf("%u,%u,%u,%u,1,1,0\n", group, ROUNDS, record->checks, record->files);
    }
    REQUIRE(fclose(ids) == 0);
    REQUIRE(pthread_barrier_destroy(&shared->begin) == 0 && pthread_barrier_destroy(&shared->end) == 0);
    REQUIRE(munmap(shared, sizeof(*shared)) == 0);
    return 0;
}
