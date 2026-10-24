// SPDX-License-Identifier: GPL-2.0-only
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "commands.h"

static int held_file;
static long held_result;
static void *held_call(void *unused)
{
 (void)unused;
 held_result = ioctl(held_file, RT_OBJECT_HOLD, 0);
 return NULL;
}

int main(int argc, char **argv)
{
 if (argc != 2) return 2;
 int fd = open("/dev/rt_object", O_RDONLY);
 if (fd < 0) return 3;
 if (!strcmp(argv[1], "fault")) {
  errno = 0;
  long result = ioctl(fd, RT_OBJECT_FAULT, 0);
  int error = errno;
  printf("result,errno\n%ld,%d\n", result, error);
  close(fd);
  /* Report the explicit device fault to the controller's trial policy. */
  return result == -1 && error == EFAULT ? 1 : 4;
 }
 if (!strcmp(argv[1], "release")) {
  int result = ioctl(fd, RT_OBJECT_RELEASE, 0);
  close(fd);
  return result != 0;
 }
 int hold = !strcmp(argv[1], "hold");
 long expected = hold ? 7 : strtol(argv[1], NULL, 10);
 unsigned errors = lseek(fd, 0, SEEK_SET) != expected || fsync(fd) != expected;
 pthread_t thread;
 if (hold) {
  /* The file, rather than a selected task, must be the remaining code owner. */
  if (ioctl(fd, RT_OBJECT_CLEAR_TASK, 0)) return 5;
  held_file = fd;
  if (pthread_create(&thread, NULL, held_call, NULL)) return 6;
  unsigned attempt;
  for (attempt = 0; attempt < 5000 && ioctl(fd, RT_OBJECT_ENTERED, 0) != 1; ++attempt) usleep(1000);
  if (attempt == 5000) return 7;
  const char *ready = getenv("RT_WORKLOAD_READY_FD");
  if (!ready) return 8;
  int channel = atoi(ready);
  int64_t pid = getpid();
  if (write(channel, &pid, sizeof(pid)) != sizeof(pid)) return 9;
  close(channel);
  if (pthread_join(thread, NULL)) return 10;
  errors += held_result != 7;
  expected = 0;
 }
 unsigned calls;
 for (calls = 0; calls < 65536; ++calls) {
  errors += lseek(fd, 0, SEEK_SET) != expected;
  errors += fsync(fd) != expected;
 }
 close(fd);
 printf("version,calls,saved_callback,errors\n%ld,%u,%ld,%u\n",
        expected, calls * 2, hold ? held_result : -1L, errors);
 return errors != 0;
}
