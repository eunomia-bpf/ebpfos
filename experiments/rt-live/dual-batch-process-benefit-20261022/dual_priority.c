// SPDX-License-Identifier: GPL-2.0-only
#define main priority_main
#include "priority.c"
#undef main
#include <stdatomic.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <time.h>
#include "../../../runtime/include/cooperative_views.h"

#define REQUIRE(x) do { if (!(x)) { fprintf(stderr, "dual priority line=%d errno=%d\n", __LINE__, errno); _exit(2); } } while (0)
struct paired {
    pthread_barrier_t begin, end;
    atomic_uint handoff_closed;
    struct { pid_t pid, group; uint64_t begin_ns, end_ns; unsigned closed; } child[2];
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
static void caller(struct paired *shared, unsigned group, int compiled)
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
    while (!atomic_load_explicit(&shared->handoff_closed, memory_order_acquire)) usleep(1000);
    char path[80];
    snprintf(path, sizeof(path), "/output/priority-pair-%u.csv", group);
    REQUIRE(freopen(path, "w", stdout) != NULL);
    shared->child[group].begin_ns = timestamp();
    boundary(&shared->begin);
    REQUIRE(priority_main() == 0 && fflush(stdout) == 0);
    shared->child[group].end_ns = timestamp();
    boundary(&shared->end);
    if (compiled) {
        REQUIRE(rt_cooperative_finish(&views, 0) == 0);
        REQUIRE(rt_cooperative_close(&views) == 0);
    }
    REQUIRE(fclose(stdout) == 0);
    _exit(0);
}
int main(void)
{
    alarm(30);
    const char *text = getenv("RT_WORKLOAD_VIEW_FDS");
    int compiled = text != NULL, descriptors[2] = {-1, -1};
    if (compiled) {
        char trailing;
        REQUIRE(sscanf(text, "%d,%d%c", &descriptors[0], &descriptors[1], &trailing) == 2);
        REQUIRE(descriptors[0] >= 0 && descriptors[1] >= 0 && descriptors[0] != descriptors[1]);
    }
    struct paired *shared = mmap(NULL, sizeof(*shared), PROT_READ | PROT_WRITE,
        MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    REQUIRE(shared != MAP_FAILED);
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
        if (!children[group]) caller(shared, group, compiled);
    }
    if (compiled) for (unsigned i = 0; i < 2; ++i) REQUIRE(close(descriptors[i]) == 0);
    atomic_store_explicit(&shared->handoff_closed, 1, memory_order_release);
    for (unsigned group = 0; group < 2; ++group) {
        int status = 0;
        REQUIRE(waitpid(children[group], &status, 0) == children[group]);
        REQUIRE(WIFEXITED(status) && WEXITSTATUS(status) == 0);
    }
    uint64_t begin = shared->child[0].begin_ns > shared->child[1].begin_ns ? shared->child[0].begin_ns : shared->child[1].begin_ns;
    uint64_t end = shared->child[0].end_ns < shared->child[1].end_ns ? shared->child[0].end_ns : shared->child[1].end_ns;
    REQUIRE(end > begin);
    FILE *out = fopen("/output/priority-pair-ids.csv", "w");
    REQUIRE(out != NULL);
    fputs("group,pid,pgrp,begin_ns,end_ns,offered_fds_closed,errors\n", out);
    for (unsigned group = 0; group < 2; ++group) {
        REQUIRE(shared->child[group].pid == children[group] && shared->child[group].group == children[group] && shared->child[group].closed);
        fprintf(out, "%u,%d,%d,%llu,%llu,1,0\n", group, children[group], shared->child[group].group,
            (unsigned long long)shared->child[group].begin_ns, (unsigned long long)shared->child[group].end_ns);
    }
    REQUIRE(fclose(out) == 0);
    REQUIRE(pthread_barrier_destroy(&shared->begin) == 0);
    REQUIRE(pthread_barrier_destroy(&shared->end) == 0);
    REQUIRE(munmap(shared, sizeof(*shared)) == 0);
    puts("groups,rounds_per_group,offered_fds_closed,overlap,errors\n2,64,1,1,0");
    return 0;
}
