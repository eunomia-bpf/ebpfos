#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <sys/syscall.h>
#include <unistd.h>
#include <vector>
extern "C" {
#define data native_data
#include "shared.h"
#undef data
volatile Data native_data = {};
int tree_inline_entry(void *), guard_inline_entry(void *), hint_inline_entry(void *);
int tree_shared_entry(void *), guard_shared_entry(void *), hint_shared_entry(void *);
}
static void writeFile(const std::string &name, const void *bytes, size_t size) {
  FILE *f = fopen(name.c_str(), "wb");
  if (!f || fwrite(bytes, 1, size, f) != size || fclose(f)) { perror("writeFile"); exit(2); }
}
using Native = int (*)(void *);
static void dump(int fd, bpf_object *object, const std::string &prefix) {
  bpf_prog_info sizes = {}; unsigned size = sizeof(sizes);
  if (bpf_obj_get_info_by_fd(fd, &sizes, &size)) { perror("info sizes"); exit(4); }
  std::vector<unsigned char> jit(sizes.jited_prog_len), xlated(sizes.xlated_prog_len);
  std::vector<uint32_t> lengths(sizes.nr_jited_func_lens);
  std::vector<uint64_t> addresses(sizes.nr_jited_ksyms);
  std::vector<bpf_func_info> functions(sizes.nr_func_info);
  bpf_prog_info info = {};
  info.jited_prog_len = jit.size(); info.jited_prog_insns = uintptr_t(jit.data());
  info.xlated_prog_len = xlated.size(); info.xlated_prog_insns = uintptr_t(xlated.data());
  info.nr_jited_func_lens = lengths.size(); info.jited_func_lens = uintptr_t(lengths.data());
  info.nr_jited_ksyms = addresses.size(); info.jited_ksyms = uintptr_t(addresses.data());
  info.nr_func_info = functions.size(); info.func_info_rec_size = sizeof(bpf_func_info);
  info.func_info = uintptr_t(functions.data()); size = sizeof(info);
  if (bpf_obj_get_info_by_fd(fd, &info, &size)) { perror("info bytes"); exit(5); }
  if (!info.jited_prog_len || info.nr_jited_func_lens != info.nr_jited_ksyms ||
      info.nr_func_info != info.nr_jited_func_lens) exit(6);
  writeFile(prefix + ".xlated", xlated.data(), info.xlated_prog_len);
  FILE *meta = fopen((prefix + ".meta.json").c_str(), "w"); if (!meta) exit(2);
  fprintf(meta, "{\"translated_slots\":%u,\"jit_bytes\":%u,\"functions\":[",
          info.xlated_prog_len / 8, info.jited_prog_len);
  size_t offset = 0;
  for (unsigned i = 0; i < info.nr_jited_func_lens; ++i) {
    if (offset + lengths[i] > info.jited_prog_len) exit(6);
    auto *type = btf__type_by_id(bpf_object__btf(object), functions[i].type_id);
    const char *name = type ? btf__name_by_offset(bpf_object__btf(object), type->name_off) : "";
    writeFile(prefix + ".f" + std::to_string(i) + ".bin", jit.data() + offset, lengths[i]);
    fprintf(meta, "%s{\"index\":%u,\"name\":\"%s\",\"bpf_offset\":%u,\"address\":%llu,\"bytes\":%u}",
            i ? "," : "", i, name ? name : "", functions[i].insn_off,
            (unsigned long long)addresses[i], lengths[i]);
    offset += lengths[i];
  }
  fputs("]}\n", meta); fclose(meta);
  if (offset != info.jited_prog_len) exit(6);
}
static Data input(unsigned cohort, unsigned distribution) {
  Data value = {}; value.observed = ~0UL;
  for (unsigned i = 0; i < INPUTS; ++i) {
    value.inputs[i].count = cohort == 0 ? 0 : cohort == 1 ? 15 : cohort == 2 ? 112 : i & 127;
    unsigned p = distribution == 0 ? (i >> 4) & 7 : i < 228 ? 0 : 1 + (i - 228) / 4;
    if (distribution == 2 && (p == 0 || p == 7)) p = 7 - p;
    value.inputs[i].selector = p;
    value.inputs[i].seed = i % 4 == 0 ? 0 : i % 4 == 1 ? 1 : i % 4 == 2 ? ~0UL : 0x9e3779b97f4a7c15UL;
  }
  return value;
}
static Data oracle(Data value, unsigned callers) {
  value.result = 0;
  for (unsigned i = 0; i < ITERATIONS; ++i) {
    auto in = value.inputs[i & (INPUTS-1)]; auto p = in.selector & (callers-1);
    auto n = in.count & 127UL; auto x = in.seed ^ MIX(p);
    for (unsigned long j = 0; j < n; ++j) {
      x = x * 1664525UL + 1013904223UL; value.observed = x;
    }
    value.result += x + TAG(p);
  }
  return value;
}
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  std::string prefix = argv[2], combinedLog;
  constexpr std::array<const char *, 6> styles = {
    "tree_inline", "guard_inline", "hint_inline", "tree_shared", "guard_shared", "hint_shared"};
  const std::array<Native, 6> native = {tree_inline_entry, guard_inline_entry, hint_inline_entry,
                                     tree_shared_entry, guard_shared_entry, hint_shared_entry};
  std::array<bpf_object *, 6> objects;
  std::array<int, 6> programs, maps;
  for (unsigned k = 0; k < styles.size(); ++k) {
    std::vector<char> log(8 * 1024 * 1024);
    bpf_object_open_opts opts = {}; opts.sz = sizeof(opts); opts.kernel_log_buf = log.data();
    opts.kernel_log_size = log.size(); opts.kernel_log_level = 1;
    objects[k] = bpf_object__open_file(argv[1], &opts);
    if (libbpf_get_error(objects[k])) return 7;
    auto name = std::string(styles[k]) + "_entry";
    bpf_program *prog;
    bpf_object__for_each_program(prog, objects[k])
      bpf_program__set_autoload(prog, std::string(bpf_program__name(prog)) == name);
    errno = 0; int rc = bpf_object__load(objects[k]), saved_errno = errno;
    std::string text(log.data(), strnlen(log.data(), log.size()));
    writeFile(prefix + "." + styles[k] + ".verifier", text.data(), text.size());
    combinedLog += name + "\n" + text;
    writeFile(prefix + ".verifier", combinedLog.data(), combinedLog.size());
    printf("load style=%s rc=%d errno=%d\n", styles[k], rc, saved_errno);
    if (rc) return 8;
    prog = bpf_object__find_program_by_name(objects[k], name.c_str());
    if (!prog) return 9;
    programs[k] = bpf_program__fd(prog); dump(programs[k], objects[k], prefix + "." + styles[k]);
    auto *map = bpf_object__find_map_by_name(objects[k], ".data");
    if (!map) return 10; maps[k] = bpf_map__fd(map);
  }
  constexpr std::array<const char *, 4> cohorts = {"zero", "small", "groups", "mixed"};
  constexpr std::array<const char *, 3> distributions = {"uniform", "hot0", "hot7"};
  for (unsigned c = 0; c < cohorts.size(); ++c) {
    for (unsigned d = 0; d < distributions.size(); ++d) {
      Data initial = input(c, d);
      for (unsigned i = 0; i < INPUTS; ++i)
        printf("input cohort=%s distribution=%s index=%u count=%lu seed=%lu selector=%lu\n",
               cohorts[c], distributions[d], i, initial.inputs[i].count,
               initial.inputs[i].seed, initial.inputs[i].selector);
    }
  }
  unsigned checked = 0;
  for (unsigned k = 0; k < styles.size(); ++k) {
    for (unsigned c = 0; c < cohorts.size(); ++c) {
      for (unsigned d = 0; d < distributions.size(); ++d) {
        Data initial = input(c, d), expected = oracle(initial, 8); unsigned key = 0;
        for (unsigned kind = 0; kind < 2; ++kind) {
          bool is_native = kind == 1; Data output = {};
          if (is_native) {
            memcpy(const_cast<Data *>(&native_data), &initial, sizeof(initial));
            unsigned long ctx[2] = {0,39}; native[k](ctx);
            memcpy(&output, const_cast<const Data *>(&native_data), sizeof(output));
          } else {
            if (bpf_map_update_elem(maps[k], &key, &initial, BPF_ANY)) return 11;
            int attach = bpf_raw_tracepoint_open("sys_enter", programs[k]);
            if (attach < 0) { perror("attach"); return 13; }
            syscall(SYS_getpid); close(attach);
            if (bpf_map_lookup_elem(maps[k], &key, &output)) return 14;
          }
          if (memcmp(output.inputs, initial.inputs, sizeof(initial.inputs)) ||
              output.result != expected.result || output.observed != expected.observed) {
            printf("mismatch style=%s cohort=%s distribution=%s kind=%s\n", styles[k], cohorts[c],
                   distributions[d], is_native ? "native" : "bpf"); return 15;
          }
          ++checked;
          printf("check style=%s cohort=%s distribution=%s kind=%s iterations=%u sum=%lu expected=%lu observed=%lu expected_observed=%lu inputs_unchanged=1\n",
                 styles[k], cohorts[c], distributions[d], is_native ? "native" : "bpf", ITERATIONS,
                 output.result, expected.result, output.observed, expected.observed);
        }
      }
    }
  }
  for (auto *object : objects) bpf_object__close(object);
  std::string summary = "{\"rc\":0,\"stage\":\"boolean-dispatch-codegen\",\"correct_batches\":" + std::to_string(checked) + "}\n";
  writeFile(prefix + ".json", summary.data(), summary.size()); return 0;
}
