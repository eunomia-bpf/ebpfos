// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
/* Load actual objects; execute only the explicitly requested fixture objects. */
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <sched.h>

int main(int argc, char **argv)
{
 int execute = 0, component = 1, first = 1;
 unsigned iterations = 256;
 int cpu = -1;
 while (first < argc && argv[first][0] == '-') {
  if (!strcmp(argv[first], "--execute")) execute = 1;
  else if (!strcmp(argv[first], "--plain")) component = 0;
  else if (!strcmp(argv[first], "--iterations") && first + 1 < argc)
   iterations = strtoul(argv[++first], NULL, 10);
  else if (!strcmp(argv[first], "--cpu") && first + 1 < argc)
   cpu = strtol(argv[++first], NULL, 10);
  else return 2;
  first++;
 }
 if (first == argc) return 2;
 if (cpu >= 0) {
  cpu_set_t affinity;
  CPU_ZERO(&affinity);CPU_SET(cpu, &affinity);
  if (sched_setaffinity(0, sizeof(affinity), &affinity)) return 8;
 }
 puts("object,loaded,error,runs");
 for (int i = first; i < argc; i++) {
  char path[128];
  char *log = calloc(1, 16 << 20);
  if (!log) return 3;
  struct bpf_object_open_opts opts = {
   .sz = sizeof(opts), .kernel_log_buf = log,
   .kernel_log_size = 16 << 20, .kernel_log_level = 2,
  };
  struct bpf_object *obj = bpf_object__open_file(argv[i], &opts);
  int rc = libbpf_get_error(obj);
  struct bpf_program *program = NULL;
  unsigned runs = 0;
  if (!rc) {
   bpf_object__for_each_program(program, obj)
    if (component)
     bpf_program__set_flags(program, bpf_program__flags(program) | BPF_F_EBPFOS_COMPONENT);
   rc = bpf_object__load(obj);
   program = bpf_object__next_program(obj, NULL);
  }
  if (!rc && execute) {
   struct bpf_map *map;
   int state = -1;
   bpf_object__for_each_map(map, obj)
    if (bpf_map__value_size(map) == sizeof(uint64_t) && strstr(bpf_map__name(map), ".bss"))
     state = bpf_map__fd(map);
   snprintf(path, sizeof(path), "/output/run-%d.csv", i - first);
   FILE *values = fopen(path, "w");
   if (!values) return 4;
   fputs("input,result\n", values);
   for (unsigned n = 0; n < iterations; n++) {
    uint64_t input = n * UINT64_C(0x9e3779b97f4a7c15) ^ ((uint64_t)n << 47);
    unsigned key = 0;
    if (state >= 0 && bpf_map_update_elem(state, &key, &input, BPF_ANY)) return 5;
    struct bpf_test_run_opts run = { .sz = sizeof(run) };
    if (bpf_prog_test_run_opts(bpf_program__fd(program), &run)) return 6;
    fprintf(values, "%llu,%u\n", (unsigned long long)input, run.retval);
    runs++;
   }
   fclose(values);
  }
  printf("%s,%d,%d,%u\n", argv[i], rc == 0, rc, runs);
  fflush(stdout);
  snprintf(path, sizeof(path), "/output/control-%d.verifier", i - first);
  FILE *file = fopen(path, "w");
  if (!file) return 7;
  fputs(log, file);
  fclose(file);
  if (!libbpf_get_error(obj)) bpf_object__close(obj);
  free(log);
 }
 return 0;
}
