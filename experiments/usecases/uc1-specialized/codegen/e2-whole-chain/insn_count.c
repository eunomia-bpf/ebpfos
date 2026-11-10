// SPDX-License-Identifier: GPL-2.0-only
/* Retired instructions of a command's process tree, for hosts without perf(1).
 *
 * no perf binary is installed and the guests expose software events only
 * (host KVM runs with enable_pmu=N), so work is counted here, outside the
 * guest: a KVM guest's instructions retire on the host core inside its own
 * process, and this counter follows every thread through fork and exec.
 * usage: INSN_OUT=path insn-count COMMAND [ARG...]
 */
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

int main(int argc, char **argv)
{
 struct perf_event_attr attr;
 if (argc < 2) return 2;
 memset(&attr, 0, sizeof attr);
 attr.type = PERF_TYPE_HARDWARE;
 attr.size = sizeof attr;
 attr.config = PERF_COUNT_HW_INSTRUCTIONS;
 attr.inherit = 1;
 int fd = syscall(SYS_perf_event_open, &attr, 0, -1, -1, 0);
 const char *out = getenv("INSN_OUT");
 pid_t child = fork();
 if (!child) { execvp(argv[1], argv + 1); _exit(127); }
 int status; waitpid(child, &status, 0);
 long long count = -1;
 if (fd >= 0) {
  if (read(fd, &count, sizeof count) != sizeof count) count = -1;
  close(fd);
 }
 if (out && *out) {
  FILE *file = fopen(out, "w");
  if (file) { fprintf(file, "%lld\n", count); fclose(file); }
 }
 return WIFEXITED(status) ? WEXITSTATUS(status) : 1;
}
