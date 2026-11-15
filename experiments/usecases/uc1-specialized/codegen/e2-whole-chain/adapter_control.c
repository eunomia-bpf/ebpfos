// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the existing component loader and retained per-file versions. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <pthread.h>
#include <sched.h>
#include <time.h>
#include <sys/mman.h>
#include <sys/uio.h>
#include <sys/wait.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include "../../../../../runtime/link/component_version.h"
#include "../../../../../runtime/measure/read_bytes.h"

/* Reuse the stock diagnostic observer; close it before any timed work. */
struct observer;
#ifdef ADAPTER_VERIFIER_TRACE
/* Diagnostic controller only; the production loader keeps compact logs. */
int __real_bpf_program__set_log_level(struct bpf_program *, __u32);
int __wrap_bpf_program__set_log_level(struct bpf_program *program, __u32 level)
{
 return __real_bpf_program__set_log_level(program, level | 2);
}
#endif
int component_observer_open(int, const char *, const char *, const char *, struct observer **);
int component_observer_count(struct observer *, uint64_t *);
void component_observer_close(struct observer *);

enum { WORKERS = 4, DATA_BYTES = 16384, ITERATIONS = 262144 };
static unsigned char payload[DATA_BYTES];

static int check(const char *name, int passed)
{
 printf("check,%s,%d\n", name, !!passed);
 return passed ? 0 : -EIO;
}

static int data_file(const char *path)
{
 int fd = open(path, O_CREAT | O_RDWR | O_CLOEXEC, 0600);
 if (fd < 0) return -errno;
 if (ftruncate(fd, DATA_BYTES) || pwrite(fd, payload, DATA_BYTES, 0) != DATA_BYTES) {
  int error = errno ? -errno : -EIO;
  close(fd);return error;
 }
 return fd;
}

static int read_cases(int native, int selected)
{
 const size_t lengths[] = {0, 1, 7, 64, 4095, 4096, 4097, 8192, DATA_BYTES + 1};
 const off_t offsets[] = {0, 1, 4095, 4096, 8191, DATA_BYTES - 1, DATA_BYTES, DATA_BYTES + 1, -1};
 unsigned char before[DATA_BYTES + 4096], after[DATA_BYTES + 4096];
 for (size_t i = 0; i < sizeof(lengths)/sizeof(*lengths); ++i)
  for (size_t j = 0; j < sizeof(offsets)/sizeof(*offsets); ++j) {
   memset(before, 0xa5, sizeof(before));memset(after, 0xa5, sizeof(after));
   errno = 0;ssize_t a = pread(native, before, lengths[i], offsets[j]);int ae = errno;
   errno = 0;ssize_t b = pread(selected, after, lengths[i], offsets[j]);int be = errno;
   if (a != b || (a < 0 && ae != be) || memcmp(before, after, sizeof(before)))
    return check("pread-count-offset-eof", 0);
  }
 if (check("pread-count-offset-eof", 1)) return -EIO;
 struct iovec a[] = {{before, 11}, {before + 11, 37}};
 struct iovec b[] = {{after, 11}, {after + 11, 37}};
 if (lseek(native, 3, SEEK_SET) != 3 || lseek(selected, 3, SEEK_SET) != 3 ||
     readv(native, a, 2) != 48 || readv(selected, b, 2) != 48 ||
     memcmp(before, after, 48) || memcmp(after, payload + 3, 48))
  return check("readv-unchanged", 0);
 if (check("readv-unchanged", 1)) return -EIO;
 if (lseek(native, 0, SEEK_SET) || lseek(selected, 0, SEEK_SET) ||
     read(native, before, 64) != 64 || read(selected, after, 64) != 64 ||
     memcmp(before, after, 64) || lseek(selected, 0, SEEK_CUR) != 64)
  return check("read-position", 0);
 if (check("read-position", 1)) return -EIO;
 long page = sysconf(_SC_PAGESIZE);
 void *memory = mmap(NULL, page*2, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
 if (memory == MAP_FAILED) return -errno;
 int error = mprotect((char *)memory + page, page, PROT_NONE) ? -errno : 0;
 if (!error) {
  errno = 0;ssize_t x = pread(native, (char *)memory + page, 64, 0);int xe = errno;
  errno = 0;ssize_t y = pread(selected, (char *)memory + page, 64, 0);int ye = errno;
  error = check("fault-protected-buffer", x == -1 && y == x && xe == EFAULT && ye == xe);
 }
 if (!error) {
  ssize_t x = pread(native, (char *)memory + page - 32, 128, 0);
  ssize_t y = pread(selected, (char *)memory + page - 32, 128, 0);
  error = check("partial-buffer-fault", x == 32 && y == x &&
                !memcmp((char *)memory + page - 32, payload, 32));
 }
 munmap(memory, page*2);
 return error;
}

struct timing {
 pthread_barrier_t *start, *finish;
 int fd, cpu, error;
 uint64_t checksum;
};
static void *read_worker(void *opaque)
{
 struct timing *work = opaque;
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(work->cpu, &cpus);
 work->error = pthread_setaffinity_np(pthread_self(), sizeof(cpus), &cpus);
 pthread_barrier_wait(work->start);
 unsigned char bytes[64];
 for (unsigned i = 0; !work->error && i < ITERATIONS; ++i) {
  if (!measure_pread_matches(work->fd, bytes, payload, sizeof(bytes), 0)) work->error = EIO;
  else work->checksum += bytes[i % sizeof(bytes)];
 }
 pthread_barrier_wait(work->finish);
 return NULL;
}
static uint64_t now_ns(void)
{
 struct timespec time;
 clock_gettime(CLOCK_MONOTONIC_RAW, &time);
 return (uint64_t)time.tv_sec*1000000000 + time.tv_nsec;
}
static int time_reads(const int *fds, const char *arm, unsigned cycle)
{
 pthread_t threads[WORKERS];struct timing work[WORKERS] = {};
 pthread_barrier_t start, finish;
 pthread_barrier_init(&start, NULL, WORKERS + 1);
 pthread_barrier_init(&finish, NULL, WORKERS + 1);
 for (int i = 0; i < WORKERS; ++i) {
  work[i] = (struct timing){.start = &start, .finish = &finish, .fd = fds[i], .cpu = i};
  int error = pthread_create(&threads[i], NULL, read_worker, &work[i]);
  if (error) {fprintf(stderr, "pthread_create: %s\n", strerror(error));exit(1);}
 }
 uint64_t begin = now_ns();
 pthread_barrier_wait(&start);pthread_barrier_wait(&finish);
 uint64_t elapsed = now_ns() - begin, checksum = 0;int error = 0;
 for (int i = 0; i < WORKERS; ++i) {
  pthread_join(threads[i], NULL);error |= work[i].error;checksum += work[i].checksum;
 }
 pthread_barrier_destroy(&start);pthread_barrier_destroy(&finish);
 printf("timing,%u,%s,%u,%llu,%llu,%d\n", cycle, arm, WORKERS*ITERATIONS,
        (unsigned long long)elapsed, (unsigned long long)checksum, error);
 return error ? -error : 0;
}

static int exercise(struct rt_component_version **version, const char *entry, int measure)
{
 int native[WORKERS], selected[WORKERS], foreign = -1, late = -1, link = -1, error = 0;
 struct observer *observer = NULL;unsigned char bytes[64];uint64_t calls = 0;
 for (int i = 0; i < WORKERS; ++i) native[i] = selected[i] = -1;
 for (int i = 0; i < WORKERS; ++i) {
  char path[64];snprintf(path, sizeof(path), "/tmp/native-%d", i);
  native[i] = data_file(path);if (native[i] < 0) {error = native[i];goto done;}
 }
 foreign = data_file("/foreign-file");if (foreign < 0) {error = foreign;goto done;}
 error = component_observer_open(rt_component_version_program(*version, 0), entry,
           "/observer.o", "/output/observer.log", &observer);
 printf("observer,%d\n", error);if (error) goto done;
 link = rt_component_version_bind_objects(*version, NULL);
 printf("publish-per-object,%d\n", link < 0 ? link : 0);
 if (link < 0) {error = link;goto done;}
 for (int i = 0; i < WORKERS; ++i) {
  char path[64];snprintf(path, sizeof(path), "/tmp/selected-%d", i);
  selected[i] = data_file(path);if (selected[i] < 0) {error = selected[i];goto done;}
 }
 if (pread(native[0], bytes, sizeof(bytes), 0) != sizeof(bytes) ||
     pread(foreign, bytes, sizeof(bytes), 0) != sizeof(bytes) ||
     component_observer_count(observer, &calls) ||
     (printf("observer-count,existing-and-foreign,%llu\n", (unsigned long long)calls),
      error = check("existing-and-foreign-files-native", calls == 0))) {if (!error) error = -EIO;goto done;}
 if (pread(selected[0], bytes, sizeof(bytes), 0) != sizeof(bytes) ||
     memcmp(bytes, payload, sizeof(bytes)) || component_observer_count(observer, &calls) ||
     (printf("observer-count,selected,%llu\n", (unsigned long long)calls),
      error = check("selected-file-enters-new-jit", calls == 1))) {if (!error) error = -EIO;goto done;}
 struct iovec vector = {bytes, sizeof(bytes)};
 if (lseek(selected[0], 0, SEEK_SET) || readv(selected[0], &vector, 1) != sizeof(bytes) ||
     component_observer_count(observer, &calls) ||
     (error = check("readv-keeps-original-method", calls == 1))) {if (!error) error = -EIO;goto done;}
 error = read_cases(native[0], selected[0]);if (error) goto done;
 int pipefd[2];
 if (pipe(pipefd)) {error = -errno;goto done;}
 error = check("pipe-peer", write(pipefd[1], payload, sizeof(bytes)) == sizeof(bytes) &&
                read(pipefd[0], bytes, sizeof(bytes)) == sizeof(bytes) &&
                !memcmp(bytes, payload, sizeof(bytes)));
 close(pipefd[0]);close(pipefd[1]);if (error) goto done;
 error = rt_component_link_detach(link);printf("detach,%d\n", error);
 close(link);link = -1;if (error) goto done;
 late = data_file("/tmp/late-native");if (late < 0) {error = late;goto done;}
 uint64_t previous = calls;
 if (component_observer_count(observer, &previous) ||
     pread(late, bytes, sizeof(bytes), 0) != sizeof(bytes) ||
     component_observer_count(observer, &calls) ||
     (error = check("late-open-native", calls == previous))) {if (!error) error = -EIO;goto done;}
 if (pread(selected[0], bytes, sizeof(bytes), 0) != sizeof(bytes) ||
     component_observer_count(observer, &calls) ||
     (error = check("selected-file-retains-version", calls == previous + 1))) {if (!error) error = -EIO;goto done;}
 component_observer_close(observer);observer = NULL;
 rt_component_version_close(*version);*version = NULL;
 pid_t child = fork();
 if (child < 0) {error = -errno;goto done;}
 if (!child) _exit(pread(selected[0], bytes, sizeof(bytes), 0) == sizeof(bytes) &&
                   !memcmp(bytes, payload, sizeof(bytes)) ? 0 : 1);
 int status;
 if (waitpid(child, &status, 0) != child) {error = -errno;goto done;}
 error = check("inherited-file-keeps-code-after-owner-close", WIFEXITED(status) && !WEXITSTATUS(status));
 if (error) goto done;
 if (measure) for (unsigned cycle = 0; cycle < 5; ++cycle) {
  if (cycle & 1) {error = time_reads(selected, "selected", cycle);if (!error) error = time_reads(native, "native", cycle);}
  else {error = time_reads(native, "native", cycle);if (!error) error = time_reads(selected, "selected", cycle);}
  if (error) goto done;
 }
done:
 component_observer_close(observer);
 if (link >= 0) {rt_component_link_detach(link);close(link);}
 for (int i = 0; i < WORKERS; ++i) {if (native[i] >= 0) close(native[i]);if (selected[i] >= 0) close(selected[i]);}
 if (foreign >= 0) close(foreign);if (late >= 0) close(late);
 return error;
}

static int native_control(void)
{
 int fds[WORKERS], error = 0;
 for (int i = 0; i < WORKERS; ++i) fds[i] = -1;
 for (int i = 0; i < WORKERS; ++i) {
  char path[64];snprintf(path, sizeof(path), "/tmp/reference-%d", i);
  fds[i] = data_file(path);if (fds[i] < 0) {error = fds[i];goto done;}
 }
 error = read_cases(fds[0], fds[1]);
 if (!error) error = time_reads(fds, "native-control", 0);
done:
 for (int i = 0; i < WORKERS; ++i) if (fds[i] >= 0) close(fds[i]);
 return error;
}

int main(int argc, char **argv)
{
 for (size_t i = 0; i < sizeof(payload); ++i) payload[i] = (unsigned char)(i*17 + 13);
 if (argc == 2 && !strcmp(argv[1], "native")) return native_control() ? 1 : 0;
 if (argc < 5 || argc > 7) return 2;
 const char *entry = argv[2], *field = argv[4];
 struct rt_component_version *version = NULL;
 int error = rt_component_version_open(argv[1], &entry, 1, &entry, 1, &version);
 printf("open,%d\n", error);
 if (!error) {
  error = rt_component_version_add_target(version, entry, NULL);
  printf("table-only,%d\n", error);
 }
 if (!error) {
  error = rt_component_version_add_table_fields(version, argv[3], &field, &entry, 1);
  printf("table-binding,%d\n", error);
 }
 if (!error) {
  error = rt_component_version_load(version, "/output/verifier", NULL);
  printf("normal-load,%d\n", error);
 }
 if (!error) {
  struct bpf_prog_info info = {};
  __u32 size = sizeof(info);
  int fd = rt_component_version_program(version, 0);
  error = bpf_prog_get_info_by_fd(fd, &info, &size);
  printf("program-info,%d,tier,%u\n", error, info.tier);
 }
 if (!error && argc >= 6) error = exercise(&version, entry, argc == 7);
 rt_component_version_close(version);
 return error ? 1 : 0;
}
