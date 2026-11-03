// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

struct feature_words {
  unsigned int words[24];
  int status;
};

int main(int argc, char **argv)
{
  struct bpf_object *object;
  struct bpf_program *program;
  struct bpf_link *link;
  struct bpf_map *map;
  struct bpf_map *address_map;
  struct feature_words words = {};
  unsigned int key = 0;
  unsigned long long address = 0, candidate;
  char type, symbol[256];
  FILE *symbols;
  int error = 1;

  if (argc != 2)
    return 2;
  object = bpf_object__open_file(argv[1], NULL);
  if (!object || libbpf_get_error(object)) {
    fprintf(stderr, "open BPF object failed\n");
    return 1;
  }
  if (bpf_object__load(object)) {
    fprintf(stderr, "load BPF object failed\n");
    goto close;
  }
  program = bpf_object__find_program_by_name(object, "capture_features");
  map = bpf_object__find_map_by_name(object, "feature_map");
  address_map = bpf_object__find_map_by_name(object, "address_map");
  if (!program || !map || !address_map)
    goto close;
  symbols = fopen("/proc/kallsyms", "r");
  if (!symbols)
    goto close;
  while (fscanf(symbols, "%llx %c %255s", &candidate, &type, symbol) == 3)
    if (!strcmp(symbol, "boot_cpu_data")) {
      address = candidate;
      break;
    }
  fclose(symbols);
  if (!address) {
    fprintf(stderr, "boot_cpu_data address unavailable\n");
    goto close;
  }
  if (bpf_map_update_elem(bpf_map__fd(address_map), &key, &address, BPF_ANY))
    goto close;
  words.status = -999;
  if (bpf_map_update_elem(bpf_map__fd(map), &key, &words, BPF_ANY))
    goto close;
  link = bpf_program__attach_raw_tracepoint(program, "sched_switch");
  if (!link || libbpf_get_error(link)) {
    fprintf(stderr, "attach raw tracepoint failed\n");
    goto close;
  }
  /* Scheduling is present with TRACEPOINTS; syscall tracing is optional. */
  usleep(1000);
  if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &words)) {
    fprintf(stderr, "read feature map failed\n");
    goto detach;
  }
  if (words.status) {
    fprintf(stderr, "read guest capabilities failed: %d\n", words.status);
    goto detach;
  }
  for (unsigned int i = 0; i < 24; ++i)
    printf("FEATURE_WORD %u %08x\n", i, words.words[i]);
  error = 0;
detach:
  bpf_link__destroy(link);
close:
  bpf_object__close(object);
  return error;
}
