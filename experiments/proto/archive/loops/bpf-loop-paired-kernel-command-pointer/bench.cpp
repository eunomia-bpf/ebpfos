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
#include <random>
#include <utility>
#include <sys/syscall.h>
#include <unistd.h>
#include <vector>
extern "C" {
#define data native_data
#include "shared.h"
#undef data
volatile Data native_data = {};
int o31_guard_inline_entry(void *);
int o32_guard_inline_entry(void *);
int o33_guard_inline_entry(void *);
int p31_guard_inline_entry(void *);
int p32_guard_inline_entry(void *);
int p33_guard_inline_entry(void *);
}
static void writeFile(const std::string &name, const void *bytes, size_t size) {
  FILE *f = fopen(name.c_str(), "wb");
  if (!f || fwrite(bytes, 1, size, f) != size || fclose(f)) { perror("writeFile"); exit(2); }
}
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
  Data value = {}; value.observed = ~0UL; value.records = INPUTS - 1;
  for (unsigned i = 0; i < INPUTS; ++i) {
    value.inputs[i].count = cohort == 0 ? 0 : 112;
    unsigned base = i % BASE_INPUTS;
    unsigned p = base < 57 ? 0 : 1 + (base - 57);
    if (distribution == 1 && (p == 0 || p == 7)) p = 7 - p;
    value.inputs[i].selector = p;
    value.inputs[i].seed = i % 4 == 0 ? 0 : i % 4 == 1 ? 1 : i % 4 == 2 ? ~0UL : 0x9e3779b97f4a7c15UL;
  }
  return value;
}
static Data oracle(Data value, unsigned callers) {
  value.result = 0;
  int position = 0;
  for (unsigned visit = 0; visit < (value.records & (INPUTS-1)); ++visit) {
    unsigned index = unsigned(position) & (INPUTS - 1);
    auto in = value.inputs[index]; auto p = in.selector & (callers-1);
    auto n = in.count & 127UL; auto x = in.seed ^ MIX(p);
    for (unsigned long j = 0; j < n; ++j) {
      x = x * 1664525UL + 1013904223UL; value.observed = x;
    }
    value.result += x + TAG(p);
    position += (value.commands[visit] & 1) ? -1 : 1;
  }
  return value;
}
using Permutation = std::array<unsigned, BASE_INPUTS>;
static Permutation shuffle(std::mt19937_64 &random) {
  Permutation indices;
  for (unsigned i = 0; i < BASE_INPUTS; ++i) indices[i] = i;
  for (unsigned i = BASE_INPUTS - 1; i; --i) {
    unsigned j = std::uniform_int_distribution<unsigned>(0, i)(random);
    std::swap(indices[i], indices[j]);
  }
  return indices;
}
static Data permute(const Data &source, const Permutation &indices) {
  Data value = {}; value.observed = ~0UL; value.records = INPUTS - 1;
  for (unsigned i = 0; i < INPUTS; ++i) value.inputs[i] = source.inputs[indices[i % BASE_INPUTS]];
  return value;
}
static void printPermutation(const char *cohort, unsigned trial, unsigned phase, const Permutation &indices) {
  printf("permutation cohort=%s trial=%u phase=%u indices=", cohort, trial, phase);
  for (unsigned source : indices) printf("%02x", source);
  putchar('\n');
}
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  std::string prefix = argv[2], combinedLog;
  constexpr std::array<const char *, 6> names = {
    "o31_guard_inline", "o32_guard_inline", "o33_guard_inline",
    "p31_guard_inline", "p32_guard_inline", "p33_guard_inline"};
  constexpr std::array<const char *, 6> shapes = {"o31","o32","o33","p31","p32","p33"};
  constexpr std::array<unsigned, 6> maxima = {31,32,33,31,32,33};
  using NativeEntry = int (*)(void *);
  constexpr std::array<NativeEntry, 6> nativeEntries = {
    o31_guard_inline_entry,o32_guard_inline_entry,o33_guard_inline_entry,
    p31_guard_inline_entry,p32_guard_inline_entry,p33_guard_inline_entry};
  std::array<bpf_object *, 6> objects = {};
  std::array<int, 6> programs, maps;
  programs.fill(-1); maps.fill(-1);
  unsigned admitted = 0;
  for (unsigned k = 0; k < names.size(); ++k) {
    std::vector<char> log(8 * 1024 * 1024);
    bpf_object_open_opts opts = {}; opts.sz = sizeof(opts); opts.kernel_log_buf = log.data();
    opts.kernel_log_size = log.size(); opts.kernel_log_level = 1;
    objects[k] = bpf_object__open_file(argv[1], &opts);
    if (libbpf_get_error(objects[k])) return 7;
    auto name = std::string(names[k]) + "_entry";
    bpf_program *prog;
    bpf_object__for_each_program(prog, objects[k])
      bpf_program__set_autoload(prog, std::string(bpf_program__name(prog)) == name);
    errno = 0; int rc = bpf_object__load(objects[k]), saved_errno = errno;
    std::string text(log.data(), strnlen(log.data(), log.size()));
    writeFile(prefix + "." + names[k] + ".verifier", text.data(), text.size());
    combinedLog += name + "\n" + text;
    writeFile(prefix + ".verifier", combinedLog.data(), combinedLog.size());
    printf("load entry=%s rc=%d errno=%d\n", names[k], rc, saved_errno);
    if (rc) continue;
    ++admitted;
    prog = bpf_object__find_program_by_name(objects[k], name.c_str());
    if (!prog) return 9;
    programs[k] = bpf_program__fd(prog); dump(programs[k], objects[k], prefix + "." + names[k]);
    auto *map = bpf_object__find_map_by_name(objects[k], ".data");
    if (!map) return 10; maps[k] = bpf_map__fd(map);
  }
  constexpr std::array<const char *, 2> cohorts = {"zero", "groups"};
  constexpr std::array<const char *, 2> distributions = {"hot0", "hot7"};
  constexpr std::array<const char *, 4> patterns = {"forward", "backward", "alternating", "random"};
  std::array<std::array<unsigned char, INPUTS>, 4> walks = {};
  std::mt19937_64 walkRandom(0x72616e646f6d0a01ULL);
  for (unsigned i = 0; i < INPUTS; ++i) {
    walks[1][i] = 1; walks[2][i] = i & 1; walks[3][i] = walkRandom() & 1;
  }
  for (unsigned p = 0; p < patterns.size(); ++p) {
    printf("walk pattern=%s commands=", patterns[p]);
    for (unsigned char byte : walks[p]) printf("%02x", unsigned(byte));
    putchar('\n');
  }
  unsigned checked = 0, nativeChecked = 0;
  for (unsigned c = 0; c < cohorts.size(); ++c) {
    std::mt19937_64 random(0x72616e646f6d0701ULL + c);
    auto indices = shuffle(random); printPermutation(cohorts[c], 0, 0, indices);
    std::array<Data, 2> source = {input(c, 0), input(c, 1)};
    std::array<Data, 2> shuffled = {permute(source[0], indices), permute(source[1], indices)};
    for (unsigned d = 0; d < distributions.size(); ++d) {
      for (unsigned i = 0; i < BASE_INPUTS; ++i)
        printf("input cohort=%s distribution=%s source_index=%u count=%lu seed=%lu selector=%lu\n",
               cohorts[c], distributions[d], i, source[d].inputs[i].count,
               source[d].inputs[i].seed, source[d].inputs[i].selector);
      for (unsigned n = 0; n < INPUTS; ++n) {
       for (unsigned pattern = 0; pattern < patterns.size(); ++pattern) {
        Data selected = shuffled[d]; selected.records = n;
        memcpy(selected.commands, walks[pattern].data(), sizeof(selected.commands));
        Data expected = oracle(selected, 8);
        printf("oracle cohort=%s distribution=%s records=%u pattern=%s sum=%lu observed=%lu\n",
               cohorts[c], distributions[d], n, patterns[pattern], expected.result, expected.observed);
        for (unsigned shape = 0; shape < names.size(); ++shape) {
          if (n > maxima[shape]) continue;
          memcpy(const_cast<Data *>(&native_data), &selected, sizeof(Data));
          unsigned long ctx[2] = {0,39};
          nativeEntries[shape](ctx);
          Data output; memcpy(&output, const_cast<const Data *>(&native_data), sizeof(output));
          if (memcmp(output.inputs, selected.inputs, sizeof(output.inputs)) ||
              output.records != selected.records ||
              memcmp(output.commands, selected.commands, sizeof(output.commands)) ||
              output.result != expected.result || output.observed != expected.observed) return 16;
          ++nativeChecked;
          printf("nativecheck shape=%s cohort=%s distribution=%s records=%u pattern=%s sum=%lu observed=%lu inputs_unchanged=1 length_unchanged=1 commands_unchanged=1 matched=1\n",
                 shapes[shape], cohorts[c], distributions[d], n, patterns[pattern], output.result, output.observed);
        }
        for (unsigned k = 0; k < names.size(); ++k) {
          if (programs[k] < 0 || n > maxima[k]) continue;
          unsigned key = 0;
          if (bpf_map_update_elem(maps[k], &key, &selected, BPF_ANY)) return 11;
          int attach = bpf_raw_tracepoint_open("sys_enter", programs[k]);
          if (attach < 0) { perror("attach"); return 13; }
          syscall(SYS_getpid); close(attach);
          Data output = {};
          if (bpf_map_lookup_elem(maps[k], &key, &output)) return 14;
          bool match = !memcmp(output.inputs, selected.inputs, sizeof(output.inputs)) &&
            output.records == selected.records && !memcmp(output.commands, selected.commands, sizeof(output.commands)) &&
            output.result == expected.result && output.observed == expected.observed;
          printf("check entry=%s cohort=%s distribution=%s records=%u pattern=%s sum=%lu observed=%lu inputs_unchanged=%u length_unchanged=%u commands_unchanged=%u matched=%u\n",
                 names[k], cohorts[c], distributions[d], n, patterns[pattern], output.result, output.observed,
                 unsigned(!memcmp(output.inputs, selected.inputs, sizeof(output.inputs))),
                 unsigned(output.records == selected.records),
                 unsigned(!memcmp(output.commands, selected.commands, sizeof(output.commands))), unsigned(match));
          if (!match) return 15;
          ++checked;
        }
       }
      }
    }
  }
  for (auto *object : objects) bpf_object__close(object);
  std::string summary = "{\"rc\":0,\"stage\":\"bpf-loop-paired-kernel-command-pointer\",\"admitted\":" + std::to_string(admitted) +
    ",\"correct_batches\":" + std::to_string(checked) + ",\"native_batches\":" + std::to_string(nativeChecked) + "}\n";
  writeFile(prefix + ".json", summary.data(), summary.size()); return 0;
}
