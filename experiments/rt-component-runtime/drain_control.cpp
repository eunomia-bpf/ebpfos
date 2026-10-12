// SPDX-License-Identifier: GPL-2.0-only
// Bootstrap observer. Execution records below are explicit policy test inputs.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "drain_fixture.h"
extern "C" int native_drain_entry(const rt_drain_request *);
extern "C" struct rt_drain_fixture native_drain_data;
extern "C" unsigned int minmax_running_min(struct minmax *, unsigned int, unsigned int, unsigned int);

struct Step { unsigned operation; ebpfos_u64 generation; ebpfos_execution_record record; int result; };
struct Case { const char *name; ebpfos_u64 version, records, generation; std::vector<Step> steps; };
int main(int argc, char **argv)
{
 if (argc != 2) return 2;
 bool compiled = !strcmp(argv[1], "compiled");
 if (!compiled && strcmp(argv[1], "native")) return 2;
 bpf_object *object = nullptr; int fd = -1, map = -1;
 unsigned key = 0, failures = 0, snapshots = 0, source_calls = 0;
 std::vector<char> log(8 << 20);
 if (compiled) {
  bpf_object_open_opts opts = {}; opts.sz = sizeof(opts);
  object = bpf_object__open_file("/drain.o", &opts);
  if (libbpf_get_error(object)) return 3;
  auto *program = bpf_object__find_program_by_name(object, "rt_drain_entry");
  if (!program) return 3;
  bpf_program__set_log_level(program, 2); bpf_program__set_log_buf(program, log.data(), log.size());
  int error = bpf_object__load(object);
  std::ofstream("/output/admission.csv") << "error\n" << error << '\n';
  std::ofstream("/output/verifier.log") << log.data();
  bpf_program__set_log_buf(program, nullptr, 0);
  if (error) return 4;
  fd = bpf_program__fd(program);
  bpf_map *candidate;
  bpf_object__for_each_map(candidate, object)
   if (strstr(bpf_map__name(candidate), ".bss") && bpf_map__value_size(candidate) == sizeof(rt_drain_fixture))
    map = bpf_map__fd(candidate);
  if (map < 0) return 5;
  bpf_prog_info info = {}; unsigned size = sizeof(info);
  if (bpf_prog_get_info_by_fd(fd, &info, &size)) return 5;
  std::ofstream("/output/code.csv") << "instructions,jit_bytes,jit_functions\n"
   << info.xlated_prog_len/8 << ',' << info.jited_prog_len << ',' << info.nr_jited_ksyms << '\n';
 }
 constexpr ebpfos_u64 old = 41, other = 43, generation = 73;
 std::vector<Case> cases;
 cases.push_back({"empty",old,0,generation,{{2,generation,{},0}}});
 for (unsigned kind = 1; kind <= 6; ++kind) {
  for (unsigned holder : {1U,2U,4U,7U})
   for (auto version : {old,other})
    cases.push_back({version==old?"old_holder":"other_version",old,1,generation,
     {{1,generation,{version,holder,kind},0},{2,generation,{},version==old?-EBUSY:0}}});
  cases.push_back({"quiescent",old,1,generation,
   {{1,generation,{old,0,kind},0},{2,generation,{},0}}});
 }
 cases.push_back({"idle_cpu_suspended_task",old,2,generation,
  {{1,generation,{old,0,1},0},{1,generation,{old,2,2},0},{2,generation,{},-EBUSY}}});
 cases.push_back({"idle_cpu_interrupted_frame",old,2,generation,
  {{1,generation,{old,0,1},0},{1,generation,{old,2,3},0},{2,generation,{},-EBUSY}}});
 cases.push_back({"unexamined_suffix",old,2,generation,
  {{1,generation,{old,0,1},0},{2,generation,{},-EAGAIN},
   {1,generation,{old,2,2},0},{2,generation,{},-EBUSY}}});
 cases.push_back({"mutation_during_scan",old,2,generation,
  {{1,generation,{old,0,1},0},{1,generation+1,{old,0,2},-ESTALE},{2,generation+1,{},-ESTALE}}});
 cases.push_back({"mutation_before_finish",old,1,generation,
  {{1,generation,{old,0,1},0},{2,generation+1,{},-ESTALE}}});
 cases.push_back({"generation_wrap",old,0,~0ULL,{{2,0,{},-ESTALE}}});
 for (auto record : {ebpfos_execution_record{old,1,0}, {old,1,7}, {old,8,1}, {0,1,1}}) {
  int error = record.kind<1 || record.kind>6 || record.holders==8 ? -EOPNOTSUPP : -EINVAL;
  cases.push_back({"unknown_holder",old,1,generation,
   {{1,generation,record,error},{2,generation,{},error}}});
 }
 cases.push_back({"no_retiring_version",0,0,generation,{{2,generation,{},-EINVAL}}});
 cases.push_back({"large_inventory",old,~0ULL,generation,
  {{1,generation,{old,0,1},0},{2,generation,{},-EAGAIN}}});
 cases.push_back({"sealed_scan",old,0,generation,
  {{2,generation,{},0},{1,generation,{old,1,1},-EBUSY}}});
 Case all = {"all_execution_kinds",old,6,generation,{}};
 for (unsigned kind = 1; kind <= 6; ++kind) all.steps.push_back({1,generation,{old,7,kind},0});
 all.steps.push_back({2,generation,{},-EBUSY}); cases.push_back(all);
 printf("case,name,step,operation,result,version,generation,remaining,blockers,blocked_kinds,finished,error,returned,calls,t0,v0,t1,v1,t2,v2\n");
 rt_drain_fixture data = {};
 auto store = [&]() { if (compiled) return bpf_map_update_elem(map,&key,&data,BPF_ANY); native_drain_data=data; return 0; };
 auto read = [&]() { if (compiled) return bpf_map_lookup_elem(map,&key,&data); data=native_drain_data; return 0; };
 auto invoke = [&](const rt_drain_request &request) {
  if (!compiled) {
   if (request.operation==3) {
    auto &o=native_drain_data.observation;
    o.returned=minmax_running_min(&o.state,request.window,request.time,request.measurement); ++o.calls;
    return 0;
   }
   return native_drain_entry(&request);
  }
  bpf_test_run_opts opts = {}; opts.sz=sizeof(opts); opts.ctx_in=&request; opts.ctx_size_in=sizeof(request);
  if (bpf_prog_test_run_opts(fd,&opts)) return -1000;
  return (int)opts.retval;
 };
 for (unsigned index=0; index<cases.size(); ++index) {
  auto &test=cases[index]; data={};
  for (auto &sample:data.observation.state.s) { sample.t=0xffffffe0U+index; sample.v=100+index; }
  if (store()) return 6;
  unsigned step=0;
  auto execute = [&](rt_drain_request request, int expected) {
   auto before=data.observation; int result=invoke(request); if (read()) return false;
   failures += result != expected;
   if (request.operation!=3) failures += memcmp(&before,&data.observation,sizeof(before))!=0;
   else { ++source_calls; failures += data.observation.calls != before.calls+1; }
   auto &s=data.scan; auto &o=data.observation;
   printf("%u,%s,%u,%u,%d,%llu,%llu,%llu,%llu,%u,%u,%d,%u,%u",index,test.name,step++,request.operation,result,
    s.retiring_version,s.inventory_generation,s.remaining,s.blockers,s.blocked_kinds,s.finished,s.error,o.returned,o.calls);
   for (auto &sample:o.state.s) printf(",%u,%u",sample.t,sample.v);
   puts(""); ++snapshots; return true;
  };
  rt_drain_request begin={0,0,0,0,test.version,test.records,test.generation};
  if (!execute(begin,test.version?0:-EINVAL)) return 7;
  // Real original Linux state updates bracket the inspection, including every
  // refusal. They do not maintain execution records or invoke the scanner.
  rt_drain_request update={3,index&1?16U:1U,0xffffffe1U+index,99U+index,0,0,0};
  if (!execute(update,0)) return 7;
  for (const auto &action:test.steps) {
   data.record=action.record; if (store()) return 6;
   rt_drain_request request={action.operation,0,0,0,0,0,action.generation};
   if (!execute(request,action.result)) return 7;
  }
  // Failure does not roll the component back to its pre-inspection state.
  update.time+=20; update.measurement-=5;
  if (!execute(update,0)) return 7;
  if (!strcmp(test.name,"all_execution_kinds")) failures += data.scan.blockers!=6 || data.scan.blocked_kinds!=126;
  if (!strcmp(test.name,"idle_cpu_suspended_task")) failures += data.scan.blockers!=1 || data.scan.blocked_kinds!=4;
  if (!strcmp(test.name,"unexamined_suffix")) failures += data.scan.remaining || !data.scan.finished || data.scan.blockers!=1;
  if (!strcmp(test.name,"large_inventory")) failures += data.scan.remaining!=~0ULL-1 || data.scan.finished;
 }
 std::ofstream("/output/verdict.csv") << "cases,snapshots,source_calls,failures\n"
  << cases.size() << ',' << snapshots << ',' << source_calls << ',' << failures << '\n';
 if (object) bpf_object__close(object);
 return failures?8:0;
}
