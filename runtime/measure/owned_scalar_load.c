// SPDX-License-Identifier: GPL-2.0-only
// Record independent load verdicts; optionally execute accepted test objects.
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

int main(int argc, char **argv)
{
 if (argc < 2) return 2;
 int execute = !strcmp(argv[1], "--execute");
 printf("case,loaded,error,elapsed_ns%s\n", execute ? ",run_error,return_value" : "");
 for (int i = 1 + execute; i < argc; ++i) {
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
  printf("%s,%d,%d,%lld", argv[i], rc == 0, rc, elapsed);
  if (execute) {
   struct bpf_test_run_opts run = { .sz = sizeof(run) };
   int run_error = -1;

   if (!rc) {
    struct bpf_program *program = bpf_object__next_program(obj, NULL);
    run_error = bpf_prog_test_run_opts(bpf_program__fd(program), &run);
   }
   printf(",%d,%u", run_error, run.retval);
  }
  putchar('\n');
  fflush(stdout);
  snprintf(output, sizeof(output), "/output/control-%d.verifier", i - 1 - execute);
  FILE *file = fopen(output, "w");
  if (!file) return 2;
  fputs(log, file);
  fclose(file);
  if (!libbpf_get_error(obj)) bpf_object__close(obj);
  free(log);
 }
 return 0;
}
