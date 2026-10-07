// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
struct request { unsigned int function, seed; unsigned long long state[40]; };
static char log_buffer[4 * 1024 * 1024];
int main(int argc, char **argv) {
  const char *entry = argc >= 4 ? argv[1] : "list_closure_driver";
  unsigned int cases[2] = {256, 512};
  if (argc != 1 && argc != 4 && argc != 5) return 2;
  int state = argc == 5 && !strcmp(argv[4], "--state");
  if (argc == 5 && !state) return 2;
  if (argc >= 4) {
    cases[0] = strtoul(argv[2], NULL, 10);
    cases[1] = strtoul(argv[3], NULL, 10);
  }
  // Keep the BTF loader's own diagnostic buffer: sharing it with program
  // loading overwrites the BTF failure before it can be reported.
  LIBBPF_OPTS(bpf_object_open_opts, options, .kernel_log_level = 1);
  struct bpf_object *object = bpf_object__open_file("/closure.o", &options);
  if (!object || libbpf_get_error(object)) return 1;
  struct bpf_program *program;
  bpf_object__for_each_program(program, object)
    bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer));
  int status = bpf_object__load(object);
  FILE *log = fopen("/verifier.log", "w");
  if (log) { fputs(log_buffer, log); fclose(log); }
  // Init transports this exact stock log compressed over serial. Dumping
  // megabytes of verifier state directly can exhaust the guest deadline.
  printf("VERIFIER_SAVED bytes=%zu\n", strlen(log_buffer));
  if (status) { printf("CLOSURE_REJECT status=%d errno=%d\n", status, errno); return 1; }
  program = bpf_object__find_program_by_name(object, entry);
  if (!program) return 1;
  int fd = bpf_program__fd(program);
  struct bpf_prog_info info = {};
  unsigned int size = sizeof(info);
  if (bpf_obj_get_info_by_fd(fd, &info, &size)) return 1;
  // libbpf can discard rejected optional BTF and still load the bytecode.
  // That observed failure cannot count as a typed source-closure proof.
  if (!info.btf_id || !info.nr_func_info) {
    fprintf(stderr, "CLOSURE_MISSING_BTF btf_id=%u function_records=%u\n",
            info.btf_id, info.nr_func_info);
    bpf_object__close(object);
    return 1;
  }
  printf("CLOSURE_ADMITTED jited_len=%u subprograms=%u\n",
    info.jited_prog_len, info.nr_jited_func_lens);
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < cases[function]; ++seed) {
      struct request request = {.function = function, .seed = seed};
      LIBBPF_OPTS(bpf_test_run_opts, run,
        .ctx_in = &request, .ctx_size_in = state ? sizeof(request) : 8);
      int error = bpf_prog_test_run_opts(fd, &run);
      if (error) { printf("CLOSURE_RUN_ERROR function=%u seed=%u status=%d errno=%d\n",
        function, seed, error, errno); return 1; }
      printf("CASE %u %u %u\n", function, seed, run.retval);
      if (state) {
        printf("STATE %u %u", function, seed);
        for (unsigned int word = 0; word < 40; ++word)
          printf(" %016llx", request.state[word]);
        putchar('\n');
      }
    }
  bpf_object__close(object);
  printf("CLOSURE_EXECUTED functions=%u cases=%u\n",
    (cases[0] != 0) + (cases[1] != 0), cases[0] + cases[1]);
  return 0;
}
