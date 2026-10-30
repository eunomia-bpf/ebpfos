// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <dlfcn.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

int main(int argc, char **argv)
{
  cpu_set_t allowed, one;
  if (argc != 2 || sched_getaffinity(0, sizeof(allowed), &allowed)) return 2;
  void *handle = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
  if (!handle) { fprintf(stderr, "%s\n", dlerror()); return 3; }
  long (*getcpu)(unsigned *, unsigned *, void *) = dlsym(handle, "__vdso_getcpu");
  Dl_info info;
  if (!getcpu || !dladdr(getcpu, &info) || strcmp(info.dli_fname, argv[1])) return 4;
  puts("cpu,checks,matched");
  for (unsigned cpu = 0; cpu < CPU_SETSIZE; cpu++) {
    if (!CPU_ISSET(cpu, &allowed)) continue;
    CPU_ZERO(&one); CPU_SET(cpu, &one);
    if (sched_setaffinity(0, sizeof(one), &one)) return 5;
    for (unsigned n = 0; n < 128; n++) {
      unsigned actual_cpu, actual_node, expected_cpu, expected_node;
      if (getcpu(&actual_cpu, &actual_node, NULL) ||
          syscall(SYS_getcpu, &expected_cpu, &expected_node, NULL) ||
          actual_cpu != expected_cpu || actual_node != expected_node) return 6;
    }
    printf("%u,128,1\n", cpu);
  }
  dlclose(handle);
  return 0;
}
