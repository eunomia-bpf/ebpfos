// SPDX-License-Identifier: GPL-2.0-only
// Stock admission of one real source body, then private-object execution.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
static int load(const char *path, bool expected, bool execute) {
  std::vector<char> log(8 << 20);
  LIBBPF_OPTS(bpf_object_open_opts, options,
      .kernel_log_buf = log.data(), .kernel_log_size = log.size(),
      .kernel_log_level = 2);
  auto *object = bpf_object__open_file(path, &options);
  int rc = libbpf_get_error(object);
  if (!rc) rc = bpf_object__load(object);
  std::ofstream(std::string(path) + ".verifier.log") << log.data();
  printf("COPY_LOAD file=%s admitted=%d rc=%d errno=%d\n", path, !rc, rc, rc ? errno : 0);
  int errors = (!rc != expected);
  if (!rc && bpf_object__btf_fd(object) < 0) ++errors;
  if (!rc && execute) {
    bpf_map *map = nullptr, *candidate;
    bpf_object__for_each_map(candidate, object)
      if (bpf_map__value_size(candidate) == 144) {
        if (map) ++errors;
        map = candidate;
      }
    auto *normal = bpf_object__find_program_by_name(object, "__wk_load_test");
    auto *null = bpf_object__find_program_by_name(object, "__copy_null_test");
    if (!map || !normal || !null) ++errors;
    else {
      unsigned key = 0;
      for (unsigned mode = 0; mode != 2; ++mode)
        for (unsigned n = 0; n != 256; ++n) {
          // WK's actual caller contains two aligned 72-byte private objects.
          unsigned char before[144], after[144];
          memset(before, 0xa5, 72);
          for (unsigned i = 0; i != 72; ++i) before[72+i] = (n * 37 + i * 13) & 255;
          if (bpf_map_update_elem(bpf_map__fd(map), &key, before, BPF_ANY)) { ++errors; break; }
          LIBBPF_OPTS(bpf_test_run_opts, run);
          rc = bpf_prog_test_run_opts(bpf_program__fd(mode ? null : normal), &run);
          if (rc || run.retval || bpf_map_lookup_elem(bpf_map__fd(map), &key, after)) {
            printf("COPY_RUN_ERROR mode=%u input=%u rc=%d errno=%d\n", mode, n, rc, errno);
            ++errors; break;
          }
          if (memcmp(before+72, after+72, 72)) ++errors;
          printf("COPY mode=%u input=%u output=", mode, n);
          for (unsigned i = 0; i != 72; ++i) printf("%02x", after[i]);
          putchar('\n');
        }
    }
  }
  if (!libbpf_get_error(object)) bpf_object__close(object);
  return errors;
}
int main(int argc, char **argv) {
  if (argc != 4 && argc != 5) return 2;
  int errors = load(argv[1], false, false);
  errors += load(argv[2], true, false);
  errors += load(argv[3], true, argc == 4);
  printf("COPY_DONE errors=%d\n", errors);
  return !!errors;
}
