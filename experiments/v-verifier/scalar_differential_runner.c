// SPDX-License-Identifier: GPL-2.0-only
// Common scalar inputs for native Linux and BPF. No source function algorithm.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifndef NATIVE_ORACLE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#else
extern int __v_scalar_driver(void *);
#endif
struct input { uint64_t argument[5], result; };
static uint64_t edge(unsigned n) {
  // Retain the original small/width-boundary corpus and exercise intermediate
  // magnitudes, including adjacent values around each power of two.
  if (n >= 64) {
    unsigned step = n - 64;
    uint64_t power = UINT64_C(1) << (10 + step / 3);
    return power + step % 3 - 1;
  }
  static const uint64_t special[32] = {
    32, 63, 64, 65, 126, 127, 128, 129, 255, 256, 257, 512,
    1023, 32767, 32768, 65535, 65536, 65537, 0x7fffffff, 0x80000000,
    0xffffffff, 0xfffffffe, 0xfffffffd, 0xfffffffc, 0xfffffffb,
    0xfffffffa, 0xfffffff9, 0xfffffff8, 0x100000000, UINT64_MAX,
    0x7fffffffffffffff, 0x8000000000000000
  };
  return n < 32 ? n : special[(n - 32) & 31];
}
int main(int argc, char **argv) {
  if (argc != 5 && argc != 6) return 2;
  unsigned count = strtoul(argv[1], NULL, 0);
  uint64_t first_min = strtoull(argv[2], NULL, 0), first_max = strtoull(argv[3], NULL, 0);
  uint64_t seed_stride = argc == 6 ? strtoull(argv[5], NULL, 0) : 1;
  if (!count || !seed_stride || first_min > first_max || first_max - first_min == UINT64_MAX) return 2;
#ifndef NATIVE_ORACLE
  // Record-heavy global checks exceeded the old diagnostic buffer. This
  // stores the stock log; it changes no verifier analysis or budget.
#ifndef V_VERIFIER_LOG_MIB
#define V_VERIFIER_LOG_MIB 32
#endif
  static char log_buffer[V_VERIFIER_LOG_MIB * 1024 * 1024];
  // Level 1 discards earlier successful subprogram checks. Retain each named
  // global verdict when a representative object contains several exports.
  LIBBPF_OPTS(bpf_object_open_opts, options, .kernel_log_level = 2);
  struct bpf_object *object = bpf_object__open_file("/program.o", &options);
  if (!object || libbpf_get_error(object)) return 1;
  struct bpf_program *program = bpf_object__find_program_by_name(object, "__v_scalar_driver");
  if (!program) return 1;
  bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer));
  int error = bpf_object__load(object);
  FILE *log = fopen("/verifier.log", "w");
  if (log) { fputs(log_buffer, log); fclose(log); }
  if (error) { printf("REJECT rc=%d errno=%d\n", error, errno); return 1; }
  int fd = bpf_program__fd(program);
  struct bpf_prog_info info = {}; unsigned size = sizeof(info);
  if (bpf_obj_get_info_by_fd(fd, &info, &size)) return 1;
  unsigned globals = 0;
  const struct btf *btf = bpf_object__btf(object);
  for (unsigned id = 1; id < btf__type_cnt(btf); ++id) {
    const struct btf_type *type = btf__type_by_id(btf, id);
    if (btf_is_func(type) && btf_vlen(type) == BTF_FUNC_GLOBAL) ++globals;
  }
  printf("ADMITTED btf=%u functions=%u globals=%u instructions=%u\n",
         info.btf_id, info.nr_func_info, globals, info.xlated_prog_len / 8);
  // Catch both disappearing measurement calls and libbpf's observed
  // hidden-export-to-static conversion, rather than crediting their load.
  if (!info.btf_id || info.nr_func_info < 2 || globals < 2) return 1;
  char root_success[256];
  int length = snprintf(root_success, sizeof(root_success),
      "('%s') is safe for any args that match its prototype", argv[4]);
  if (length < 0 || length >= sizeof(root_success) || !strstr(log_buffer, root_success)) {
    printf("MISSING_GLOBAL_ROOT %s\n", argv[4]); return 1;
  }
#endif
  for (unsigned seed = 0; seed < count; ++seed) {
    struct input input = {};
    // A stride scatters a bounded sample across both mixed-radix inputs.
    // Sequential seeds can hold the second input fixed for a wide first range.
    uint64_t sample = (uint64_t)seed * seed_stride;
    input.argument[0] = first_min + sample % (first_max - first_min + 1);
    input.argument[1] = edge((sample / (first_max - first_min + 1)) & 127);
    for (unsigned arg = 2; arg < 5; ++arg) input.argument[arg] = edge((sample + 13 * arg) & 127);
#ifdef NATIVE_ORACLE
    if (__v_scalar_driver(&input)) return 1;
#else
    LIBBPF_OPTS(bpf_test_run_opts, run, .ctx_in = &input, .ctx_size_in = sizeof(input));
    int error = bpf_prog_test_run_opts(fd, &run);
    if (error) { printf("RUN_ERROR seed=%u rc=%d errno=%d\n", seed, error, errno); return 1; }
#endif
    printf("CASE %u", seed);
    for (unsigned arg = 0; arg < 5; ++arg) printf(" %016llx", (unsigned long long)input.argument[arg]);
    printf(" %016llx\n", (unsigned long long)input.result);
  }
#ifndef NATIVE_ORACLE
  bpf_object__close(object);
#endif
  puts("COMPLETE"); return 0;
}
