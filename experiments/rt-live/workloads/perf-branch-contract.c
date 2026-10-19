// SPDX-License-Identifier: GPL-2.0-only
// Exercise the normal perf-event ABI, including unsupported branch filters.
#include <errno.h>
#include <linux/perf_event.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>

int main(void)
{
 unsigned accepted = 0;
 for (unsigned event = 0; event < 2; ++event)
  for (unsigned test = 0; test < 24; ++test) {
   struct perf_event_attr attr = {0};
   attr.type = PERF_TYPE_HARDWARE;
   attr.size = sizeof(attr);
   attr.config = event ? PERF_COUNT_HW_INSTRUCTIONS : PERF_COUNT_HW_CPU_CYCLES;
   attr.disabled = 1;
   attr.exclude_kernel = 1;
   attr.exclude_hv = 1;
   attr.sample_period = 1000000;
   attr.sample_type = PERF_SAMPLE_BRANCH_STACK;
   attr.branch_sample_type = test < 20 ? (1ULL << test) :
       test == 20 ? PERF_SAMPLE_BRANCH_USER | PERF_SAMPLE_BRANCH_ANY :
       test == 21 ? PERF_SAMPLE_BRANCH_USER | PERF_SAMPLE_BRANCH_ANY_CALL :
       test == 22 ? PERF_SAMPLE_BRANCH_USER | PERF_SAMPLE_BRANCH_ANY_RETURN :
       (1ULL << 20) - 1;
   int fd = syscall(SYS_perf_event_open, &attr, 0, -1, -1, PERF_FLAG_FD_CLOEXEC);
   int error = fd < 0 ? errno : 0;
   int reset = 0;
   if (fd >= 0) {
    ++accepted;
    if (ioctl(fd, PERF_EVENT_IOC_RESET, 0)) reset = errno;
    close(fd);
   }
   printf("perf-branch,%u,%u,%d,%d\n", event, test, error, reset);
  }
 printf("perf-branch-total,48,%u\n", accepted);
 return 0;
}
