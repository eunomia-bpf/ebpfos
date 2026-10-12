// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include "link_fixture.h"
extern "C" int native_link_entry(const rt_link_request *);
extern "C" struct rt_link_fixture native_link_data;

static bool contract(const char *path, ebpfos_link_contract &out)
{
 std::ifstream in(path, std::ios::binary);
 in.read((char *)&out, sizeof(out));
 return in.gcount() == sizeof(out) && in.peek() == EOF;
}
int main(int argc, char **argv)
{
 if (argc != 2) return 2;
 bool compiled = !strcmp(argv[1], "compiled");
 if (!compiled && strcmp(argv[1], "native")) return 2;
 ebpfos_link_contract original = {}, same = {}, reordered = {};
 if (!contract("/original.bin", original) || !contract("/same.bin", same) ||
     !contract("/reordered.bin", reordered)) return 3;
 if (memcmp(&original, &same, sizeof(original)) ||
     memcmp(original.symbol, reordered.symbol, sizeof(original.symbol)) ||
     memcmp(original.prototype, reordered.prototype, sizeof(original.prototype)) ||
     !memcmp(original.layouts, reordered.layouts, sizeof(original.layouts))) return 4;
 bpf_object *object = nullptr; int entry = -1, mapfd = -1;
 if (compiled) {
  static char log[8 << 20];
  bpf_object_open_opts open = {}; open.sz = sizeof(open);
  open.kernel_log_buf = log; open.kernel_log_size = sizeof(log); open.kernel_log_level = 2;
  object = bpf_object__open_file("/runtime.o", &open);
  if (libbpf_get_error(object)) return 5;
  int error = bpf_object__load(object);
  std::ofstream("/output/verifier.log") << log;
  std::ofstream("/output/admission.csv") << "error\n" << error << '\n';
  if (error) return 6;
  entry = bpf_program__fd(bpf_object__find_program_by_name(object, "rt_link_entry"));
  bpf_map *map;
  bpf_object__for_each_map(map, object)
   if (strstr(bpf_map__name(map), ".bss") && bpf_map__value_size(map) == sizeof(rt_link_fixture))
    mapfd = bpf_map__fd(map);
  if (entry < 0 || mapfd < 0) return 7;
  bpf_prog_info info = {}; unsigned int size = sizeof(info);
  if (bpf_prog_get_info_by_fd(entry, &info, &size)) return 8;
  std::ofstream("/output/program.csv") << "instructions,jit_bytes,functions\n"
   << info.xlated_prog_len/8 << ',' << info.jited_prog_len << ',' << info.nr_jited_func_lens << '\n';
 }
 printf("case,stage,result,selected,matches,finished,error,remaining\n");
 unsigned int failures = 0, key = 0;
 for (unsigned int trial = 0; trial < 104; ++trial) {
  rt_link_fixture data = {};
  data.required = original;
  data.candidate = original;
  if (trial >= 1 && trial <= 96) ((unsigned char *)&data.candidate)[trial-1] ^= 0x80;
  if (trial == 97) data.candidate = reordered;
  if (compiled) {
   if (bpf_map_update_elem(mapfd, &key, &data, BPF_ANY)) return 9;
  } else native_link_data = data;
  auto invoke = [&](unsigned int op, const char *stage, int expected) {
   unsigned int count = trial == 98 || trial == 99 || trial == 101 || trial == 103 ? 2 : trial == 102 ? 0 : 1;
   rt_link_request request = {op, op == 0 ? count : 29}; int result;
   if (compiled) {
    bpf_test_run_opts run = {}; run.sz = sizeof(run);
    run.ctx_in = &request; run.ctx_size_in = sizeof(request);
    int error = bpf_prog_test_run_opts(entry, &run);
    if (error) { fprintf(stderr, "TEST_RUN error=%d errno=%d\n", error, errno); return false; }
    result = (int)run.retval;
    if (bpf_map_lookup_elem(mapfd, &key, &data)) return false;
   } else { result = native_link_entry(&request); data = native_link_data; }
   failures += result != expected;
   printf("%u,%s,%d,%llu,%u,%u,%d,%llu\n", trial, stage, result,
     data.scan.selected, data.scan.matches, data.scan.finished, data.scan.error, data.scan.remaining);
   return true;
  };
  if (!invoke(0, "begin", 0)) return 10;
  if (trial == 102) {
   if (!invoke(1, "empty_registry", -16) || !invoke(2, "finish", -2)) return 10;
   failures += data.scan.selected != 0 || data.scan.remaining != 0;
   continue;
  }
  int mismatch = (trial >= 33 && trial <= 97) ? -71 : 0;
  if (!invoke(1, "consider", mismatch)) return 10;
  if (trial == 101) {
   // The registry has two definitions. Publishing after the first scan
   // step must be refused even though that first definition matches.
   if (!invoke(2, "premature_finish", -11)) return 10;
   failures += data.scan.finished != 0;
   if (!invoke(1, "duplicate", -17) || !invoke(2, "finish", -17)) return 10;
   failures += data.scan.selected != 0;
   continue;
  }
  if (trial == 103) {
   data.candidate.symbol[0] ^= 1;
   if (compiled) { if (bpf_map_update_elem(mapfd, &key, &data, BPF_ANY)) return 9; }
   else native_link_data = data;
   if (!invoke(1, "other_export", 0)) return 10;
  }
  if (trial == 98 || trial == 99) {
   // Same symbol is ambiguous even if a second definition disagrees in BTF.
   if (trial == 99) data.candidate.prototype[3] ^= 1;
   if (compiled) { if (bpf_map_update_elem(mapfd, &key, &data, BPF_ANY)) return 9; }
   else native_link_data = data;
   if (!invoke(1, "duplicate", -17)) return 10;
  }
  int expected = mismatch ? -71 : trial >= 1 && trial <= 32 ? -2 :
                 trial == 98 || trial == 99 ? -17 : 0;
  if (!invoke(2, "finish", expected)) return 10;
  if (expected == 0) failures += data.scan.selected != 29 || data.scan.matches != 1;
  else failures += data.scan.selected != 0;
  failures += data.scan.remaining != 0;
  if (trial == 100 && (!invoke(1, "after_finish", -16) || !invoke(2, "finish_again", 0))) return 10;
 }
 std::ofstream("/output/verdict.csv") << "failures\n" << failures << '\n';
 if (object) bpf_object__close(object);
 return failures ? 11 : 0;
}
