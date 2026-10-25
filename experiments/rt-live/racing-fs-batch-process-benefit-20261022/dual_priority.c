// SPDX-License-Identifier: GPL-2.0-only
#define main priority_main
#include "priority.c"
#undef main
#include <stdatomic.h>
#include <dirent.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <time.h>
#include "../../../runtime/link/include/cooperative_views.h"

#define REQUIRE(x) do { if (!(x)) { fprintf(stderr, "dual priority line=%d errno=%d\n", __LINE__, errno); _exit(2); } } while (0)
struct paired {
    pthread_barrier_t begin, end;
    atomic_uint handoff_closed, leader_reaped[2], done[2];
    struct { pid_t pid, group; uint64_t begin_ns, end_ns, leader_reaped_ns; unsigned closed, executed, only_memory; } child[2];
};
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
static void caller(struct paired *shared, unsigned group, int compiled, int memory)
{
    alarm(25);
    REQUIRE(setpgid(0, 0) == 0);
    struct rt_cooperative_views views = {0};
    if (compiled) {
        REQUIRE(rt_cooperative_open(&views, "/task-manager.o") == 0 && views.count == 2);
        REQUIRE(rt_cooperative_begin(&views, group) == 0);
        int offered[2] = { views.descriptors[0], views.descriptors[1] };
        REQUIRE(rt_cooperative_retire(&views, 0) == 0);
        REQUIRE(rt_cooperative_retire(&views, 1) == 0);
        for (unsigned i = 0; i < 2; ++i) {
            errno = 0;
            REQUIRE(fcntl(offered[i], F_GETFD) == -1 && errno == EBADF);
        }
    }
    shared->child[group].pid = getpid();
    shared->child[group].group = getpgrp();
    shared->child[group].closed = 1;
    int executable = open("/dual-priority", O_PATH | O_CLOEXEC);
    REQUIRE(executable >= 0);
    REQUIRE(syscall(SYS_close_range, 3u, ~0u, CLOSE_RANGE_CLOEXEC) == 0);
    REQUIRE(fcntl(memory, F_SETFD, 0) == 0);
    char memory_text[32], group_text[16], executable_text[32];
    snprintf(memory_text, sizeof(memory_text), "%d", memory);
    snprintf(group_text, sizeof(group_text), "%u", group);
    snprintf(executable_text, sizeof(executable_text), "%d", executable);
    char *arguments[] = {"dual-priority", "--resume", memory_text, group_text, executable_text, NULL};
    syscall(SYS_execveat, executable, "", arguments, environ, AT_EMPTY_PATH);
    REQUIRE(0);
}
static void resumed(int memory, unsigned group, int executable)
{
    alarm(25);
    REQUIRE(group < 2);
    struct paired *shared = mmap(NULL, sizeof(*shared), PROT_READ | PROT_WRITE, MAP_SHARED, memory, 0);
    REQUIRE(shared != MAP_FAILED);
    REQUIRE(getpid() == shared->child[group].pid && getpgrp() == shared->child[group].group);
    pid_t descendant = fork();
    REQUIRE(descendant >= 0);
    if (descendant) _exit(0);
    alarm(25);
    shared->child[group].pid = getpid();
    while (!atomic_load_explicit(&shared->leader_reaped[0], memory_order_acquire) ||
           !atomic_load_explicit(&shared->leader_reaped[1], memory_order_acquire)) usleep(1000);
    REQUIRE(getpid() != shared->child[group].group && getppid() != shared->child[group].group);

    errno = 0;
    REQUIRE(fcntl(executable, F_GETFD) == -1 && errno == EBADF);
    REQUIRE(fcntl(memory, F_GETFD) == 0);
    DIR *directory = opendir("/proc/self/fd");
    REQUIRE(directory != NULL);
    struct dirent *entry;
    while ((entry = readdir(directory))) {
        char *end;
        long fd = strtol(entry->d_name, &end, 10);
        if (*end || fd <= 2 || fd == memory || fd == dirfd(directory)) continue;
        REQUIRE(0);
    }
    REQUIRE(closedir(directory) == 0);
    shared->child[group].executed = shared->child[group].only_memory = 1;
    while (!atomic_load_explicit(&shared->handoff_closed, memory_order_acquire)) usleep(1000);
    char path[80];
    snprintf(path, sizeof(path), "/output/priority-pair-%u.csv", group);
    REQUIRE(freopen(path, "w", stdout) != NULL);
    shared->child[group].begin_ns = timestamp();
    boundary(&shared->begin);
    REQUIRE(priority_main() == 0 && fflush(stdout) == 0);
    shared->child[group].end_ns = timestamp();
    boundary(&shared->end);
    REQUIRE(fclose(stdout) == 0);
    atomic_store_explicit(&shared->done[group], 1, memory_order_release);
    REQUIRE(munmap(shared, sizeof(*shared)) == 0 && close(memory) == 0);
    _exit(0);
}
int main(int argc, char **argv)
{
    if (argc == 5 && !strcmp(argv[1], "--resume")) {
        unsigned group = 0;
        int memory = -1, executable = -1;
        char extra;
        REQUIRE(sscanf(argv[2], "%d%c", &memory, &extra) == 1 && memory >= 0);
        REQUIRE(sscanf(argv[3], "%u%c", &group, &extra) == 1 && group < 2);
        REQUIRE(sscanf(argv[4], "%d%c", &executable, &extra) == 1 && executable >= 0);
        resumed(memory, group, executable);
    }
    REQUIRE(argc == 1);
    alarm(30);
    const char *text = getenv("RT_WORKLOAD_VIEW_FDS");
    int compiled = text != NULL, descriptors[2] = {-1, -1};
    if (compiled) {
        char trailing;
        REQUIRE(sscanf(text, "%d,%d%c", &descriptors[0], &descriptors[1], &trailing) == 2);
        REQUIRE(descriptors[0] >= 0 && descriptors[1] >= 0 && descriptors[0] != descriptors[1]);
    }
    int memory = memfd_create("priority-pair-state", MFD_CLOEXEC);
    REQUIRE(memory >= 0 && ftruncate(memory, sizeof(struct paired)) == 0);
    struct paired *shared = mmap(NULL, sizeof(*shared), PROT_READ | PROT_WRITE,
        MAP_SHARED, memory, 0);
    REQUIRE(shared != MAP_FAILED);
    atomic_init(&shared->handoff_closed, 0);
    for (unsigned group = 0; group < 2; ++group) {
        atomic_init(&shared->leader_reaped[group], 0);
        atomic_init(&shared->done[group], 0);
    }
    pthread_barrierattr_t attribute;
    REQUIRE(pthread_barrierattr_init(&attribute) == 0);
    REQUIRE(pthread_barrierattr_setpshared(&attribute, PTHREAD_PROCESS_SHARED) == 0);
    REQUIRE(pthread_barrier_init(&shared->begin, &attribute, 2) == 0);
    REQUIRE(pthread_barrier_init(&shared->end, &attribute, 2) == 0);
    REQUIRE(pthread_barrierattr_destroy(&attribute) == 0);
    pid_t children[2];
    for (unsigned group = 0; group < 2; ++group) {
        children[group] = fork();
        REQUIRE(children[group] >= 0);
        if (!children[group]) caller(shared, group, compiled, memory);
    }
    if (compiled) for (unsigned i = 0; i < 2; ++i) REQUIRE(close(descriptors[i]) == 0);
    atomic_store_explicit(&shared->handoff_closed, 1, memory_order_release);
    for (unsigned group = 0; group < 2; ++group) {
        int status = 0;
        REQUIRE(waitpid(children[group], &status, 0) == children[group]);
        REQUIRE(WIFEXITED(status) && WEXITSTATUS(status) == 0);
        shared->child[group].leader_reaped_ns = timestamp();
        atomic_store_explicit(&shared->leader_reaped[group], 1, memory_order_release);
    }
    for (unsigned group = 0; group < 2; ++group)
        while (!atomic_load_explicit(&shared->done[group], memory_order_acquire)) usleep(1000);
    uint64_t begin = shared->child[0].begin_ns > shared->child[1].begin_ns ? shared->child[0].begin_ns : shared->child[1].begin_ns;
    uint64_t end = shared->child[0].end_ns < shared->child[1].end_ns ? shared->child[0].end_ns : shared->child[1].end_ns;
    REQUIRE(end > begin);
    FILE *out = fopen("/output/priority-pair-ids.csv", "w");
    REQUIRE(out != NULL);
    fputs("group,pid,pgrp,begin_ns,end_ns,offered_fds_closed,exec_completed,only_memory_fd,leader_reaped_ns,orphan_before_calls,errors\n", out);
    for (unsigned group = 0; group < 2; ++group) {
        REQUIRE(shared->child[group].pid != children[group] && shared->child[group].group == children[group] && shared->child[group].closed && shared->child[group].executed && shared->child[group].only_memory);
        REQUIRE(shared->child[group].begin_ns >= shared->child[0].leader_reaped_ns && shared->child[group].begin_ns >= shared->child[1].leader_reaped_ns);
        fprintf(out, "%u,%d,%d,%llu,%llu,1,1,1,%llu,1,0\n", group, shared->child[group].pid, shared->child[group].group,
            (unsigned long long)shared->child[group].begin_ns, (unsigned long long)shared->child[group].end_ns, (unsigned long long)shared->child[group].leader_reaped_ns);
    }
    REQUIRE(fclose(out) == 0);
    REQUIRE(pthread_barrier_destroy(&shared->begin) == 0);
    REQUIRE(pthread_barrier_destroy(&shared->end) == 0);
    REQUIRE(munmap(shared, sizeof(*shared)) == 0 && close(memory) == 0);
    puts("groups,rounds_per_group,offered_fds_closed,exec_completed,only_memory_fd,leaders_reaped,orphan_callers,overlap,errors\n2,64,1,1,1,2,2,1,0");
    return 0;
}
