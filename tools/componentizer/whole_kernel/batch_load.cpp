// SPDX-License-Identifier: GPL-2.0-only
// Measurement loader: libbpf and the guest's unmodified BPF_PROG_LOAD path.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include "../idioms/field_authority.h"
#include "verifier_successes.h"
struct FieldLoad {
  const btf *types = nullptr;
  ebpfos_field_authority *authority = nullptr;
};
static int prepare_fields(bpf_program *, bpf_prog_load_opts *opts, long cookie) {
  auto *fields = reinterpret_cast<FieldLoad *>(cookie);
  // Preserve libbpf's ordinary syscall section contract when replacing its
  // prepare callback; only the additional authority data is new.
  opts->prog_flags |= BPF_F_SLEEPABLE;
  return ebpfos_field_authority_prepare(fields->types, opts, fields->authority);
}
// Diagnostic storage is separate from the verifier's work limits. A full
// level-2 log can return ENOSPC even after every function verified. Preserve
// that attempt and reopen the same ELF/authority with a larger log buffer.
static constexpr size_t InitialLogBytes = 8 * 1024 * 1024;
// Static scalar calls can require more than 64 MiB of level-2 diagnostics
// within the ordinary work budget. Retain their named global-body verdicts.
static constexpr size_t MaxLogBytes = 256 * 1024 * 1024;
static constexpr size_t MaxQuietLogBytes = 256 * 1024 * 1024;
static int load_once(int argc, char **argv, size_t log_bytes, bool &retry, VerifierSuccesses &successes,
                     unsigned log_level = 2) {
  if (argc != 3 && argc != 4) return 2;
  std::vector<char> buffer(log_bytes);
  LIBBPF_OPTS(bpf_object_open_opts, opts,
      // Stock level 1 resets earlier successful subprogram diagnostics.
      // Level 2 retains each named check for per-function attribution.
      // This changes diagnostics only; the verifier and its limits are intact.
      .kernel_log_buf = buffer.data(), .kernel_log_size = buffer.size(), .kernel_log_level = log_level);
  FieldLoad fields;
  int handler = -1;
  int rc = argc == 4 ? ebpfos_field_authority_open(argv[3], &fields.authority) : 0;
  const char *stage = "fields";
  if (!rc && argc == 4) {
    LIBBPF_OPTS(libbpf_prog_handler_opts, handler_opts,
        .cookie = reinterpret_cast<long>(&fields), .prog_prepare_load_fn = prepare_fields);
    handler = libbpf_register_prog_handler("syscall", BPF_PROG_TYPE_SYSCALL,
        static_cast<bpf_attach_type>(0), &handler_opts);
    if (handler < 0) rc = handler;
  }
  bpf_object *object = nullptr;
  if (!rc) {
    stage = "open";
    object = bpf_object__open_file(argv[1], &opts);
    rc = libbpf_get_error(object);
  }
  int saved = rc ? -rc : 0;
  unsigned count = 0, globals = 0;
  if (!rc && object) {
    fields.types = bpf_object__btf(object);
    if (argc == 4) {
      // Component maps require exclusive program ownership. libbpf normally
      // remaps internal data into userspace while populating it, creating a
      // live alias before verification. Keep its normal initialization and
      // rodata freeze, but do not request that optional userspace mapping.
      bpf_map *map;
      bpf_object__for_each_map(map, object) {
        if (!bpf_map__is_internal(map)) continue;
        rc = bpf_map__set_map_flags(map, bpf_map__map_flags(map) & ~BPF_F_MMAPABLE);
        if (rc) break;
      }
    }
    if (rc) { stage = "maps"; saved = -rc; }
  }
  if (!rc && object) {
    stage = "load"; rc = bpf_object__load(object); saved = rc ? errno : 0;
    bpf_program *program;
    bpf_object__for_each_program(program, object) count += bpf_program__insn_cnt(program);
    if (!rc) {
      bpf_object__for_each_program(program, object) {
        bpf_prog_info info = {}; unsigned size = sizeof(info);
        int fd = bpf_program__fd(program);
        if (bpf_obj_get_info_by_fd(fd, &info, &size)) { rc = -errno; saved = -rc; stage = "info"; break; }
        count = info.xlated_prog_len / 8;
        unsigned nfunctions = info.nr_func_info;
        std::vector<bpf_func_info> functions(nfunctions);
        info = {}; info.nr_func_info = nfunctions;
        info.func_info = reinterpret_cast<uintptr_t>(functions.data());
        info.func_info_rec_size = sizeof(bpf_func_info);
        if (bpf_obj_get_info_by_fd(fd, &info, &size)) { rc = -errno; saved = -rc; stage = "info"; break; }
        for (auto &f : functions) {
          auto *type = btf__type_by_id(bpf_object__btf(object), f.type_id);
          if (type && btf_is_func(type) && btf_vlen(type) == BTF_FUNC_GLOBAL) ++globals;
        }
      }
    }
  }
  size_t used = strnlen(buffer.data(), buffer.size());
  successes.collect(std::string_view(buffer.data(),used));
  bool full = used >= buffer.size() - 1;
  retry = rc == -ENOSPC && !strcmp(stage, "load") && full;
  std::string prefix = argv[2];
  if (retry && (log_level == 2 || log_bytes < MaxQuietLogBytes))
    prefix += (log_level == 2 ? ".log-" : ".level1-log-") + std::to_string(log_bytes);
  char path[512]; snprintf(path, sizeof(path), "%s.verifier", prefix.c_str());
  FILE *log = fopen(path, "w");
  if (log) { fwrite(buffer.data(), 1, used, log); fclose(log); }
  snprintf(path, sizeof(path), "%s.json", prefix.c_str());
  FILE *row = fopen(path, "w");
  if (!row) return 3;
  fprintf(row, "{\"rc\":%d,\"errno\":%d,\"stage\":\"%s\",\"load_instructions\":%u,\"global_functions\":%u,"
      "\"verifier_log_capacity\":%zu,\"verifier_log_bytes\":%zu,\"verifier_log_full\":%s,"
      "\"verifier_log_level\":%u,",
      rc, saved, stage, count, globals, buffer.size(), used, full ? "true" : "false", log_level);
  successes.writeJson(row);fputs("}\n",row);
  fclose(row);
  if (object && !libbpf_get_error(object)) bpf_object__close(object);
  if (handler >= 0) libbpf_unregister_prog_handler(handler);
  ebpfos_field_authority_close(fields.authority);
  return 0; // A recorded rejection is a completed measurement.
}
int main(int argc, char **argv) {
  VerifierSuccesses successes;
  for (size_t bytes = InitialLogBytes;; bytes *= 2) {
    bool retry = false;
    int result = load_once(argc, argv, bytes, retry, successes);
    if (result || !retry) return result;
    if (bytes >= MaxLogBytes) {
      // All verbose attempts remain saved. Level 1 can discard earlier
      // named successes, so consumers still require actual retained markers;
      // function-info membership alone is no independent body-verdict proof.
      // A failing analysis can fill level 1 too. Keep each incomplete
      // diagnostic and retry with more storage, without changing work limits.
      for (size_t quiet = InitialLogBytes;; quiet *= 2) {
        result = load_once(argc, argv, quiet, retry, successes, 1);
        if (result || !retry || quiet >= MaxQuietLogBytes) return result;
      }
    }
  }
}
