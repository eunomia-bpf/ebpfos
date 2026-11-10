// SPDX-License-Identifier: GPL-2.0-only
// A SIGPROF sampling profiler for one process, loaded with LD_PRELOAD where
// perf is unavailable. PROFILE_OUT=file enables it; every millisecond of CPU
// time records one backtrace, and exit writes each sample as module+offset
// frames, innermost first. profile.py symbolizes and aggregates the file.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <elf.h>
#include <limits.h>
#include <unistd.h>
#include <execinfo.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>

#define DEPTH 128
#define LIMIT 40000
static void *frames[LIMIT][DEPTH];
static int depths[LIMIT];
static volatile int count;

static void tick(int signal) {
  (void)signal;
  int n = count;
  if (n >= LIMIT) return;
  depths[n] = backtrace(frames[n], DEPTH);
  count = n + 1;
}

// LLVM unloads pass plugins at shutdown, before atexit handlers run; keep
// them mapped so their frames still resolve.
int dlclose(void *handle) {
  (void)handle;
  return 0;
}

static void finish(void) {
  const char *path = getenv("PROFILE_OUT");
  struct itimerval off;
  memset(&off, 0, sizeof off);
  setitimer(ITIMER_PROF, &off, NULL);
  FILE *out = path ? fopen(path, "w") : NULL;
  if (!out) return;
  char program[PATH_MAX];
  ssize_t length = readlink("/proc/self/exe", program, sizeof program - 1);
  program[length > 0 ? length : 0] = 0;
  for (int i = 0; i < count; ++i) {
    for (int j = 0; j < depths[i]; ++j) {
      Dl_info info;
      if (dladdr(frames[i][j], &info) && info.dli_fname && info.dli_fbase) {
        // The main program has no path in dladdr; a non-PIE one keeps
        // absolute addresses.
        const char *module = strchr(info.dli_fname, '/') ? info.dli_fname : program;
        int fixed = ((Elf64_Ehdr *)info.dli_fbase)->e_type == ET_EXEC;
        fprintf(out, "%s+%lx ", module, (unsigned long)((char *)frames[i][j] -
                (fixed ? (char *)0 : (char *)info.dli_fbase)));
      }
      else
        fprintf(out, "?+%lx ", (unsigned long)frames[i][j]);
    }
    fputc('\n', out);
  }
  fclose(out);
}

__attribute__((constructor)) static void start(void) {
  if (!getenv("PROFILE_OUT")) return;
  void *prime[4];
  backtrace(prime, 4);  // loads the unwinder outside the signal handler
  struct sigaction action;
  memset(&action, 0, sizeof action);
  action.sa_handler = tick;
  action.sa_flags = SA_RESTART;
  sigaction(SIGPROF, &action, NULL);
  atexit(finish);
  struct itimerval every;
  every.it_interval.tv_sec = 0;
  every.it_interval.tv_usec = 1000;
  every.it_value = every.it_interval;
  setitimer(ITIMER_PROF, &every, NULL);
}
