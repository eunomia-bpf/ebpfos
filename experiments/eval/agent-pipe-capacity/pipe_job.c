/* A real, unchanged BusyBox dd | cmp pipeline; setup API and job spans separate. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum { STREAM_BYTES = 8388608, BLOCK_BYTES = 65536 };
static const char input[] = "/pipe-input";
static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) return 0;
    return (uint64_t)t.tv_sec * 1000000000ULL + t.tv_nsec;
}
static int wait_child(pid_t pid) {
    int status;
    while (waitpid(pid, &status, 0) < 0) if (errno != EINTR) return 255;
    return WIFEXITED(status) ? WEXITSTATUS(status) : 254;
}
static void pin(unsigned cpu) {
    cpu_set_t set;
    CPU_ZERO(&set); CPU_SET(cpu, &set);
    if (sched_setaffinity(0, sizeof(set), &set)) _exit(125);
}
static int seed(void) {
    struct stat s;
    if (!stat(input, &s)) return S_ISREG(s.st_mode) && s.st_size == STREAM_BYTES ? 0 : -1;
    if (errno != ENOENT) return -1;
    int fd = open(input, O_WRONLY | O_CREAT | O_EXCL, 0600);
    if (fd < 0) return -1;
    unsigned char block[BLOCK_BYTES];
    for (unsigned i = 0; i < sizeof(block); ++i) block[i] = (unsigned char)(i * 17 + 23);
    for (unsigned i = 0; i < STREAM_BYTES / BLOCK_BYTES; ++i) {
        size_t done = 0;
        while (done < sizeof(block)) {
            ssize_t n = write(fd, block + done, sizeof(block) - done);
            if (n < 0 && errno == EINTR) continue;
            if (n <= 0) { close(fd); return -1; }
            done += n;
        }
    }
    return close(fd);
}
static long max_size(void) {
    FILE *f = fopen("/proc/sys/fs/pipe-max-size", "r"); long v = -1;
    if (f) { if (fscanf(f, "%ld", &v) != 1) v = -1; fclose(f); }
    return v;
}
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    unsigned requested = (unsigned)strtoul(argv[1], NULL, 10);
    if (requested != 65536 && requested != 1048576) return 3;
    pin(0);
    if (seed()) return 4;
    long limit_before = max_size();
    if (limit_before != 1048576) return 5;
    int fd[2];
    if (pipe2(fd, O_CLOEXEC)) return 6;
    uint64_t setup_begin = now();
    int capacity = fcntl(fd[1], F_SETPIPE_SZ, requested);
    uint64_t setup_end = now();
    if (capacity < (int)requested || (capacity != 65536 && capacity != 1048576) ||
        fcntl(fd[0], F_GETPIPE_SZ) != capacity || fcntl(fd[1], F_GETPIPE_SZ) != capacity) return 7;
    uint64_t begin = now();
    pid_t producer = fork();
    if (producer == 0) {
        pin(1);
        if (dup2(fd[1], STDOUT_FILENO) < 0) _exit(126);
        close(fd[0]); close(fd[1]);
        execl("/bin/busybox", "busybox", "dd", "if=/pipe-input", "bs=65536", "count=128", (char *)NULL);
        _exit(127);
    }
    if (producer < 0) return 8;
    pid_t consumer = fork();
    if (consumer == 0) {
        pin(2);
        if (dup2(fd[0], STDIN_FILENO) < 0) _exit(126);
        close(fd[0]); close(fd[1]);
        execl("/bin/busybox", "busybox", "cmp", "-", input, (char *)NULL);
        _exit(127);
    }
    close(fd[0]); close(fd[1]);
    if (consumer < 0) { wait_child(producer); return 9; }
    int produced = wait_child(producer), compared = wait_child(consumer);
    uint64_t end = now();
    int closed = 0;
    for (unsigned i = 0; i < 2; ++i) {
        errno = 0;
        if (fcntl(fd[i], F_GETFD) == -1 && errno == EBADF) ++closed;
    }
    long limit_after = max_size();
    if (produced || compared || closed != 2 || limit_after != limit_before ||
        !setup_begin || setup_end <= setup_begin || !begin || end <= begin) return 10;
    char path[4096]; snprintf(path, sizeof(path), "%s-pipe.csv", argv[2]);
    FILE *f = fopen(path, "w"); if (!f) return 11;
    fprintf(f, "requested,capacity,stream_bytes,setup_begin_ns,setup_end_ns,setup_ns,begin_ns,end_ns,elapsed_ns,producer_rc,cmp_rc,parent_pipe_fds_closed,pipe_max_before,pipe_max_after,clock\n");
    fprintf(f, "%u,%d,%u,%llu,%llu,%llu,%llu,%llu,%llu,%d,%d,%d,%ld,%ld,CLOCK_MONOTONIC\n",
        requested, capacity, STREAM_BYTES, (unsigned long long)setup_begin, (unsigned long long)setup_end,
        (unsigned long long)(setup_end-setup_begin), (unsigned long long)begin, (unsigned long long)end,
        (unsigned long long)(end-begin), produced, compared, closed, limit_before, limit_after);
    return fclose(f) ? 12 : 0;
}
