// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <signal.h>

static int waited(pid_t p) {
 int status = 0; pid_t r;
 do { r = waitpid(p, &status, 0); } while (r < 0 && errno == EINTR);
 return r != p || !WIFEXITED(status) || WEXITSTATUS(status);
}
static int files() {
 unsigned char expected[4096], actual[4096];
 for (unsigned i = 0; i < sizeof(expected); ++i) expected[i] = (i * 37 + 11) & 255;
 for (unsigned i = 0; i < 256; ++i) {
  int fd = open("/tmp/scale-file", O_RDWR | O_CREAT | O_TRUNC, 0600);
  struct stat st{};
  if (fd < 0 || write(fd, expected, sizeof(expected)) != sizeof(expected) ||
      fstat(fd, &st) || st.st_size != sizeof(expected) || lseek(fd, 0, SEEK_SET) ||
      read(fd, actual, sizeof(actual)) != sizeof(actual) || memcmp(expected, actual, sizeof(actual)) ||
      fsync(fd) || ftruncate(fd, 17) || fstat(fd, &st) || st.st_size != 17 || close(fd) ||
      rename("/tmp/scale-file", "/tmp/scale-renamed") || unlink("/tmp/scale-renamed")) return 1;
 }
 puts("files 256 4096-byte roundtrips; contents, lengths, rename, unlink checked"); return 0;
}
static int pipes() {
 int fds[2]; if (pipe(fds)) return 1;
 pid_t p = fork(); if (p < 0) return 1;
 if (!p) {
  close(fds[0]); unsigned char b[128];
  for (unsigned i = 0; i < 4096; ++i) {
   memset(b, i & 255, sizeof(b));
   if (write(fds[1], b, sizeof(b)) != sizeof(b)) _exit(2);
  }
  close(fds[1]); _exit(0);
 }
 close(fds[1]); unsigned char b[128]; int errors = 0;
 for (unsigned i = 0; i < 4096; ++i) {
  unsigned got = 0;
  while (got < sizeof(b)) { ssize_t n = read(fds[0], b + got, sizeof(b) - got); if (n < 0 && errno == EINTR) continue; if (n <= 0) { errors = 1; break; } got += n; }
  if (errors) break;
  for (unsigned j = 0; j < sizeof(b); ++j) if (b[j] != (i & 255)) errors = 1;
 }
 if (!errors && read(fds[0], b, 1) != 0) errors = 1;
 close(fds[0]); errors |= waited(p);
 if (!errors) puts("pipes 4096 128-byte messages; contents and EOF checked"); return errors;
}
static int processes() {
 for (unsigned i = 0; i < 128; ++i) {
  pid_t p = fork(); if (p < 0) return 1;
  if (!p) { execl("/bin/busybox", "busybox", "true", (char *)nullptr); _exit(127); }
  if (waited(p)) return 1;
 }
 puts("processes 128 fork/exec/wait sequences; all statuses checked"); return 0;
}
static int memory() {
 long page = sysconf(_SC_PAGESIZE); auto *p = (unsigned char *)mmap(nullptr, 3 * page, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
 if (p == MAP_FAILED) return 1;
 p[0] = 17; p[page] = 29; p[2 * page] = 43;
 for (unsigned i = 0; i < 1024; ++i)
  if (mprotect(p + page, page, PROT_READ) || p[page] != 29 ||
      mprotect(p + page, page, PROT_READ | PROT_WRITE) || p[0] != 17 || p[2 * page] != 43) return 1;
 if (munmap(p, 3 * page)) return 1;
 puts("memory 2048 protection calls; three page sentinels checked"); return 0;
}
static int syscalls() {
 for (unsigned i = 0; i < 256; ++i) {
  uid_t a, b, c; gid_t x, y, z;
  if (getresuid(&a, &b, &c) || getresgid(&x, &y, &z) ||
      a != getuid() || b != geteuid() || x != getgid() || y != getegid() ||
      setuid(a) || setgid(x) || setreuid(a, b) || setregid(x, y) ||
      setresuid(a, b, c) || setresgid(x, y, z) ||
      syscall(SYS_setfsuid, -1) != b || syscall(SYS_setfsgid, -1) != y ||
      syscall(SYS_tgkill, getpid(), syscall(SYS_gettid), 0) ||
      syscall(SYS_tkill, syscall(SYS_gettid), 0) || sched_yield()) return 1;
  struct rusage ru{}; unsigned cpu = 0;
  if (getrusage(RUSAGE_SELF, &ru) || syscall(SYS_getcpu, &cpu, nullptr, nullptr) || cpu >= 4) return 1;
  errno = 0; if (syscall(SYS_fallocate, -1, 0, 0LL, 4096LL) != -1 || errno != EBADF) return 1;
  errno = 0; if (syscall(SYS_readahead, -1, 0LL, 4096) != -1 || errno != EBADF) return 1;
 }
 puts("syscalls 256 credential, signal-zero, CPU and error-path sets; results checked"); return 0;
}
int main(int argc, char **argv) {
 if (argc != 2) return 2;
 if (!strcmp(argv[1], "files")) return files();
 if (!strcmp(argv[1], "pipes")) return pipes();
 if (!strcmp(argv[1], "processes")) return processes();
 if (!strcmp(argv[1], "memory")) return memory();
 if (!strcmp(argv[1], "syscalls")) return syscalls();
 return 2;
}
