// SPDX-License-Identifier: GPL-2.0-only
// Record independent load verdicts and raw verifier output. No program executes.
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

int main(int argc, char **argv)
{
 if (argc < 2) return 2;
 printf("case,loaded,error,elapsed_ns\n");
 for (int i = 1; i < argc; ++i) {
  char output[128];
  char *log = calloc(1, 8 << 20);
  if (!log) return 2;
  struct bpf_object_open_opts opts = {
   .sz = sizeof(opts), .kernel_log_buf = log,
   .kernel_log_size = 8 << 20, .kernel_log_level = 2,
  };
  struct timespec before, after;
  clock_gettime(CLOCK_MONOTONIC, &before);
  struct bpf_object *obj = bpf_object__open_file(argv[i], &opts);
  int rc = libbpf_get_error(obj);
  if (!rc) rc = bpf_object__load(obj);
  clock_gettime(CLOCK_MONOTONIC, &after);
  long long elapsed = (after.tv_sec-before.tv_sec)*1000000000LL + after.tv_nsec-before.tv_nsec;
  printf("%s,%d,%d,%lld\n", argv[i], rc == 0, rc, elapsed);
  fflush(stdout);
  snprintf(output, sizeof(output), "/output/control-%d.verifier", i - 1);
  FILE *file = fopen(output, "w");
  if (!file) return 2;
  fputs(log, file);
  fclose(file);
  if (!libbpf_get_error(obj)) bpf_object__close(obj);
  free(log);
 }
 return 0;
}
