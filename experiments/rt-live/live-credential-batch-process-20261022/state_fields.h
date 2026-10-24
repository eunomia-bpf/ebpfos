// SPDX-License-Identifier: GPL-2.0-only
#include <fcntl.h>
#include <sys/personality.h>
#include <sys/stat.h>

#define FIELD_CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr, "state field line=%d errno=%d\n", __LINE__, errno); _exit(1); } } while (0)
struct field_state { long personality; mode_t mask; unsigned checks; };
static unsigned file_mode(const char *phase, mode_t expected)
{
    unsigned checks = 0;
    char path[128];
    snprintf(path, sizeof(path), "/output/umask-field-%d-%s", getpid(), phase);
    int fd = open(path, O_CREAT | O_EXCL | O_WRONLY | O_CLOEXEC, 0777);
    FIELD_CHECK(fd >= 0);
    struct stat info;
    FIELD_CHECK(fstat(fd, &info) == 0 && (info.st_mode & 0777) == expected);
    FIELD_CHECK(close(fd) == 0);
    FIELD_CHECK(unlink(path) == 0);
    return checks;
}
static struct field_state state_begin(void)
{
    unsigned checks = 0;
    struct field_state state;
    state.personality = syscall(SYS_personality, 0xffffffffUL);
    FIELD_CHECK(state.personality >= 0);
    long previous = syscall(SYS_umask, 0077);
    FIELD_CHECK(previous >= 0 && previous <= 0777);
    state.mask = previous;
    FIELD_CHECK(umask(0022) == 0077);
    FIELD_CHECK(syscall(SYS_umask, 0077) == 0022);
    FIELD_CHECK(syscall(SYS_personality, PER_LINUX32) == state.personality);
    FIELD_CHECK(personality(0xffffffffUL) == PER_LINUX32);
    checks += file_mode("before-thread", 0700);
    state.checks = checks;
    return state;
}
static unsigned state_worker(void)
{
    unsigned checks = 0;
    FIELD_CHECK(syscall(SYS_personality, 0xffffffffUL) == PER_LINUX32);
    FIELD_CHECK(personality(PER_LINUX) == PER_LINUX32);
    FIELD_CHECK(syscall(SYS_personality, 0xffffffffUL) == PER_LINUX);
    FIELD_CHECK(syscall(SYS_umask, 0027) == 0077);
    FIELD_CHECK(umask(0037) == 0027);
    checks += file_mode("worker-thread", 0740);
    return checks;
}
static unsigned state_finish(const struct field_state *state)
{
    unsigned checks = 0;
    // pthreads share fs.umask, while task.personality remains per thread.
    FIELD_CHECK(syscall(SYS_personality, 0xffffffffUL) == PER_LINUX32);
    checks += file_mode("after-thread", 0740);
    FIELD_CHECK(syscall(SYS_umask, 0077) == 0037);
    FIELD_CHECK(umask(state->mask) == 0077);
    FIELD_CHECK(syscall(SYS_personality, state->personality) == PER_LINUX32);
    FIELD_CHECK(personality(0xffffffffUL) == state->personality);
    return checks;
}
