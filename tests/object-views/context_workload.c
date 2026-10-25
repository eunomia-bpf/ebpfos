// SPDX-License-Identifier: GPL-2.0-only
#include <fcntl.h>
#include <errno.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "commands.h"
#include "runtime/link/include/object_selection.h"
int main(int argc, char **argv)
{
 if (argc == 3 && !strcmp(argv[1], "unload")) {
  for (unsigned attempt = 0; attempt < 5000; ++attempt) {
   int rc = syscall(SYS_delete_module, argv[2], O_NONBLOCK), error = rc ? -errno : 0;
   if (!error) {printf("module,attempts,error\n%s,%u,0\n", argv[2], attempt + 1);return 0;}
   if (error != -EWOULDBLOCK) return 8;
   usleep(1000);
  }
  return 9;
 }
 if (argc != 2) return 2;
 unsigned private = strtoul(argv[1], NULL, 10);
 int held = open("/dev/zero", O_RDONLY), observer = open("/dev/rt_object", O_RDONLY);
 if (held < 0 || observer < 0) return 3;
 puts("phase,sample,held_fd,calls,caller_pid,worker_pid,worker_kernel,interrupt_hard,worker_private,interrupt_private,user_held,user_fresh,worker_held,worker_fresh,interrupt_held,interrupt_fresh,errors");
 for (unsigned sample = 0; sample < 32; ++sample) {
  if (sample == 1 && rt_object_view_select("/manager.o", -1)) return 4;
  int fresh = open("/dev/zero", O_RDONLY);if (fresh < 0) return 5;
  long user_held = lseek(held, 0, SEEK_SET), user_fresh = lseek(fresh, 0, SEEK_SET);
  close(fresh);
  struct rt_object_context call = { .descriptor = held, .calls = 32 };
  if (ioctl(observer, RT_OBJECT_CONTEXT, &call)) return 6;
  unsigned errors = call.errors + (call.worker_kernel != 1) + (call.interrupt_hard != 1) + (call.worker_pid == call.caller_pid)
   + (call.caller_pid != (unsigned)getpid()) + (user_held != 0) + (user_fresh != 0)
   + (call.worker_held != 0) + (call.interrupt_held != 0) + (call.worker_fresh != 0) + (call.interrupt_fresh != 0)
   + (call.worker_private != private) + (call.interrupt_private != private);
  printf("%s,%u,%d,%u,%u,%u,%u,%u,%u,%u,%ld,%ld,%lld,%lld,%lld,%lld,%u\n", sample ? "cleared" : "selected", sample, held, call.calls,
   call.caller_pid, call.worker_pid, call.worker_kernel, call.interrupt_hard, call.worker_private, call.interrupt_private, user_held, user_fresh,
   (long long)call.worker_held, (long long)call.worker_fresh, (long long)call.interrupt_held, (long long)call.interrupt_fresh, errors);
  if (errors) return 7;
 }
 close(observer);close(held);return 0;
}
