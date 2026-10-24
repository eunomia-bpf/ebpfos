// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <fcntl.h>
#include <limits.h>
#include <string.h>
#include <sched.h>
#include <pthread.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdatomic.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sys/uio.h>
#include <sys/vfs.h>
#include <sys/sysmacros.h>

static int random_fd = -1;
static int full_fd = -1;
#include <time.h>
#include "../../../runtime/include/cooperative_views.h"

#define REQUIRE(x) do { if (!(x)) { fprintf(stderr, "shared race line=%d errno=%d\n", __LINE__, errno); _exit(2); } } while (0)
#define EXPECT(x) do { ++checks; REQUIRE(x); } while (0)
#ifndef ROUNDS
#define ROUNDS 512U
#endif
#ifndef OUTPUT_PREFIX
#define OUTPUT_PREFIX "shared-race"
#endif
struct exchange { unsigned previous; uint64_t begin_ns, end_ns; };
struct history { struct exchange call[2]; unsigned final_mask; };
struct record { unsigned ngroups, groups[4], restored_ngroups; uid_t real_uid, effective_uid, restored_real_uid, restored_effective_uid; pid_t pid, group; unsigned checks, files, cpu_queries, null_reads, null_writes, vector_reads, splices, random_seeks, full_writes; int null_fd, random_fd, full_fd; uint64_t null_device, null_inode, pipe_inode, random_inode, full_inode; uint64_t begin_ns, end_ns; };
struct fork_record { pid_t pid, parent, pgrp; unsigned checks, files, cpu_queries, rounds, wait_status, null_reads, null_writes, vector_reads, splices, random_seeks, full_writes; uint64_t descriptors_closed_ns, exec_ns, ready_ns, begin_ns, end_ns; };
struct shared {
    atomic_uint fork_requested, fork_release, child_ready[2], child_done[2];
    struct fork_record forked[2];
    pthread_barrier_t start, stored, checked, finished;
    atomic_uint handoff_closed, progress, ready[ROUNDS];
    atomic_uint_fast64_t release_ns[ROUNDS];
    unsigned original_mask;
    struct history history[ROUNDS];
    struct record result[2];
};
struct argument { struct shared *shared; unsigned group; int compiled, null_fd, pipe_read, pipe_write; };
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
static unsigned file_mode(unsigned round, unsigned mask, gid_t expected_gid)
{
    unsigned checks = 0;
    char path[128];
    snprintf(path, sizeof(path), "/output/" OUTPUT_PREFIX "-%d-%u", getpid(), round);
    int fd = open(path, O_CREAT | O_EXCL | O_RDWR | O_CLOEXEC, 0777);
    EXPECT(fd >= 0);
    struct stat info;
    EXPECT(fstat(fd, &info) == 0 && (info.st_mode & 0777) == (0777 & ~mask));
    EXPECT(info.st_gid == expected_gid);
    EXPECT(info.st_uid == 0);
    unsigned char payload[17], observed[17];
    memset(payload, 0xa5, sizeof(payload)); memset(observed, 0x5a, sizeof(observed));
    EXPECT(write(fd, payload, sizeof(payload)) == sizeof(payload));
    EXPECT(fsync(fd) == 0);
    EXPECT(fdatasync(fd) == 0);
    EXPECT(pread(fd, observed, sizeof(observed), 0) == sizeof(observed));
    EXPECT(memcmp(payload, observed, sizeof(payload)) == 0);
    EXPECT(fstat(fd, &info) == 0 && info.st_size == sizeof(payload));
    EXPECT(close(fd) == 0);
    EXPECT(unlink(path) == 0);
    return checks;
}
static unsigned check_null_io(int fd, void *inaccessible, unsigned *reads, unsigned *writes, unsigned *vector_reads, const int pipefd[2], unsigned *splices, unsigned *random_seeks, unsigned *full_writes)
{
    unsigned checks = 0;
    unsigned char buffer[17]; memset(buffer, 0xa5, sizeof(buffer));
    ++*reads; EXPECT(syscall(SYS_read, fd, buffer, sizeof(buffer)) == 0);
    ++*reads; EXPECT(syscall(SYS_read, fd, inaccessible, sizeof(buffer)) == 0);
    ++*reads; EXPECT(syscall(SYS_read, fd, NULL, 0) == 0);
    ++*writes; EXPECT(syscall(SYS_write, fd, buffer, sizeof(buffer)) == sizeof(buffer));
    ++*writes; EXPECT(syscall(SYS_write, fd, inaccessible, sizeof(buffer)) == sizeof(buffer));
    ++*writes; EXPECT(syscall(SYS_write, fd, NULL, 0) == 0);
    struct iovec vectors[2] = {{buffer, 7}, {buffer + 7, 10}};
    ++*vector_reads; EXPECT(syscall(SYS_readv, fd, vectors, 2) == 0);
    vectors[0] = (struct iovec){inaccessible, 8};
    vectors[1] = (struct iovec){(char *)inaccessible + 8, 9};
    ++*vector_reads; EXPECT(syscall(SYS_readv, fd, vectors, 2) == 0);
    vectors[0] = (struct iovec){NULL, 0};
    vectors[1] = (struct iovec){inaccessible, 17};
    ++*vector_reads; EXPECT(syscall(SYS_readv, fd, vectors, 2) == 0);
    errno = 0; ++*full_writes; EXPECT(write(full_fd, buffer, sizeof(buffer)) == -1 && errno == ENOSPC);
    errno = 0; ++*full_writes; EXPECT(write(full_fd, inaccessible, sizeof(buffer)) == -1 && errno == ENOSPC);
    for (unsigned i = 0; i < sizeof(buffer); ++i) EXPECT(buffer[i] == 0xa5);
    EXPECT(write(pipefd[1], buffer, sizeof(buffer)) == sizeof(buffer));
    ++*splices; EXPECT(splice(pipefd[0], NULL, fd, NULL, sizeof(buffer), SPLICE_F_NONBLOCK) == sizeof(buffer));
    EXPECT(lseek(fd, 123, SEEK_SET) == 0);
    EXPECT(lseek(fd, 0, SEEK_CUR) == 0);
    ++*random_seeks; EXPECT(lseek(random_fd, 123, SEEK_SET) == 0);
    ++*random_seeks; EXPECT(lseek(random_fd, 0, SEEK_CUR) == 0);
    struct statfs reader, writer;
    memset(&reader, 0xa5, sizeof(reader)); memset(&writer, 0x5a, sizeof(writer));
    EXPECT(fstatfs(pipefd[0], &reader) == 0);
    EXPECT(fstatfs(pipefd[1], &writer) == 0);
    EXPECT(reader.f_type == 0x50495045 && writer.f_type == reader.f_type);
    EXPECT(reader.f_bsize == sysconf(_SC_PAGESIZE) && writer.f_bsize == reader.f_bsize);
    EXPECT(reader.f_namelen == 255 && writer.f_namelen == reader.f_namelen);
    EXPECT(reader.f_blocks == 0 && reader.f_bfree == 0 && reader.f_bavail == 0);
    EXPECT(writer.f_blocks == 0 && writer.f_bfree == 0 && writer.f_bavail == 0);
    EXPECT(reader.f_files == 0 && reader.f_ffree == 0 && writer.f_files == 0 && writer.f_ffree == 0);
    EXPECT(reader.f_flags == writer.f_flags);
    EXPECT(reader.f_frsize == reader.f_bsize && writer.f_frsize == reader.f_frsize);
    EXPECT(memcmp(&reader.f_fsid, &writer.f_fsid, sizeof(reader.f_fsid)) == 0);
    errno = 0; EXPECT(syscall(SYS_fstatfs, pipefd[0], inaccessible) == -1 && errno == EFAULT);
    int directory = open("/proc/self/task", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    EXPECT(directory >= 0);
    EXPECT(lseek(directory, 123, SEEK_SET) == 123);
    EXPECT(lseek(directory, 0, SEEK_CUR) == 123);
    errno = 0; EXPECT(lseek(directory, -1, SEEK_SET) == -1 && errno == EINVAL);
    EXPECT(lseek(directory, 0, SEEK_CUR) == 123);
    EXPECT(lseek(directory, 0, SEEK_SET) == 0);
    struct directory_entry { uint64_t inode; int64_t offset; unsigned short reclen; unsigned char type; char name[]; };
    unsigned char listing[512]; unsigned dots = 0, tasks = 0;
    long bytes = -1; unsigned batches = 0;
    while (++batches <= 4 && (bytes = syscall(SYS_getdents64, directory, listing, sizeof(listing))) > 0) {
        for (long offset = 0; offset < bytes;) {
            struct directory_entry *entry = (void *)(listing + offset);
            size_t head = offsetof(struct directory_entry, name);
            EXPECT((size_t)(bytes - offset) >= head + 1);
            EXPECT(entry->reclen >= head + 1 && entry->reclen <= (size_t)(bytes - offset));
            EXPECT(memchr(entry->name, 0, entry->reclen - head) != NULL);
            if (!strcmp(entry->name, ".") || !strcmp(entry->name, "..")) ++dots;
            else {
                char *end; unsigned long tid = strtoul(entry->name, &end, 10);
                EXPECT(!*end && tid == (unsigned long)syscall(SYS_gettid) && entry->type == 4);
                ++tasks;
            }
            offset += entry->reclen;
        }
    }
    EXPECT(bytes == 0 && dots == 2 && tasks == 1);
    off_t position = lseek(directory, 0, SEEK_CUR); EXPECT(position > 0);
    int alias = dup(directory); EXPECT(alias >= 0);
    EXPECT(lseek(alias, 0, SEEK_CUR) == position);
    EXPECT(close(directory) == 0);
    EXPECT(lseek(alias, 0, SEEK_SET) == 0);
    errno = 0; EXPECT(lseek(alias, 0, 314) == -1 && errno == EINVAL);
    EXPECT(lseek(alias, 0, SEEK_CUR) == 0);
    EXPECT(close(alias) == 0);
    return checks;
}
static long cpu_output(unsigned *queries, void *cpu, void *node)
{
    ++*queries;
    return syscall(SYS_getcpu, cpu, node, (void *)UINTPTR_MAX);
}
static unsigned check_cpu_outputs(unsigned expected, unsigned *queries)
{
    unsigned checks = 0, cpu = UINT_MAX, node = UINT_MAX, alias = UINT_MAX;
    long page = sysconf(_SC_PAGESIZE);
    REQUIRE(page >= 4096);
    unsigned char *area = mmap(NULL, 3 * page, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    REQUIRE(area != MAP_FAILED);
    memset(area, 0xa5, 3 * page);
    REQUIRE(mprotect(area + page, page, PROT_NONE) == 0);
    REQUIRE(mprotect(area + 2 * page, page, PROT_READ) == 0);
    void *bad = area + page, *readonly = area + 2 * page;
    EXPECT(cpu_output(queries, &cpu, &node) == 0);
    EXPECT(cpu == expected && node == 0);
    cpu = UINT_MAX; EXPECT(cpu_output(queries, &cpu, NULL) == 0); EXPECT(cpu == expected);
    node = UINT_MAX; EXPECT(cpu_output(queries, NULL, &node) == 0); EXPECT(node == 0);
    EXPECT(cpu_output(queries, NULL, NULL) == 0);
    EXPECT(cpu_output(queries, &alias, &alias) == 0); EXPECT(alias == 0);
    node = UINT_MAX; errno = 0; EXPECT(cpu_output(queries, bad, &node) == -1 && errno == EFAULT); EXPECT(node == 0);
    cpu = UINT_MAX; errno = 0; EXPECT(cpu_output(queries, &cpu, bad) == -1 && errno == EFAULT); EXPECT(cpu == expected);
    node = UINT_MAX; errno = 0; EXPECT(cpu_output(queries, readonly, &node) == -1 && errno == EFAULT); EXPECT(node == 0);
    cpu = UINT_MAX; errno = 0; EXPECT(cpu_output(queries, &cpu, readonly) == -1 && errno == EFAULT); EXPECT(cpu == expected);
    node = UINT_MAX; errno = 0; EXPECT(cpu_output(queries, (void *)UINTPTR_MAX, &node) == -1 && errno == EFAULT); EXPECT(node == 0);
    errno = 0; EXPECT(cpu_output(queries, NULL, bad) == -1 && errno == EFAULT);
    errno = 0; EXPECT(cpu_output(queries, readonly, NULL) == -1 && errno == EFAULT);
    errno = 0; EXPECT(cpu_output(queries, bad, readonly) == -1 && errno == EFAULT);
    unsigned *tail = (void *)(area + page - sizeof(unsigned));
    node = UINT_MAX; EXPECT(cpu_output(queries, tail, &node) == 0); EXPECT(*tail == expected && node == 0);
    node = UINT_MAX; errno = 0; EXPECT(cpu_output(queries, area + page - 2, &node) == -1 && errno == EFAULT); EXPECT(node == 0);
    unsigned untouched; memcpy(&untouched, readonly, sizeof(untouched)); EXPECT(untouched == 0xa5a5a5a5U);
    REQUIRE(munmap(area, 3 * page) == 0);
    return checks;
}
static unsigned check_group_ids(gid_t real, gid_t effective)
{
    unsigned checks = 0;
    EXPECT(syscall(SYS_getgid) == real);
    EXPECT(getgid() == real);
    EXPECT(syscall(SYS_getegid) == effective);
    EXPECT(getegid() == effective);
    return checks;
}
static unsigned check_user_ids(uid_t real, uid_t effective)
{
    unsigned checks = 0;
    EXPECT(syscall(SYS_getuid) == real);
    EXPECT(getuid() == real);
    EXPECT(syscall(SYS_geteuid) == effective);
    EXPECT(geteuid() == effective);
    return checks;
}
static unsigned check_resids(uid_t real_uid, uid_t effective_uid, gid_t real_gid, gid_t effective_gid)
{
    unsigned checks = 0, uids[3] = {UINT_MAX, UINT_MAX, UINT_MAX}, gids[3] = {UINT_MAX, UINT_MAX, UINT_MAX};
    EXPECT(syscall(SYS_getresuid, &uids[0], &uids[1], &uids[2]) == 0);
    EXPECT(uids[0] == real_uid && uids[1] == effective_uid && uids[2] == 0);
    EXPECT(syscall(SYS_getresgid, &gids[0], &gids[1], &gids[2]) == 0);
    EXPECT(gids[0] == real_gid && gids[1] == effective_gid && gids[2] == 0);
    return checks;
}
static unsigned check_resid_faults(long number, unsigned real, unsigned effective)
{
    unsigned checks = 0, expected[3] = {real, effective, 0};
    long page = sysconf(_SC_PAGESIZE);
    REQUIRE(page >= 4096);
    unsigned char *area = mmap(NULL, 3 * page, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    REQUIRE(area != MAP_FAILED);
    memset(area, 0xa5, 3 * page);
    REQUIRE(mprotect(area + page, page, PROT_NONE) == 0);
    REQUIRE(mprotect(area + 2 * page, page, PROT_READ) == 0);
    struct { unsigned slot; void *bad; } faults[] = {
        {0, NULL}, {1, NULL}, {2, NULL}, {0, area + page},
        {1, area + 2 * page}, {2, (void *)UINTPTR_MAX}, {2, area + page - 2}
    };
    for (unsigned i = 0; i < sizeof(faults) / sizeof(faults[0]); ++i) {
        unsigned values[3] = {UINT_MAX, UINT_MAX, UINT_MAX};
        void *outputs[3] = {&values[0], &values[1], &values[2]};
        outputs[faults[i].slot] = faults[i].bad;
        errno = 0;
        EXPECT(syscall(number, outputs[0], outputs[1], outputs[2]) == -1 && errno == EFAULT);
        for (unsigned slot = 0; slot < 3; ++slot)
            if (slot != faults[i].slot) EXPECT(values[slot] == (slot < faults[i].slot ? expected[slot] : UINT_MAX));
    }
    unsigned alias = UINT_MAX;
    EXPECT(syscall(number, &alias, &alias, &alias) == 0);
    EXPECT(alias == 0);
    unsigned first = UINT_MAX, second = UINT_MAX, *tail = (void *)(area + page - sizeof(unsigned));
    EXPECT(syscall(number, &first, &second, tail) == 0);
    EXPECT(first == real && second == effective && *tail == 0);
    unsigned untouched; memcpy(&untouched, area + 2 * page, sizeof(untouched));
    EXPECT(untouched == 0xa5a5a5a5U);
    REQUIRE(munmap(area, 3 * page) == 0);
    return checks;
}
static unsigned check_supplementary_groups(unsigned count, const gid_t *expected)
{
    unsigned checks = 0;
    gid_t *buffer = malloc((count + 3) * sizeof(*buffer));
    REQUIRE(buffer != NULL);
    for (unsigned i = 0; i < count + 3; ++i) buffer[i] = UINT_MAX;
    EXPECT(syscall(SYS_getgroups, 0, NULL) == count);
    EXPECT(syscall(SYS_getgroups, 0, (void *)UINTPTR_MAX) == count);
    errno = 0;
    EXPECT(syscall(SYS_getgroups, count ? (int)count - 1 : -1, buffer) == -1 && errno == EINVAL);
    errno = 0;
    EXPECT(syscall(SYS_getgroups, -1, buffer) == -1 && errno == EINVAL);
    for (unsigned i = 0; i < count + 3; ++i) EXPECT(buffer[i] == UINT_MAX);
    EXPECT(syscall(SYS_getgroups, count + 3, buffer) == count);
    for (unsigned i = 0; i < count; ++i) EXPECT(buffer[i] == expected[i]);
    for (unsigned i = count; i < count + 3; ++i) EXPECT(buffer[i] == UINT_MAX);
    if (count) buffer[0] = UINT_MAX;
    EXPECT(getgroups(count, buffer) == (int)count);
    for (unsigned i = 0; i < count; ++i) EXPECT(buffer[i] == expected[i]);
    free(buffer);
    return checks;
}
static unsigned check_group_faults(unsigned count, const gid_t *expected)
{
    unsigned checks = 0;
    long page = sysconf(_SC_PAGESIZE);
    REQUIRE(page >= 4096 && count >= 3);
    unsigned char *area = mmap(NULL, 3 * page, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    REQUIRE(area != MAP_FAILED);
    memset(area, 0xa5, 3 * page);
    REQUIRE(mprotect(area + page, page, PROT_NONE) == 0);
    REQUIRE(mprotect(area + 2 * page, page, PROT_READ) == 0);
    void *bad[] = {NULL, area + page, area + 2 * page, (void *)UINTPTR_MAX};
    for (unsigned i = 0; i < sizeof(bad) / sizeof(bad[0]); ++i) {
        errno = 0;
        EXPECT(syscall(SYS_getgroups, count, bad[i]) == -1 && errno == EFAULT);
    }
    gid_t *cross = (void *)(area + page - 2 * sizeof(gid_t));
    errno = 0;
    EXPECT(syscall(SYS_getgroups, count, cross) == -1 && errno == EFAULT);
    EXPECT(cross[0] == expected[0] && cross[1] == expected[1]);
    gid_t *tail = (void *)(area + page - count * sizeof(gid_t));
    EXPECT(syscall(SYS_getgroups, count, tail) == count);
    for (unsigned i = 0; i < count; ++i) EXPECT(tail[i] == expected[i]);
    unsigned untouched; memcpy(&untouched, area + 2 * page, sizeof(untouched));
    EXPECT(untouched == 0xa5a5a5a5U);
    REQUIRE(munmap(area, 3 * page) == 0);
    return checks;
}
#ifdef LIVE_WORKLOAD
static void exec_caller(unsigned group)
{
    REQUIRE(group < 2);
    int fd = open("/output/live-race.control", O_RDWR | O_CLOEXEC);
    REQUIRE(fd >= 0);
    struct stat info;
    REQUIRE(fstat(fd, &info) == 0 && info.st_size == sizeof(struct shared));
    struct shared *shared = mmap(NULL, sizeof(*shared), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    REQUIRE(shared != MAP_FAILED && close(fd) == 0);
    unsigned checks = 1, queries = 0, files = 0; // descriptor closure before exec succeeded
    struct fork_record *record = &shared->forked[group];
    record->exec_ns = timestamp();
    unsigned null_reads = 0, null_writes = 0, vector_reads = 0, splices = 0, random_seeks = 0, full_writes = 0;
    int null_fd = open("/dev/null", O_RDWR | O_CLOEXEC);
    REQUIRE(null_fd >= 0);
    random_fd = open("/dev/rt-urandom", O_RDONLY | O_CLOEXEC); REQUIRE(random_fd >= 0);
    full_fd = open("/dev/rt-full", O_WRONLY | O_CLOEXEC); REQUIRE(full_fd >= 0);
    int pipefd[2]; REQUIRE(pipe2(pipefd, O_CLOEXEC | O_NONBLOCK) == 0);
    long page = sysconf(_SC_PAGESIZE); REQUIRE(page >= 4096);
    void *inaccessible = mmap(NULL, page, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    REQUIRE(inaccessible != MAP_FAILED);
    checks += check_null_io(null_fd, inaccessible, &null_reads, &null_writes, &vector_reads, pipefd, &splices, &random_seeks, &full_writes);
    EXPECT(record->pid == getpid());
    EXPECT(record->parent == getppid() && record->pgrp == getpgrp());
    EXPECT(getenv("RT_WORKLOAD_VIEW_FDS") == NULL);
    const gid_t groups_zero[] = {4001, 4001, 4003};
    const gid_t groups_one[] = {5001, 5002, 5002, 5004};
    const gid_t *inherited_groups = group ? groups_one : groups_zero;
    checks += check_cpu_outputs(group, &queries);
    checks += check_group_ids(1001 + group, 2001 + group);
    checks += check_user_ids(3001 + group, 0);
    unsigned uids[3] = {UINT_MAX, UINT_MAX, UINT_MAX}, gids[3] = {UINT_MAX, UINT_MAX, UINT_MAX};
    EXPECT(syscall(SYS_getresuid, &uids[0], &uids[1], &uids[2]) == 0);
    EXPECT(uids[0] == 3001 + group && uids[1] == 0 && uids[2] == 0);
    EXPECT(syscall(SYS_getresgid, &gids[0], &gids[1], &gids[2]) == 0);
    EXPECT(gids[0] == 1001 + group && gids[1] == 2001 + group && gids[2] == 2001 + group);
    checks += check_supplementary_groups(3 + group, inherited_groups);
    unsigned inherited_personality = group ? PER_LINUX : PER_LINUX32;
    EXPECT(syscall(SYS_personality, 0xffffffffUL) == inherited_personality);
    long previous = syscall(SYS_umask, 075);
    EXPECT(previous >= 0 && previous <= 0777);
    checks += file_mode(100000, 075, 2001 + group); ++files;
    record->ready_ns = timestamp();
    atomic_store_explicit(&shared->child_ready[group], 1, memory_order_release);
    while (!atomic_load_explicit(&shared->fork_release, memory_order_acquire)) usleep(100);
    record->begin_ns = timestamp();
    unsigned own_personality = group ? PER_LINUX32 : PER_LINUX;
    EXPECT(personality(own_personality) == (int)inherited_personality);
    EXPECT(syscall(SYS_setresgid, 6001 + group, 7001 + group, 0) == 0);
    EXPECT(syscall(SYS_setresuid, 8001 + group, 0, 0) == 0);
    gid_t own_groups[3] = {9001 + group, 9001 + group, 9003 + group};
    EXPECT(syscall(SYS_setgroups, 3, own_groups) == 0);
    unsigned mask = group ? 027 : 071;
    EXPECT(syscall(SYS_umask, mask) == 075);
    for (unsigned round = 0; round < 512; ++round) {
        checks += check_null_io(null_fd, inaccessible, &null_reads, &null_writes, &vector_reads, pipefd, &splices, &random_seeks, &full_writes);
        checks += check_group_ids(6001 + group, 7001 + group);
        checks += check_user_ids(8001 + group, 0);
        checks += check_resids(8001 + group, 0, 6001 + group, 7001 + group);
        checks += check_supplementary_groups(3, own_groups);
        unsigned cpu = UINT_MAX, node = UINT_MAX;
        EXPECT(cpu_output(&queries, &cpu, &node) == 0);
        EXPECT(cpu == group && node == 0);
        EXPECT(syscall(SYS_personality, 0xffffffffUL) == own_personality);
        checks += file_mode(100001 + round, mask, 7001 + group); ++files;
    }
    REQUIRE(close(pipefd[0]) == 0 && close(pipefd[1]) == 0);
    REQUIRE(close(full_fd) == 0 && close(random_fd) == 0 && close(null_fd) == 0 && munmap(inaccessible, page) == 0);
    record->null_reads = null_reads; record->null_writes = null_writes; record->vector_reads = vector_reads; record->splices = splices; record->random_seeks = random_seeks; record->full_writes = full_writes;
    record->checks = checks; record->files = files; record->cpu_queries = queries; record->rounds = 512;
    record->end_ns = timestamp();
    atomic_store_explicit(&shared->child_done[group], 1, memory_order_release);
    _exit(0);
}
static void fork_caller(struct shared *shared, unsigned group)
{
    struct fork_record *record = &shared->forked[group];
    record->pid = getpid(); record->parent = getppid(); record->pgrp = getpgrp();
    REQUIRE(syscall(SYS_close_range, 3u, ~0u, 0u) == 0);
    record->descriptors_closed_ns = timestamp();
    char number[2] = {(char)('0' + group), 0};
    char *args[] = {"/live-race", "--exec-child", number, NULL};
    char *environment[] = {NULL};
    execve(args[0], args, environment);
    REQUIRE(0);
}
#endif
static int caller(void *opaque)
{
    struct argument *argument = opaque;
    struct shared *shared = argument->shared;
    unsigned group = argument->group, checks = 0, files = 0, cpu_queries = 0;
    unsigned null_reads = 0, null_writes = 0, vector_reads = 0, splices = 0, random_seeks = 0, full_writes = 0;
    int null_fd = argument->null_fd;
    int pipefd[2] = {argument->pipe_read, argument->pipe_write};
    struct stat pipe_info; REQUIRE(fstat(pipefd[0], &pipe_info) == 0 && S_ISFIFO(pipe_info.st_mode));
    shared->result[group].pipe_inode = pipe_info.st_ino;
    struct stat device; REQUIRE(fstat(null_fd, &device) == 0 && S_ISCHR(device.st_mode));
    shared->result[group].null_fd = null_fd;
    struct stat random_info; REQUIRE(fstat(random_fd, &random_info) == 0 && S_ISCHR(random_info.st_mode) && random_info.st_rdev == makedev(1, 9));
    shared->result[group].random_fd = random_fd;
    shared->result[group].random_inode = random_info.st_ino;
    struct stat full_info; REQUIRE(fstat(full_fd, &full_info) == 0 && S_ISCHR(full_info.st_mode) && full_info.st_rdev == makedev(1, 7));
    shared->result[group].full_fd = full_fd;
    shared->result[group].full_inode = full_info.st_ino;
    shared->result[group].null_device = device.st_rdev; shared->result[group].null_inode = device.st_ino;
    long page = sysconf(_SC_PAGESIZE); REQUIRE(page >= 4096);
    void *inaccessible = mmap(NULL, page, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    REQUIRE(inaccessible != MAP_FAILED);
    alarm(30);
#ifdef LIVE_WORKLOAD
    pid_t forked = 0;
#endif
    REQUIRE(setpgid(0, 0) == 0);
    cpu_set_t cpus;
    CPU_ZERO(&cpus); CPU_SET(group, &cpus);
    REQUIRE(sched_setaffinity(0, sizeof(cpus), &cpus) == 0);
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
    checks += check_cpu_outputs(group, &cpu_queries);
    uid_t original_uids[3];
    REQUIRE(syscall(SYS_getresuid, &original_uids[0], &original_uids[1], &original_uids[2]) == 0);
    uid_t real_uid = 3001 + group, effective_uid = 0;
    EXPECT(syscall(SYS_setresuid, real_uid, effective_uid, original_uids[2]) == 0);
    gid_t original_ids[3];
    REQUIRE(syscall(SYS_getresgid, &original_ids[0], &original_ids[1], &original_ids[2]) == 0);
    gid_t real_gid = 1001 + group, effective_gid = 2001 + group;
    EXPECT(syscall(SYS_setresgid, real_gid, effective_gid, original_ids[2]) == 0);
    long original_count = syscall(SYS_getgroups, 0, NULL);
    REQUIRE(original_count >= 0);
    gid_t *original_groups = malloc((original_count + 1) * sizeof(*original_groups));
    REQUIRE(original_groups != NULL);
    REQUIRE(syscall(SYS_getgroups, original_count, original_groups) == original_count);
    unsigned group_count = group ? 4 : 3;
    gid_t requested[4] = {group ? 5004 : 4003, group ? 5002 : 4001, group ? 5001 : 4001, 5002};
    gid_t expected_groups[4] = {group ? 5001 : 4001, group ? 5002 : 4001, group ? 5002 : 4003, group ? 5004 : UINT_MAX};
    EXPECT(syscall(SYS_setgroups, group_count, requested) == 0);
    for (unsigned i = 0; i < 4; ++i) shared->result[group].groups[i] = UINT_MAX;
    long recorded_count = syscall(SYS_getgroups, 4, shared->result[group].groups);
    EXPECT(recorded_count == group_count);
    shared->result[group].ngroups = recorded_count;
    checks += check_group_faults(group_count, expected_groups);
    checks += check_group_ids(real_gid, effective_gid);
    checks += check_supplementary_groups(group_count, expected_groups);
    checks += check_user_ids(real_uid, effective_uid);
    checks += check_resids(real_uid, effective_uid, real_gid, effective_gid);
    long original_personality = syscall(SYS_personality, 0xffffffffUL);
    EXPECT(original_personality >= 0);
    unsigned personality_value = group ? PER_LINUX : PER_LINUX32;
    EXPECT(personality(personality_value) == original_personality);
    EXPECT((shared->result[group].real_uid = syscall(SYS_getuid)) == real_uid);
    EXPECT((shared->result[group].effective_uid = syscall(SYS_geteuid)) == effective_uid);
    checks += check_resid_faults(SYS_getresuid, real_uid, effective_uid);
    checks += check_resid_faults(SYS_getresgid, real_gid, effective_gid);
    shared->result[group].pid = getpid();
    shared->result[group].group = getpgrp();
    while (!atomic_load_explicit(&shared->handoff_closed, memory_order_acquire)) usleep(100);
    shared->result[group].begin_ns = timestamp();
    checks += check_null_io(null_fd, inaccessible, &null_reads, &null_writes, &vector_reads, pipefd, &splices, &random_seeks, &full_writes);
    for (unsigned round = 0; round < ROUNDS; ++round) {
        unsigned initial = (3 * round) & 0777;
        unsigned written[2] = {(initial + 1) & 0777, (initial + 2) & 0777};
        struct history *history = &shared->history[round];
        if (!group) {
            long previous = syscall(SYS_umask, 010000 | initial);
            EXPECT(previous >= 0 && previous <= 0777);
            if (!round) shared->original_mask = previous;
            else EXPECT((unsigned)previous == shared->history[round - 1].final_mask);
        }
        boundary(&shared->start);
#ifdef LIVE_WORKLOAD
        if (!forked && atomic_load_explicit(&shared->fork_requested, memory_order_acquire)) {
            forked = fork(); REQUIRE(forked >= 0);
            if (!forked) fork_caller(shared, group);
        }
#endif
        checks += check_null_io(null_fd, inaccessible, &null_reads, &null_writes, &vector_reads, pipefd, &splices, &random_seeks, &full_writes);
        EXPECT(sched_getcpu() == (int)group);
        {
            unsigned cpu = UINT_MAX, node = UINT_MAX;
            EXPECT(cpu_output(&cpu_queries, &cpu, &node) == 0);
            EXPECT(cpu == group && node == 0);
        }
        EXPECT(syscall(SYS_personality, 0xffffffffUL) == personality_value);
        checks += check_group_ids(real_gid, effective_gid);
    checks += check_supplementary_groups(group_count, expected_groups);
    checks += check_user_ids(real_uid, effective_uid);
    checks += check_resids(real_uid, effective_uid, real_gid, effective_gid);
        atomic_fetch_add_explicit(&shared->ready[round], 1, memory_order_acq_rel);
        while (atomic_load_explicit(&shared->ready[round], memory_order_acquire) != 2) __asm__ volatile("pause");
        if (!group) atomic_store_explicit(&shared->release_ns[round], timestamp() + 1000000, memory_order_release);
        uint64_t release;
        while (!(release = atomic_load_explicit(&shared->release_ns[round], memory_order_acquire))) __asm__ volatile("pause");
        while (timestamp() < release) __asm__ volatile("pause");
        struct exchange *call = &history->call[group];
        call->begin_ns = timestamp();
        long previous = group ? (long)umask(0170000 | written[group]) : syscall(SYS_umask, 010000 | written[group]);
        call->end_ns = timestamp();
        EXPECT(previous >= 0 && previous <= 0777);
        call->previous = previous;
        boundary(&shared->stored);
        int first_zero = history->call[0].previous == initial && history->call[1].previous == written[0];
        int first_one = history->call[1].previous == initial && history->call[0].previous == written[1];
        EXPECT(first_zero != first_one);
        unsigned final_mask = written[first_zero ? 1 : 0];
        if (!group) history->final_mask = final_mask;
        checks += file_mode(round, final_mask, effective_gid); ++files;
        EXPECT(syscall(SYS_personality, 0xffffffffUL) == personality_value);
        checks += check_group_ids(real_gid, effective_gid);
    checks += check_supplementary_groups(group_count, expected_groups);
    checks += check_user_ids(real_uid, effective_uid);
    checks += check_resids(real_uid, effective_uid, real_gid, effective_gid);
        checks += check_null_io(null_fd, inaccessible, &null_reads, &null_writes, &vector_reads, pipefd, &splices, &random_seeks, &full_writes);
        EXPECT(sched_getcpu() == (int)group);
        {
            unsigned cpu = UINT_MAX, node = UINT_MAX;
            EXPECT(cpu_output(&cpu_queries, &cpu, &node) == 0);
            EXPECT(cpu == group && node == 0);
        }
        boundary(&shared->checked);
        if (!group) atomic_store_explicit(&shared->progress, round + 1, memory_order_release);
    }
#ifdef LIVE_WORKLOAD
    REQUIRE(forked > 0);
    int child_status = -1;
    REQUIRE(waitpid(forked, &child_status, 0) == forked && WIFEXITED(child_status) && WEXITSTATUS(child_status) == 0);
    shared->forked[group].wait_status = child_status;
#endif
    if (!group) EXPECT(syscall(SYS_umask, shared->original_mask) == shared->history[ROUNDS - 1].final_mask);
    boundary(&shared->finished);
    shared->result[group].end_ns = timestamp();
    EXPECT(personality(original_personality) == (int)personality_value);
    EXPECT(syscall(SYS_setresgid, original_ids[0], original_ids[1], original_ids[2]) == 0);
    checks += check_group_ids(original_ids[0], original_ids[1]);
    EXPECT(syscall(SYS_setresuid, original_uids[0], original_uids[1], original_uids[2]) == 0);
    checks += check_user_ids(original_uids[0], original_uids[1]);
    checks += check_resids(original_uids[0], original_uids[1], original_ids[0], original_ids[1]);
    EXPECT(syscall(SYS_setgroups, original_count, original_groups) == 0);
    checks += check_supplementary_groups(original_count, original_groups);
    shared->result[group].restored_ngroups = original_count;
    free(original_groups);
    EXPECT((shared->result[group].restored_real_uid = syscall(SYS_getuid)) == original_uids[0]);
    EXPECT((shared->result[group].restored_effective_uid = syscall(SYS_geteuid)) == original_uids[1]);
    checks += check_null_io(null_fd, inaccessible, &null_reads, &null_writes, &vector_reads, pipefd, &splices, &random_seeks, &full_writes);
    REQUIRE(close(pipefd[0]) == 0 && close(pipefd[1]) == 0);
    REQUIRE(close(full_fd) == 0 && close(random_fd) == 0 && close(null_fd) == 0 && munmap(inaccessible, page) == 0);
    shared->result[group].null_reads = null_reads; shared->result[group].null_writes = null_writes;
    shared->result[group].vector_reads = vector_reads;
    shared->result[group].splices = splices;
    shared->result[group].random_seeks = random_seeks;
    shared->result[group].full_writes = full_writes;
    shared->result[group].cpu_queries = cpu_queries;
    shared->result[group].checks = checks;
    shared->result[group].files = files;
    if (argument->compiled) {
        REQUIRE(rt_cooperative_finish(&views, 0) == 0);
        REQUIRE(rt_cooperative_close(&views) == 0);
    }
    return 0;
}
#ifdef LIVE_WORKLOAD
static int fork_control(int release)
{
    int fd = open("/output/live-race.control", O_RDWR | O_CLOEXEC);
    REQUIRE(fd >= 0);
    struct stat info; REQUIRE(fstat(fd, &info) == 0 && info.st_size == sizeof(struct shared));
    struct shared *shared = mmap(NULL, sizeof(*shared), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    REQUIRE(shared != MAP_FAILED && close(fd) == 0);
    unsigned before = atomic_load_explicit(&shared->progress, memory_order_acquire);
    REQUIRE(before + 16 < ROUNDS);
    if (!release) {
        REQUIRE(!atomic_load_explicit(&shared->fork_requested, memory_order_acquire));
        atomic_store_explicit(&shared->fork_requested, 1, memory_order_release);
        while (!atomic_load_explicit(&shared->child_ready[0], memory_order_acquire) ||
               !atomic_load_explicit(&shared->child_ready[1], memory_order_acquire)) usleep(100);
    } else {
        REQUIRE(atomic_load_explicit(&shared->child_ready[0], memory_order_acquire) &&
                atomic_load_explicit(&shared->child_ready[1], memory_order_acquire));
        atomic_store_explicit(&shared->fork_release, 1, memory_order_release);
        while (!atomic_load_explicit(&shared->child_done[0], memory_order_acquire) ||
               !atomic_load_explicit(&shared->child_done[1], memory_order_acquire)) usleep(100);
    }
    while (atomic_load_explicit(&shared->progress, memory_order_acquire) < before + 16) usleep(100);
    REQUIRE(munmap(shared, sizeof(*shared)) == 0);
    printf("stage,groups,descriptors_closed,errors\n%s,2,1,0\n", release ? "fork-release" : "fork-start");
    return 0;
}
static int snapshot(const char *tag)
{
    int fd = open("/output/live-race.control", O_RDWR | O_CLOEXEC);
    REQUIRE(fd >= 0);
    struct stat info;
    REQUIRE(fstat(fd, &info) == 0 && info.st_size == sizeof(struct shared));
    struct shared *shared = mmap(NULL, sizeof(*shared), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    REQUIRE(shared != MAP_FAILED && close(fd) == 0);
    unsigned before = atomic_load_explicit(&shared->progress, memory_order_acquire), after;
    REQUIRE(before + 16 < ROUNDS);
    uint64_t begin = timestamp();
    while ((after = atomic_load_explicit(&shared->progress, memory_order_acquire)) < before + 16) usleep(100);
    uint64_t end = timestamp();
    char path[128];
    snprintf(path, sizeof(path), "/output/live-%s-progress.csv", tag);
    FILE *out = fopen(path, "w"); REQUIRE(out != NULL);
    fputs("stage,rounds_before,rounds_after,begin_ns,end_ns,pid_0,pid_1,errors\n", out);
    fprintf(out, "%s,%u,%u,%llu,%llu,%d,%d,0\n", tag, before, after,
        (unsigned long long)begin, (unsigned long long)end, shared->result[0].pid, shared->result[1].pid);
    REQUIRE(fclose(out) == 0 && munmap(shared, sizeof(*shared)) == 0);
    printf("stage,groups,progress,errors\n%s,2,1,0\n", tag);
    return 0;
}
#endif
int main(int argc, char **argv)
{
    alarm(40);
#ifdef LIVE_WORKLOAD
    if (argc == 3 && !strcmp(argv[1], "--exec-child")) {
        REQUIRE(strlen(argv[2]) == 1 && (argv[2][0] == '0' || argv[2][0] == '1'));
        exec_caller((unsigned)(argv[2][0] - '0'));
        REQUIRE(0);
    }
    if (argc == 3 && !strcmp(argv[1], "--snapshot")) return snapshot(argv[2]);
    if (argc == 2 && !strcmp(argv[1], "--fork-start")) return fork_control(0);
    if (argc == 2 && !strcmp(argv[1], "--fork-release")) return fork_control(1);
#else
    (void)argc; (void)argv;
#endif
    const char *text = getenv("RT_WORKLOAD_VIEW_FDS");
    int compiled = text != NULL, offered[2] = {-1, -1};
    if (compiled) {
        char extra;
        REQUIRE(sscanf(text, "%d,%d%c", &offered[0], &offered[1], &extra) == 2);
        REQUIRE(offered[0] >= 0 && offered[1] >= 0);
    }
#ifdef LIVE_WORKLOAD
    int control = open("/output/live-race.control", O_CREAT | O_EXCL | O_RDWR | O_CLOEXEC, 0600);
    REQUIRE(control >= 0 && ftruncate(control, sizeof(struct shared)) == 0);
    struct shared *shared = mmap(NULL, sizeof(*shared), PROT_READ | PROT_WRITE, MAP_SHARED, control, 0);
    REQUIRE(close(control) == 0);
#else
    struct shared *shared = mmap(NULL, sizeof(*shared), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
#endif
    REQUIRE(shared != MAP_FAILED);
    atomic_init(&shared->fork_requested, 0); atomic_init(&shared->fork_release, 0);
    for (unsigned group = 0; group < 2; ++group) {
        atomic_init(&shared->child_ready[group], 0); atomic_init(&shared->child_done[group], 0);
    }
    atomic_init(&shared->handoff_closed, 0);
    atomic_init(&shared->progress, 0);
    for (unsigned round = 0; round < ROUNDS; ++round) {
        atomic_init(&shared->ready[round], 0);
        atomic_init(&shared->release_ns[round], 0);
    }
    pthread_barrierattr_t attribute;
    REQUIRE(pthread_barrierattr_init(&attribute) == 0);
    REQUIRE(pthread_barrierattr_setpshared(&attribute, PTHREAD_PROCESS_SHARED) == 0);
    REQUIRE(pthread_barrier_init(&shared->start, &attribute, 2) == 0);
    REQUIRE(pthread_barrier_init(&shared->stored, &attribute, 2) == 0);
    REQUIRE(pthread_barrier_init(&shared->checked, &attribute, 2) == 0);
    REQUIRE(pthread_barrier_init(&shared->finished, &attribute, 2) == 0);
    REQUIRE(pthread_barrierattr_destroy(&attribute) == 0);
    REQUIRE(mknod("/dev/rt-full", S_IFCHR | 0644, makedev(1, 7)) == 0 || errno == EEXIST);
    REQUIRE(mknod("/dev/rt-urandom", S_IFCHR | 0644, makedev(1, 9)) == 0 || errno == EEXIST);
    random_fd = open("/dev/rt-urandom", O_RDONLY | O_CLOEXEC); REQUIRE(random_fd >= 0);
    full_fd = open("/dev/rt-full", O_WRONLY | O_CLOEXEC); REQUIRE(full_fd >= 0);
    int null_fd = open("/dev/null", O_RDWR | O_CLOEXEC); REQUIRE(null_fd >= 0);
    int pipefd[2]; REQUIRE(pipe2(pipefd, O_CLOEXEC | O_NONBLOCK) == 0);
    pid_t children[2];
    struct argument arguments[2];
    void *stacks[2];
    const size_t stack_bytes = 1024 * 1024;
    for (unsigned group = 0; group < 2; ++group) {
        stacks[group] = mmap(NULL, stack_bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_STACK, -1, 0);
        REQUIRE(stacks[group] != MAP_FAILED);
        arguments[group] = (struct argument){shared, group, compiled, null_fd, pipefd[0], pipefd[1]};
        children[group] = clone(caller, (char *)stacks[group] + stack_bytes, CLONE_FS | SIGCHLD, &arguments[group]);
        REQUIRE(children[group] >= 0);
    }
    if (compiled) {
        REQUIRE(close(offered[0]) == 0);
        if (offered[1] != offered[0]) REQUIRE(close(offered[1]) == 0);
    }
    atomic_store_explicit(&shared->handoff_closed, 1, memory_order_release);
#ifdef LIVE_WORKLOAD
    while (atomic_load_explicit(&shared->progress, memory_order_acquire) < 16) usleep(100);
    int ready = open("/output/live-race-ready", O_CREAT | O_EXCL | O_WRONLY | O_CLOEXEC, 0600);
    REQUIRE(ready >= 0 && close(ready) == 0);
    const char *ready_text = getenv("RT_WORKLOAD_READY_FD");
    if (ready_text) {
        char *end; long descriptor = strtol(ready_text, &end, 10); int64_t pid = getpid();
        REQUIRE(!*end && descriptor >= 0 && rt_view_write(descriptor, &pid, sizeof(pid)) == 0 && close(descriptor) == 0);
    }
#endif
    for (unsigned group = 0; group < 2; ++group) {
        int status = 0;
        REQUIRE(waitpid(children[group], &status, 0) == children[group]);
        REQUIRE(WIFEXITED(status) && WEXITSTATUS(status) == 0);
        REQUIRE(munmap(stacks[group], stack_bytes) == 0);
    }
    unsigned char leftover;
    errno = 0; REQUIRE(read(pipefd[0], &leftover, 1) == -1 && errno == EAGAIN);
    FILE *pipe_end = fopen("/output/" OUTPUT_PREFIX "-pipe.csv", "w"); REQUIRE(pipe_end != NULL);
    fputs("groups,pipe_empty,errors\n2,1,0\n", pipe_end);
    REQUIRE(fclose(pipe_end) == 0 && close(pipefd[0]) == 0 && close(pipefd[1]) == 0);
    REQUIRE(close(full_fd) == 0 && close(random_fd) == 0 && close(null_fd) == 0);
    gid_t parent_ids[3];
    REQUIRE(syscall(SYS_getresgid, &parent_ids[0], &parent_ids[1], &parent_ids[2]) == 0);
    REQUIRE(file_mode(ROUNDS, shared->original_mask, parent_ids[1]) > 0);
    FILE *history = fopen("/output/" OUTPUT_PREFIX "-history.csv", "w");
    REQUIRE(history != NULL);
    fputs("round,initial,written_0,written_1,previous_0,previous_1,final_mask,begin_0,end_0,begin_1,end_1\n", history);
    for (unsigned round = 0; round < ROUNDS; ++round) {
        struct history *h = &shared->history[round];
        unsigned initial = (3 * round) & 0777;
        fprintf(history, "%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu\n", round, initial, (initial + 1) & 0777, (initial + 2) & 0777,
            h->call[0].previous, h->call[1].previous, h->final_mask,
            (unsigned long long)h->call[0].begin_ns, (unsigned long long)h->call[0].end_ns,
            (unsigned long long)h->call[1].begin_ns, (unsigned long long)h->call[1].end_ns);
    }
    REQUIRE(fclose(history) == 0);
#ifdef LIVE_WORKLOAD
    FILE *forks = fopen("/output/live-forks.csv", "w"); REQUIRE(forks != NULL);
    fputs("group,pid,parent,pgrp,rounds,checks,files,cpu_queries,wait_status,null_reads,null_writes,vector_reads,splices,random_seeks,full_writes,descriptors_closed_ns,exec_ns,ready_ns,begin_ns,end_ns,errors\n", forks);
    for (unsigned group = 0; group < 2; ++group) {
        struct fork_record *record = &shared->forked[group];
        fprintf(forks, "%u,%d,%d,%d,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,0\n", group,
            record->pid, record->parent, record->pgrp, record->rounds, record->checks, record->files,
            record->cpu_queries, record->wait_status, record->null_reads, record->null_writes, record->vector_reads, record->splices, record->random_seeks, record->full_writes,
            (unsigned long long)record->descriptors_closed_ns,
            (unsigned long long)record->exec_ns, (unsigned long long)record->ready_ns, (unsigned long long)record->begin_ns, (unsigned long long)record->end_ns);
    }
    REQUIRE(fclose(forks) == 0);
#endif
    FILE *nulls = fopen("/output/" OUTPUT_PREFIX "-null.csv", "w"); REQUIRE(nulls != NULL);
    fputs("group,reads,writes,vector_reads,splices,random_seeks,full_writes,shared_fd,device,inode,pipe_inode,random_fd,random_inode,full_fd,full_inode,errors\n", nulls);
    for (unsigned group = 0; group < 2; ++group) {
        struct record *record = &shared->result[group];
        fprintf(nulls, "%u,%u,%u,%u,%u,%u,%u,%d,%llu,%llu,%llu,%d,%llu,%d,%llu,0\n", group, record->null_reads, record->null_writes, record->vector_reads, record->splices, record->random_seeks, record->full_writes,
            record->null_fd, (unsigned long long)record->null_device, (unsigned long long)record->null_inode, (unsigned long long)record->pipe_inode, record->random_fd, (unsigned long long)record->random_inode, record->full_fd, (unsigned long long)record->full_inode);
    }
    REQUIRE(fclose(nulls) == 0);
    FILE *groups = fopen("/output/" OUTPUT_PREFIX "-groups.csv", "w");
    REQUIRE(groups != NULL);
    fputs("group,count,gid_0,gid_1,gid_2,gid_3,restored_count,errors\n", groups);
    for (unsigned group = 0; group < 2; ++group) {
        struct record *record = &shared->result[group];
        fprintf(groups, "%u,%u,%u,%u,%u,%u,%u,0\n", group, record->ngroups,
            record->groups[0], record->groups[1], record->groups[2], record->groups[3], record->restored_ngroups);
    }
    REQUIRE(fclose(groups) == 0);
    FILE *uids = fopen("/output/" OUTPUT_PREFIX "-uids.csv", "w");
    REQUIRE(uids != NULL);
    fputs("group,real_uid,effective_uid,restored_real_uid,restored_effective_uid,errors\n", uids);
    for (unsigned group = 0; group < 2; ++group) {
        struct record *record = &shared->result[group];
        fprintf(uids, "%u,%u,%u,%u,%u,0\n", group, record->real_uid, record->effective_uid,
            record->restored_real_uid, record->restored_effective_uid);
    }
    REQUIRE(fclose(uids) == 0);
    FILE *ids = fopen("/output/" OUTPUT_PREFIX "-ids.csv", "w");
    REQUIRE(ids != NULL);
    fputs("group,pid,pgrp,cpu,begin_ns,end_ns,offered_fds_closed,errors\n", ids);
    puts("group,rounds,exchanges,cpu_queries,state_checks,files_checked,shared_fs,private_task,errors");
    for (unsigned group = 0; group < 2; ++group) {
        struct record *record = &shared->result[group];
        REQUIRE(record->pid == children[group] && record->group == children[group]);
        fprintf(ids, "%u,%d,%d,%u,%llu,%llu,1,0\n", group, record->pid, record->group, group,
            (unsigned long long)record->begin_ns, (unsigned long long)record->end_ns);
        printf("%u,%u,%u,%u,%u,%u,1,1,0\n", group, ROUNDS, ROUNDS, record->cpu_queries, record->checks, record->files);
    }
    REQUIRE(fclose(ids) == 0);
    REQUIRE(pthread_barrier_destroy(&shared->start) == 0 && pthread_barrier_destroy(&shared->stored) == 0);
    REQUIRE(pthread_barrier_destroy(&shared->checked) == 0 && pthread_barrier_destroy(&shared->finished) == 0);
    REQUIRE(munmap(shared, sizeof(*shared)) == 0);
    return 0;
}
