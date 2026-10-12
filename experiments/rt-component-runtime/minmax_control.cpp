// SPDX-License-Identifier: GPL-2.0-only
// Test controller, never an OS runtime or a route to native kernel code.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <cerrno>
#include <vector>
#include "minmax_fixture.h"
extern "C" int native_minmax_entry(const rt_request *);
extern "C" struct rt_observation native_observation;

int main(int argc, char **argv)
{
 if (argc != 2) return 2;
 bool compiled = !strcmp(argv[1], "compiled");
 if (!compiled && strcmp(argv[1], "native")) return 2;
 bpf_object *object = nullptr;
 int entry = -1, state = -1;
 if (compiled) {
  static char log[8 << 20];
  bpf_object_open_opts open = {};
  open.sz = sizeof(open); open.kernel_log_buf = log;
  open.kernel_log_size = sizeof(log); open.kernel_log_level = 2;
  object = bpf_object__open_file("/component.o", &open);
  if (libbpf_get_error(object)) return 3;
  int error = bpf_object__load(object);
  std::ofstream("/output/verifier.log") << log;
  std::ofstream("/output/admission.csv") << "error\n" << error << '\n';
  if (error) return 4;
  auto *program = bpf_object__find_program_by_name(object, "rt_minmax_entry");
  if (!program) return 5;
  entry = bpf_program__fd(program);
  bpf_map *map;
  bpf_object__for_each_map(map, object) {
   if (strstr(bpf_map__name(map), ".bss") &&
       bpf_map__value_size(map) == sizeof(rt_observation)) state = bpf_map__fd(map);
  }
  if (state < 0) return 6;
  bpf_prog_info initial = {}; unsigned int size = sizeof(initial);
  if (bpf_prog_get_info_by_fd(entry, &initial, &size)) return 7;
  std::vector<unsigned char> x(initial.xlated_prog_len), j(initial.jited_prog_len);
  bpf_prog_info info = {};
  info.xlated_prog_len = x.size(); info.xlated_prog_insns = (unsigned long)x.data();
  info.jited_prog_len = j.size(); info.jited_prog_insns = (unsigned long)j.data();
  size = sizeof(info);
  if (bpf_prog_get_info_by_fd(entry, &info, &size)) return 7;
  std::ofstream("/output/translated.bin", std::ios::binary).write((char *)x.data(), x.size());
  std::ofstream("/output/jit.bin", std::ios::binary).write((char *)j.data(), j.size());
  std::ofstream("/output/program.csv") << "instructions,jit_bytes,functions,btf_id\n"
   << x.size()/8 << ',' << j.size() << ',' << initial.nr_jited_func_lens
   << ',' << initial.btf_id << '\n';
 }
 printf("operation,seed,step,window,time,measurement,returned,calls,t0,v0,t1,v1,t2,v2\n");
 const unsigned int windows[] = {0,1,4,16,255,65536,0x7fffffffU,0xffffffffU};
 for (unsigned int op = 0; op < 2; ++op)
  for (unsigned int seed = 0; seed < 512; ++seed)
   for (unsigned int step = 0; step < 32; ++step) {
    unsigned int win = windows[seed & 7];
    unsigned int time = seed & 256 ? 0xfffffff0U : (seed >> 3)*11;
    unsigned int value = seed & 128 ? 0xfffffff0U : seed >> 2;
    rt_request request = {op, step == 0, win,
     time + step*(seed & 16 ? win/2+1 : 1),
     seed & 8 ? value-step*3 : value+step*3};
    struct rt_observation result = {};
    if (compiled) {
     bpf_test_run_opts run = {}; run.sz = sizeof(run);
     run.ctx_in = &request; run.ctx_size_in = sizeof(request);
     int error = bpf_prog_test_run_opts(entry, &run);
     if (error || run.retval) {
      fprintf(stderr, "TEST_RUN error=%d errno=%d retval=%u op=%u seed=%u step=%u\n",
              error, errno, run.retval, op, seed, step);
      return 8;
     }
     unsigned int key = 0;
     if (bpf_map_lookup_elem(state, &key, &result)) return 9;
    } else {
     if (native_minmax_entry(&request)) return 8;
     result = native_observation;
    }
    printf("%u,%u,%u,%u,%u,%u,%u,%u", op, seed, step, win,
      request.time, request.measurement, result.returned, result.calls);
    for (const auto &sample : result.state.s) printf(",%u,%u", sample.t, sample.v);
    puts("");
   }
 if (object) bpf_object__close(object);
 return 0;
}
