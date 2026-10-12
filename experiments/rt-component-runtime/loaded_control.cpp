// SPDX-License-Identifier: GPL-2.0-only
// KVM bootstrap and observer for the actual component and compiled resolver.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "minmax_fixture.h"
#include "link_fixture.h"
#include "../../tools/componentizer/component_link/loaded_exports.h"
extern "C" unsigned int minmax_running_min(struct minmax *, unsigned int, unsigned int, unsigned int);
extern "C" unsigned int minmax_running_max(struct minmax *, unsigned int, unsigned int, unsigned int);
extern "C" int native_link_entry(const rt_link_request *);
extern "C" struct rt_link_fixture native_link_data;

static std::string btfName(const char *symbol)
{
#ifdef RT_STATIC_LINK
 return symbol;
#else
 std::string out = "__wk_btf_";
 for (const unsigned char *s = (const unsigned char *)symbol; *s; ++s) {
  out += "0123456789abcdef"[*s >> 4]; out += "0123456789abcdef"[*s & 15];
 }
 return out;
#endif
}
static bool readContract(const char *path, ebpfos_link_contract &out)
{
 std::ifstream in(path, std::ios::binary); in.read((char *)&out, sizeof(out));
 return in.gcount() == sizeof(out) && in.peek() == EOF;
}
static bpf_object *load(const char *path, const char *label)
{
 bpf_object_open_opts opts = {}; opts.sz = sizeof(opts);
 auto *object = bpf_object__open_file(path, &opts);
 int open_error = libbpf_get_error(object);
 if (open_error) {
  std::ofstream(std::string("/output/")+label+"-admission.csv") << "error,programs\n" << open_error << ",0\n";
  return nullptr;
 }
 bpf_program *program; unsigned index = 0;
 bpf_object__for_each_program(program, object) {
  bpf_program__set_log_level(program, 2);
  ++index;
 }
 std::vector<std::vector<char>> logs(index, std::vector<char>(8 << 20));
 index = 0;
 bpf_object__for_each_program(program, object) bpf_program__set_log_buf(program, logs[index++].data(), 8 << 20);
 int error = bpf_object__load(object);
 std::ofstream(std::string("/output/")+label+"-admission.csv") << "error,programs\n" << error << ',' << index << '\n';
 index = 0;
 bpf_object__for_each_program(program, object) {
  std::ofstream(std::string("/output/")+label+"-"+bpf_program__name(program)+"-verifier.log") << logs[index++].data();
  bpf_program__set_log_buf(program, nullptr, 0);
 }
 if (error) { bpf_object__close(object); return nullptr; }
 return object;
}
static int stateMap(bpf_object *object, unsigned size)
{
 bpf_map *map;
 bpf_object__for_each_map(map, object)
  if (strstr(bpf_map__name(map), ".bss") && bpf_map__value_size(map) == size) return bpf_map__fd(map);
 return -1;
}
static int invoke(int fd, const void *request, unsigned size)
{
 bpf_test_run_opts run = {}; run.sz = sizeof(run); run.ctx_in = request; run.ctx_size_in = size;
 int error = bpf_prog_test_run_opts(fd, &run);
 if (error) { fprintf(stderr, "TEST_RUN error=%d errno=%d\n", error, errno); return -1000; }
 return (int)run.retval;
}
int main(int argc, char **argv)
{
 if (argc != 2) return 2;
 bool compiled = !strcmp(argv[1], "compiled");
 if (!compiled && strcmp(argv[1], "native")) return 2;
 const char *symbols[] = {"minmax_running_min", "minmax_running_max"};
#ifdef RT_STATIC_LINK
 const char *roots[] = {"rt_caller_min", "rt_caller_max"};
#else
 const char *roots[] = {"rt_min_entry", "rt_max_entry"};
#endif
 ebpfos_link_contract required[2] = {}, candidates[2] = {};
 for (unsigned i = 0; i < 2; ++i)
  if (!readContract(("/required-"+std::to_string(i)+".bin").c_str(), required[i]) ||
      !readContract(("/candidate-"+std::to_string(i)+".bin").c_str(), candidates[i])) return 3;
 bpf_object *component = nullptr, *runtime = nullptr;
 component_link::LoadedExport exports[2];
 int state = -1, resolver = -1, scanmap = -1, bound[2] = {-1,-1};
 unsigned key = 0, failures = 0;
 unsigned state_size = sizeof(rt_observation), state_offset = 0;
 std::ofstream records("/output/exports.csv"), bindings("/output/bindings.csv"), roles("/output/roles.csv");
 records << "symbol,root,program_id,btf_id,function_btf_id,function_index,instruction_offset,instructions,jit_bytes,jit_functions\n";
 bindings << "symbol,result,selected_correct,remaining,matches,finished\n";
 roles << "requested_role,error\n";
 if (compiled) {
#ifdef RT_STATIC_LINK
  auto *unlinked = load("/caller.o", "unlinked");
  if (unlinked) { bpf_object__close(unlinked); return 4; }
  component = load("/linked.o", "component");
#else
  component = load("/component.o", "component");
#endif
  runtime = load("/runtime.o", "runtime");
  if (!component || !runtime) return 4;
#ifdef RT_STATIC_LINK
  // Standard ELF linking lays both components' globals in the data section.
  // Observe the caller's variable at its actual BTF offset, not a C overlay.
  auto *types = bpf_object__btf(component);
  int section = btf__find_by_name_kind(types, ".bss", BTF_KIND_DATASEC);
  auto *description = section > 0 ? btf__type_by_id(types, section) : nullptr;
  if (!description) return 5;
  auto *variables = btf_var_secinfos(description); bool found = false;
  state_size = description->size;
  for (unsigned i = 0; i < btf_vlen(description); ++i) {
   auto *variable = btf__type_by_id(types, variables[i].type);
   if (!strcmp(btf__name_by_offset(types, variable->name_off), "rt_caller_observation")) {
    state_offset = variables[i].offset; found = true;
    if (variables[i].size != sizeof(rt_observation)) return 5;
   }
  }
  if (!found || state_offset > state_size || state_size-state_offset < sizeof(rt_observation)) return 5;
  std::ofstream("/output/state-layout.csv") << "variable,offset,bytes,map_bytes\nrt_caller_observation,"
   << state_offset << ',' << sizeof(rt_observation) << ',' << state_size << '\n';
#endif
  state = stateMap(component, state_size); scanmap = stateMap(runtime, sizeof(rt_link_fixture));
  resolver = bpf_program__fd(bpf_object__find_program_by_name(runtime, "rt_link_entry"));
  if (state < 0 || scanmap < 0 || resolver < 0) return 5;
  for (unsigned i = 0; i < 2; ++i) {
   auto *program = bpf_object__find_program_by_name(component, roots[i]);
   if (component_link::loadedExport(component, program, btfName(symbols[i]).c_str(), exports[i])) return 6;
   auto &e = exports[i];
   records << symbols[i] << ',' << roots[i] << ',' << e.program_id << ',' << e.btf_id << ','
    << e.function_btf_id << ',' << e.function_index << ',' << e.instruction_offset << ','
    << e.instructions << ',' << e.jit_bytes << ',' << e.jit_functions << '\n';
   component_link::LoadedExport rejected;
   int root = component_link::loadedExport(component, program, btfName(roots[i]).c_str(), rejected);
   int local = component_link::loadedExport(component, program, btfName("minmax_subwin_update").c_str(), rejected);
   int absent = component_link::loadedExport(component, program, btfName(symbols[1-i]).c_str(), rejected);
   roles << "context_root," << root << "\nprivate_helper," << local << "\nother_entry_export," << absent << '\n';
   failures += root != -22 || local != -22 || absent != -2;
  }
 }
 // Link preparation runs once. The resolved entry descriptors stay fixed
 // through all subsequent ordinary min/max calls.
 for (unsigned selected = 0; selected < 2; ++selected) {
  rt_link_fixture data = {}; data.required = required[selected];
  if (compiled) { if (bpf_map_update_elem(scanmap, &key, &data, BPF_ANY)) return 7; }
  else native_link_data = data;
  auto scan = [&](unsigned op, ebpfos_u64 handle) {
   rt_link_request r = {op, handle};
   return compiled ? invoke(resolver, &r, sizeof(r)) : native_link_entry(&r);
  };
  if (scan(0, 2)) return 8;
  for (unsigned i = 0; i < 2; ++i) {
   if (compiled) { if (bpf_map_lookup_elem(scanmap, &key, &data)) return 7; }
   else data = native_link_data;
   data.candidate = candidates[i];
   if (compiled) { if (bpf_map_update_elem(scanmap, &key, &data, BPF_ANY)) return 7; }
   else native_link_data = data;
   if (scan(1, compiled ? exports[i].handle() : i+1)) return 8;
  }
  int result = scan(2, 0);
  if (compiled) { if (bpf_map_lookup_elem(scanmap, &key, &data)) return 7; }
  else data = native_link_data;
  bool correct = data.scan.selected == (compiled ? exports[selected].handle() : selected+1);
  bindings << symbols[selected] << ',' << result << ',' << correct << ',' << data.scan.remaining
   << ',' << data.scan.matches << ',' << data.scan.finished << '\n';
  if (result || !correct || data.scan.remaining || !data.scan.finished) return 9;
  if (compiled) bound[selected] = exports[selected].program_fd;
 }
 printf("seed,step,operation,window,time,measurement,returned,calls,t0,v0,t1,v1,t2,v2\n");
 struct rt_observation oracle = {};
 const unsigned windows[] = {0,1,4,16,255,65536,0x7fffffffU,0xffffffffU};
 for (unsigned seed = 0; seed < 512; ++seed) for (unsigned step = 0; step < 32; ++step) {
  unsigned op = ((step/8) + (seed & 1)) & 1;
  unsigned win = windows[seed & 7], start = seed & 256 ? 0xfffffff0U : (seed >> 3)*11;
  unsigned value = seed & 128 ? 0xfffffff0U : seed >> 2;
  rt_request r = {op, step == 0, win, start+step*(seed & 16 ? win/2+1 : 1),
                  seed & 8 ? value-step*3 : value+step*3};
  struct rt_observation out = {};
  if (compiled) {
   if (invoke(bound[op], &r, sizeof(r))) return 10;
   std::vector<unsigned char> bytes(state_size);
   if (bpf_map_lookup_elem(state, &key, bytes.data())) return 11;
   memcpy(&out, bytes.data()+state_offset, sizeof(out));
  } else {
   // The oracle calls Linux's exports directly, independently of the BPF
   // root wrappers and their root-to-implementation association.
   if (r.reset) {
    for (auto &sample : oracle.state.s) { sample.t = r.time; sample.v = r.measurement; }
    oracle.calls = 0;
   }
   oracle.returned = op ? minmax_running_max(&oracle.state, win, r.time, r.measurement)
                        : minmax_running_min(&oracle.state, win, r.time, r.measurement);
   ++oracle.calls; out = oracle;
  }
  failures += out.calls != step+1;
  printf("%u,%u,%u,%u,%u,%u,%u,%u", seed, step, op, win, r.time, r.measurement, out.returned, out.calls);
  for (auto &sample : out.state.s) printf(",%u,%u", sample.t, sample.v);
  puts("");
 }
 std::ofstream("/output/verdict.csv") << "failures\n" << failures << '\n';
 if (runtime) bpf_object__close(runtime);
 if (component) bpf_object__close(component);
 return failures ? 12 : 0;
}
