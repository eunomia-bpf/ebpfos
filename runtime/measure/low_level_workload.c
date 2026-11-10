// SPDX-License-Identifier: GPL-2.0-only
/* Userspace reference workloads for live native entry replacement. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/fs.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static unsigned checks;
static void require(int okay, const char *operation)
{
 if (!okay) { perror(operation); exit(2); }
 ++checks;
}
static uint64_t now(void)
{
 struct timespec ts;
 require(clock_gettime(CLOCK_MONOTONIC, &ts) == 0, "clock_gettime");
 return (uint64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
}
static void transfer(int fd, void *data, size_t bytes, int writing)
{
 unsigned char *p = data;
 while (bytes) {
  ssize_t n = writing ? write(fd, p, bytes) : read(fd, p, bytes);
  if (n < 0 && errno == EINTR) continue;
  require(n > 0, writing ? "write" : "read");
  p += n; bytes -= (size_t)n;
 }
}
static uint64_t syscalls(void)
{
 pid_t expected = getpid();
 for (unsigned i = 0; i < 32768; ++i)
  require(syscall(SYS_getpid) == expected, "getpid result");
 errno = 0;
 require(syscall(0x7fffffff) == -1 && errno == ENOSYS, "unknown syscall result");
 return 32769;
}
static uint64_t file_mask(void)
{
 mode_t initial = umask(0027);
 require(umask(010077) == 0027, "previous creation mask");
 require(umask(0027) == 0077, "creation mask discards high bits");
 char directory[] = "/tmp/wk-mask-XXXXXX";
 require(mkdtemp(directory) != NULL, "creation mask directory");
 int parent = open(directory, O_RDONLY | O_DIRECTORY);
 require(parent >= 0, "creation mask parent");
 int fd = openat(parent, "created", O_CREAT | O_EXCL | O_RDWR, 0666);
 require(fd >= 0, "masked file creation");
 struct stat status;
 require(fstat(fd, &status) == 0 && (status.st_mode & 0777) == 0640,
         "creation mask changes file mode");
 require(close(fd) == 0 && unlinkat(parent, "created", 0) == 0 &&
         close(parent) == 0 && rmdir(directory) == 0, "creation mask cleanup");
 require(umask(initial) == 0027, "restore creation mask");
 return status.st_mode & 0777;
}

static uint64_t syscall_cost(uint64_t *elapsed)
{
 const unsigned calls = 1048576;
 cpu_set_t allowed, pinned;
 require(sched_getaffinity(0, sizeof(allowed), &allowed) == 0, "timing affinity");
 CPU_ZERO(&pinned);
 for (unsigned cpu = 0; cpu < CPU_SETSIZE; ++cpu)
  if (CPU_ISSET(cpu, &allowed)) { CPU_SET(cpu, &pinned); break; }
 require(sched_setaffinity(0, sizeof(pinned), &pinned) == 0, "pin timing CPU");
 long expected = syscall(SYS_getpid);
 require(expected > 0, "timing getpid");
 uint64_t sum = 0, start = now();
 /* The window includes the userspace loop and syscall wrapper. Check the
  * aggregate afterwards; the functional workload checks individual results. */
 for (unsigned i = 0; i < calls; ++i) sum += syscall(SYS_getpid);
 *elapsed = now() - start;
 require(sum == (uint64_t)expected * calls, "timing getpid aggregate");
 require(sched_setaffinity(0, sizeof(allowed), &allowed) == 0, "restore timing affinity");
 return calls;
}
static uint64_t fork_syscall_cost(uint64_t *elapsed)
{
 const unsigned calls = 1024;
 volatile struct { uint64_t end; long pid; } *result = mmap(NULL, sizeof(*result),
     PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
 require(result != MAP_FAILED, "fork timing mapping");
 *elapsed = 0;
 for (unsigned i = 0; i < calls; ++i) {
  result->end = 0; result->pid = 0;
  uint64_t start = now();
  /* Raw fork avoids libc child hooks before getpid. Time runs from the
   * parent's pre-fork clock read to the child's post-getpid clock read;
   * result stores, exit, wait completion and post-wait checks follow it. */
  long child = syscall(SYS_fork);
  if (!child) {
   long identity = syscall(SYS_getpid);
   struct timespec ts;
   if (clock_gettime(CLOCK_MONOTONIC, &ts)) _exit(3);
   result->end = (uint64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
   result->pid = identity;
   _exit(0);
  }
  if (child < 0) require(0, "timed fork");
  int status; pid_t waited;
  do { waited = waitpid((pid_t)child, &status, 0); } while (waited < 0 && errno == EINTR);
  require(waited == child && WIFEXITED(status) && WEXITSTATUS(status) == 0,
          "timed fork child exit");
  require(result->pid == child && result->end >= start, "fork first syscall identity/time");
  *elapsed += result->end - start;
 }
 require(munmap((void *)result, sizeof(*result)) == 0, "fork timing unmap");
 return calls;
}
static uint64_t file_cost(const char *operation, uint64_t *elapsed)
{
 const unsigned calls = 1048576;
 char name[] = "/tmp/wk-hotfile-XXXXXX";
 int fd = mkstemp(name);
 require(fd >= 0, "hot file open");
 unsigned char initial[8192], data[64], actual[64];
 memset(initial, 'u', sizeof(initial));
 require(pwrite(fd, initial, sizeof(initial), 0) == sizeof(initial), "hot file initialize");
 struct stat expected, value;
 require(fstat(fd, &expected) == 0, "hot file identity");
 int reading = !strcmp(operation, "file-read");
 int writing = !strcmp(operation, "file-write");
 memset(data, reading ? 'u' : 'v', sizeof(data));
 uint64_t start = now();
 for (unsigned i = 0; i < calls; ++i) {
  if (reading) {
   require(pread(fd, actual, sizeof(actual), 0) == sizeof(actual) &&
           !memcmp(actual, data, sizeof(data)), "hot file read bytes");
  } else if (writing) {
   data[0] = (unsigned char)('v' + (i & 1));
   require(pwrite(fd, data, sizeof(data), 0) == sizeof(data), "hot file write bytes");
  } else {
   require(syscall(SYS_newfstatat, AT_FDCWD, name, &value, 0) == 0 &&
           value.st_ino == expected.st_ino && value.st_dev == expected.st_dev &&
           value.st_size == expected.st_size && value.st_mode == expected.st_mode,
           "hot file stat identity");
  }
 }
 *elapsed = now() - start;
 if (writing)
  require(pread(fd, actual, sizeof(actual), 0) == sizeof(actual) &&
          !memcmp(actual, data, sizeof(data)), "hot file written contents");
 require(close(fd) == 0 && unlink(name) == 0, "hot file cleanup");
 errno = 0;
 require(syscall(SYS_newfstatat, AT_FDCWD, name, &value, 0) == -1 && errno == ENOENT,
         "removed hot file absent");
 return calls;
}
/* Hot reads on two handles of one process whose f_op values differ: a tmpfs
 * file, the value the recorded assumption names, and a file on a disk file
 * system. Both loops use the same pread size and position. The tmpfs loop is
 * byte-checked and must be exact. The disk loop records short reads instead of
 * failing, because a published body that assumes the tmpfs read path serves the
 * disk handle from that path, and its read count is what shows it: the count
 * is evidence about the assumption's scope, not a workload failure.
 *
 * Prints one row and no other output:
 *   file-read-pair,CHECKS,VALUE,TMPFS_NS,DISK_NS,DISK_SHORT,DISK_BYTES
 */
static uint64_t file_read_pair(const char *disk_path, uint64_t *elapsed,
                               uint64_t *disk_elapsed, unsigned *disk_short,
                               unsigned *disk_bytes)
{
 const unsigned calls = 1048576;
 char name[] = "/tmp/wk-pairfile-XXXXXX";
 int tmpfd = mkstemp(name), diskfd;
 unsigned char initial[8192], data[64], actual[64];
 struct stat tmpstat, diskstat;
 *disk_short = 0; *disk_bytes = 0;
 require(tmpfd >= 0, "pair tmpfs open");
 memset(initial, 'u', sizeof(initial));
 require(pwrite(tmpfd, initial, sizeof(initial), 0) == sizeof(initial),
         "pair tmpfs initialize");
 require(fstat(tmpfd, &tmpstat) == 0, "pair tmpfs identity");
 diskfd = open(disk_path, O_RDONLY);
 require(diskfd >= 0, "pair disk open");
 require(fstat(diskfd, &diskstat) == 0, "pair disk identity");
 int same = diskstat.st_dev == tmpstat.st_dev;
 require(0 == same, "pair handles differ");
 memset(data, 'u', sizeof(data));
 uint64_t start = now();
 for (unsigned i = 0; i < calls; ++i)
  require(pread(tmpfd, actual, sizeof(actual), 0) == sizeof(actual) &&
          0 == memcmp(actual, data, sizeof(data)), "pair tmpfs read bytes");
 *elapsed = now() - start;
 start = now();
 for (unsigned i = 0; i < calls; ++i) {
  ssize_t got = pread(diskfd, actual, sizeof(actual), 0);
  if (got < 0) { *disk_short = calls - i; break; }
  if (0 == (got == (ssize_t)sizeof(actual))) {
   ++*disk_short; if (0 == *disk_bytes) *disk_bytes = (unsigned)got;
  }
 }
 *disk_elapsed = now() - start;
 require(close(tmpfd) == 0 && unlink(name) == 0 && close(diskfd) == 0,
         "pair cleanup");
 return calls;
}

static uint64_t faults(void)
{
 const size_t pages = 512, page = (size_t)sysconf(_SC_PAGESIZE);
 size_t length = pages * page;
 volatile unsigned char *p = mmap(NULL, length, PROT_READ | PROT_WRITE,
                                MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
 require(p != MAP_FAILED, "fault mapping");
 struct rusage before, after;
 require(getrusage(RUSAGE_SELF, &before) == 0, "fault count before");
 for (size_t i = 0; i < pages; ++i) p[i * page] = (unsigned char)(i * 17 + 31);
 require(getrusage(RUSAGE_SELF, &after) == 0, "fault count after");
 require(after.ru_minflt - before.ru_minflt >= (long)pages, "anonymous page faults");
 pid_t child = fork(); require(child >= 0, "fault fork");
 if (!child) {
  for (size_t i = 0; i < pages; ++i) p[i * page] ^= 0xa5;
  for (size_t i = 0; i < pages; ++i)
   if (p[i * page] != (unsigned char)((i * 17 + 31) ^ 0xa5)) _exit(3);
  _exit(0);
 }
 int status;
 require(waitpid(child, &status, 0) == child && WIFEXITED(status) &&
         WEXITSTATUS(status) == 0, "copy on write child");
 uint64_t sum = 0;
 for (size_t i = 0; i < pages; ++i) {
  require(p[i * page] == (unsigned char)(i * 17 + 31), "copy on write parent");
  sum += p[i * page];
 }
 require(munmap((void *)p, length) == 0, "fault unmap");
 return sum;
}
static uint64_t switches(void)
{
 cpu_set_t allowed, selected;
 require(sched_getaffinity(0, sizeof(allowed), &allowed) == 0, "get affinity");
 int cpu = -1;
 for (int i = 0; i < CPU_SETSIZE; ++i) if (CPU_ISSET(i, &allowed)) { cpu = i; break; }
 require(cpu >= 0, "available CPU");
 CPU_ZERO(&selected); CPU_SET(cpu, &selected);
 require(sched_setaffinity(0, sizeof(selected), &selected) == 0, "pin switch pair");
 int request[2], reply[2];
 require(pipe(request) == 0 && pipe(reply) == 0, "switch pipes");
 struct rusage before, after;
 require(getrusage(RUSAGE_SELF, &before) == 0, "switch count before");
 pid_t child = fork(); require(child >= 0, "switch fork");
 const unsigned rounds = 2048;
 if (!child) {
  close(request[1]); close(reply[0]);
  for (unsigned i = 0; i < rounds; ++i) {
   uint32_t word;
   transfer(request[0], &word, sizeof(word), 0);
   require(word == i, "switch child sequence");
   word ^= 0x6d31ab49;
   transfer(reply[1], &word, sizeof(word), 1);
  }
  _exit(0);
 }
 close(request[0]); close(reply[1]);
 for (unsigned i = 0; i < rounds; ++i) {
  uint32_t word = i;
  transfer(request[1], &word, sizeof(word), 1);
  transfer(reply[0], &word, sizeof(word), 0);
  require(word == (i ^ 0x6d31ab49), "switch parent sequence");
 }
 int status;
 require(waitpid(child, &status, 0) == child && WIFEXITED(status) &&
         WEXITSTATUS(status) == 0, "switch child exit");
 require(getrusage(RUSAGE_SELF, &after) == 0, "switch count after");
 require(after.ru_nvcsw + after.ru_nivcsw > before.ru_nvcsw + before.ru_nivcsw,
         "observed context switches");
 close(request[1]); close(reply[0]);
 require(sched_setaffinity(0, sizeof(allowed), &allowed) == 0, "restore affinity");
 return rounds;
}
static uint64_t file_faults(void)
{
 const size_t pages = 64, page = (size_t)sysconf(_SC_PAGESIZE);
 const size_t length = pages * page;
 char name[] = "/tmp/wk-fault-XXXXXX";
 int fd = mkstemp(name);
 require(fd >= 0, "file fault backing");
 require(unlink(name) == 0, "unlink fault backing");
 unsigned char *buffer = malloc(page);
 require(buffer != NULL, "file fault buffer");
 for (size_t i = 0; i < pages; ++i) {
  memset(buffer, (unsigned char)(i * 13 + 7), page);
  require(pwrite(fd, buffer, page, i * page) == (ssize_t)page, "file fault contents");
 }
 free(buffer);
 volatile unsigned char *p = mmap(NULL, length, PROT_READ | PROT_WRITE,
                                MAP_PRIVATE, fd, 0);
 require(p != MAP_FAILED, "private file mapping");
 uint64_t sum = 0;
 for (size_t i = 0; i < pages; ++i) {
  unsigned char expected = (unsigned char)(i * 13 + 7);
  require(p[i * page] == expected, "file read fault");
  p[i * page] ^= 0xa5;
  require(p[i * page] == (unsigned char)(expected ^ 0xa5), "file private write fault");
  sum += p[i * page];
 }
 require(munmap((void *)p, length) == 0, "discard private mapping");
 p = mmap(NULL, length, PROT_READ | PROT_WRITE, MAP_PRIVATE, fd, 0);
 require(p != MAP_FAILED, "remap file pages");
 for (size_t i = 0; i < pages; ++i)
  require(p[i * page] == (unsigned char)(i * 13 + 7), "file refault contents");
 require(mprotect((void *)p, length, PROT_NONE) == 0, "remove mapping access");
 require(mprotect((void *)p, length, PROT_READ) == 0, "restore read access");
 struct rlimit core = {0, 0};
 require(setrlimit(RLIMIT_CORE, &core) == 0, "disable child core dump");
 pid_t child = fork();
 require(child >= 0, "protection fault fork");
 if (!child) { p[0] = 1; _exit(4); }
 int status;
 require(waitpid(child, &status, 0) == child && WIFSIGNALED(status) &&
         WTERMSIG(status) == SIGSEGV, "read-only protection fault");
 require(p[0] == 7, "protection fault preserves backing");
 require(munmap((void *)p, length) == 0, "file fault unmap");
 require(close(fd) == 0, "file fault close");
 return sum;
}
static uint64_t c_paths(void)
{
 uint64_t sum = 0;
 /* One invocation stays inside the owner's single image transaction while
  * exercising entry, fault, sleep/wake and switch paths repeatedly. */
 for (unsigned round = 0; round < 4; ++round) {
  sum += syscalls();
  sum += faults();
  sum += switches();
  sum += file_faults();
 }
 return sum;
}
static uint64_t block_io(const char *device)
{
 const size_t length = 4096, blocks = 64;
 unsigned char *expected = NULL, *actual = NULL;
 require(posix_memalign((void **)&expected, length, length) == 0, "aligned write buffer");
 require(posix_memalign((void **)&actual, length, length) == 0, "aligned read buffer");
 int fd = open(device, O_RDWR | O_DIRECT | O_CLOEXEC);
 require(fd >= 0, "open dedicated test block device");
 struct stat st; uint64_t size;
 require(fstat(fd, &st) == 0 && S_ISBLK(st.st_mode), "dedicated block device");
 require(ioctl(fd, BLKGETSIZE64, &size) == 0 && size >= length * blocks, "device extent");
 uint64_t sum = 0;
 for (size_t b = 0; b < blocks; ++b) {
  for (size_t i = 0; i < length; ++i) expected[i] = (unsigned char)(b * 37 + i * 13 + 23);
  require(pwrite(fd, expected, length, b * length) == (ssize_t)length, "direct block write");
 }
 require(fsync(fd) == 0, "block flush");
 for (size_t b = 0; b < blocks; ++b) {
  require(pread(fd, actual, length, b * length) == (ssize_t)length, "direct block read");
  for (size_t i = 0; i < length; ++i) {
   require(actual[i] == (unsigned char)(b * 37 + i * 13 + 23), "block data");
   sum += actual[i];
  }
 }
 require(close(fd) == 0, "close block device"); free(expected); free(actual);
 return sum;
}
int main(int argc, char **argv)
{
 if (argc < 2 || argc > 3) return 2;
 uint64_t start = now(), value, elapsed;
 int timed = 0;
 if (!strcmp(argv[1], "syscall-cost")) { value = syscall_cost(&elapsed); timed = 1; }
 else if (!strcmp(argv[1], "fork-syscall-cost")) { value = fork_syscall_cost(&elapsed); timed = 1; }
 else if (!strcmp(argv[1], "file-read") || !strcmp(argv[1], "file-write") ||
          !strcmp(argv[1], "file-stat")) { value = file_cost(argv[1], &elapsed); timed = 1; }
 else if (!strcmp(argv[1], "file-read-pair") && argc == 3) {
  uint64_t disk = 0;
  unsigned short_calls = 0, short_bytes = 0;
  value = file_read_pair(argv[2], &elapsed, &disk, &short_calls, &short_bytes);
  printf("file-read-pair,%u,%llu,%llu,%llu,%u,%u\n", checks,
         (unsigned long long)value, (unsigned long long)elapsed,
         (unsigned long long)disk, short_calls, short_bytes);
  return 0;
 }
 else if (!strcmp(argv[1], "syscall")) value = syscalls();
 else if (!strcmp(argv[1], "file-mask")) value = file_mask();
 else if (!strcmp(argv[1], "page-fault")) value = faults();
 else if (!strcmp(argv[1], "context-switch")) value = switches();
 else if (!strcmp(argv[1], "file-fault")) value = file_faults();
 else if (!strcmp(argv[1], "c-paths")) value = c_paths();
 else if (!strcmp(argv[1], "virtio-blk") && argc == 3) value = block_io(argv[2]);
 else return 2;
 if (!timed) elapsed = now() - start;
 printf("%s,%u,%llu,%llu\n", argv[1], checks,
        (unsigned long long)value, (unsigned long long)elapsed);
 return 0;
}
