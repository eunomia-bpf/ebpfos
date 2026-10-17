// SPDX-License-Identifier: GPL-2.0-only
/* Ordinary userspace scheduling work, shared by native and compiled guests.
 * No source-function addresses, BPF handles or test entry points are used. */
#define _GNU_SOURCE
#include <errno.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static int interval_checked(int positive)
{
 struct timespec interval;
 if (sched_rr_get_interval(0, &interval) || interval.tv_sec < 0 ||
     interval.tv_nsec < 0 || interval.tv_nsec >= 1000000000L) return 1;
 return positive && !interval.tv_sec && !interval.tv_nsec;
}

static int yields_checked(unsigned count)
{
 for (unsigned i = 0; i < count; ++i)
  if (sched_yield()) return 1;
 return 0;
}

int main(void)
{
 long cpus = sysconf(_SC_NPROCESSORS_ONLN);
 if (cpus <= 0 || cpus > CPU_SETSIZE) return 1;
 cpu_set_t mask;
 CPU_ZERO(&mask);
 for (long cpu = 0; cpu < cpus; ++cpu) CPU_SET(cpu, &mask);
 if (sched_setaffinity(0, sizeof(mask), &mask) || interval_checked(0) ||
     yields_checked(128)) return 1;
 unsigned count = 2 * cpus, created = 0;
 pid_t *children = calloc(count, sizeof(*children));
 int release[2], ready[2];
 if (!children || pipe(release) || pipe(ready)) { free(children); return 1; }
 for (; created < count; ++created) {
  pid_t child = fork();
  if (child < 0) break;
  if (!child) {
   close(release[1]);
   close(ready[0]);
   struct sched_param policy = { .sched_priority = 1 };
   if (sched_setscheduler(0, SCHED_RR, &policy) ||
       sched_getscheduler(0) != SCHED_RR || interval_checked(1)) _exit(2);
   char token;
   ssize_t received;
   if (write(ready[1], "r", 1) != 1) _exit(3);
   close(ready[1]);
   do { received = read(release[0], &token, 1); } while (received < 0 && errno == EINTR);
   close(release[0]);
   if (received != 1) _exit(3);
   if (yields_checked(32)) _exit(5);
   volatile uint64_t sum = 0;
   for (uint64_t value = 0; value < 2000000; ++value) sum += value;
   _exit(sum == UINT64_C(1999999000000) ? 0 : 4);
  }
  children[created] = child;
 }
 close(release[0]);
 close(ready[1]);
 int errors = created != count;
 if (!errors) {
  unsigned arrived = 0;
  char tokens[2 * CPU_SETSIZE] = {0};
  while (arrived < count) {
   ssize_t received = read(ready[0], tokens, count - arrived);
   if (received < 0 && errno == EINTR) continue;
   if (received <= 0) { errors = 1; break; }
   arrived += received;
  }
  ssize_t sent;
  if (!errors) {
   do { sent = write(release[1], tokens, count); } while (sent < 0 && errno == EINTR);
   if (sent != count) errors = 1;
  }
 }
 close(ready[0]);
 close(release[1]);
 if (errors) for (unsigned i = 0; i < created; ++i) kill(children[i], SIGTERM);
 for (unsigned i = 0; i < created; ++i) {
  int status;
  pid_t result;
  do { result = waitpid(children[i], &status, 0); } while (result < 0 && errno == EINTR);
  errors += result != children[i] || !WIFEXITED(status) || WEXITSTATUS(status);
 }
 free(children);
 if (!errors) {
  printf("sched-workers %u rr checksum-ok\n", count);
  printf("sched-intervals %u checked\n", count + 1);
  printf("sched-yields %u checked\n", 128 + 32 * count);
 }
 return errors ? 1 : 0;
}
