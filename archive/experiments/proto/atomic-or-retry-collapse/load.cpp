// SPDX-License-Identifier: GPL-2.0-only
// Measurement loader: libbpf and the guest's unmodified BPF_PROG_LOAD path.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  // Only diagnostic storage changes. Bytecode, verifier and budgets are fixed.
  std::vector<char> buffer(256 * 1024 * 1024);
  LIBBPF_OPTS(bpf_object_open_opts, opts,
      // Stock level 1 resets earlier successful subprogram diagnostics.
      // Level 2 retains each named check for per-function attribution.
      // This changes diagnostics only; the verifier and its limits are intact.
      .kernel_log_buf = buffer.data(), .kernel_log_size = buffer.size(), .kernel_log_level = 2);
  bpf_object *object = bpf_object__open_file(argv[1], &opts);
  int rc = libbpf_get_error(object), saved = errno;
  const char *stage = "open";
  unsigned count = 0, globals = 0;
  if (!rc && object) {
    stage = "load"; rc = bpf_object__load(object); saved = errno;
    bpf_program *program;
    bpf_object__for_each_program(program, object) count += bpf_program__insn_cnt(program);
    if (!rc) {
      bpf_object__for_each_program(program, object) {
        bpf_prog_info info = {}; unsigned size = sizeof(info);
        int fd = bpf_program__fd(program);
        if (bpf_obj_get_info_by_fd(fd, &info, &size)) { rc = -errno; stage = "info"; break; }
        count = info.xlated_prog_len / 8;
        unsigned nfunctions = info.nr_func_info;
        std::vector<bpf_func_info> functions(nfunctions);
        info = {}; info.nr_func_info = nfunctions;
        info.func_info = reinterpret_cast<uintptr_t>(functions.data());
        info.func_info_rec_size = sizeof(bpf_func_info);
        if (bpf_obj_get_info_by_fd(fd, &info, &size)) { rc = -errno; stage = "info"; break; }
        for (auto &f : functions) {
          auto *type = btf__type_by_id(bpf_object__btf(object), f.type_id);
          if (type && btf_is_func(type) && btf_vlen(type) == BTF_FUNC_GLOBAL) ++globals;
        }
      }
    }
  }
  char path[512]; snprintf(path, sizeof(path), "%s.verifier", argv[2]);
  FILE *log = fopen(path, "w");
  if (log) { fwrite(buffer.data(), 1, strnlen(buffer.data(), buffer.size()), log); fclose(log); }
  snprintf(path, sizeof(path), "%s.json", argv[2]);
  FILE *row = fopen(path, "w");
  if (!row) return 3;
  fprintf(row, "{\"rc\":%d,\"errno\":%d,\"stage\":\"%s\",\"load_instructions\":%u,\"global_functions\":%u}\n",
      rc, saved, stage, count, globals);
  fclose(row);
  if (object && !libbpf_get_error(object)) bpf_object__close(object);
  return 0; // A recorded rejection is a completed measurement.
}
