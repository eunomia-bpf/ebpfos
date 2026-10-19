// SPDX-License-Identifier: GPL-2.0-only
#define main rt_scale_unused_main
#include "../../rt-live/ondemand_switch.cpp"
#undef main
#include "scale_observe.h"
#include <time.h>
#include <sys/personality.h>
#include <sstream>

struct ScaleWatch { bpf_object *object = nullptr; std::vector<bpf_link *> links; int control = -1, buckets = -1; };
struct ScaleFunction { Candidate c; Loaded manager; rt_entry_request request{}; ScaleWatch watch; std::vector<std::pair<std::string, ScaleWatch>> children; bool active = false; int load_rc = 0, link_rc = 0, watch_rc = 0; };
static unsigned long long mono_ns() { timespec t{}; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000000ULL + t.tv_nsec; }
static scale_config signature(const btf *types, const std::string &name, const btf *compiled = nullptr) {
 scale_config cfg{}; cfg.period = 8;
 int id = btf__find_by_name_kind(types, name.c_str(), BTF_KIND_FUNC);
 if (id <= 0) return cfg;
 auto *func = btf__type_by_id(types, id); auto *proto = btf__type_by_id(types, func->type);
 cfg.argc = std::min(5u, unsigned(btf_vlen(proto)));
 auto *params = btf_params(proto);
 int physical_id = compiled ? btf__find_by_name_kind(compiled, name.c_str(), BTF_KIND_FUNC) : 0;
 auto *physical_func = physical_id > 0 ? btf__type_by_id(compiled, physical_id) : nullptr;
 auto *physical = physical_func ? btf__type_by_id(compiled, physical_func->type) : nullptr;
 for (unsigned i = 0; i < cfg.argc; ++i) {
  int resolved = btf__resolve_type(types, params[i].type);
  auto *type = resolved > 0 ? btf__type_by_id(types, resolved) : nullptr;
  if (type && btf_is_ptr(type)) cfg.pointers |= 1u << i;
  // A compiler address word consumes all pointer bits, without dereferencing
  // them. Match those bits in both arms using its existing physical BTF type.
  if (physical && btf_is_func_proto(physical) && i < btf_vlen(physical)) {
   int id = btf__resolve_type(compiled, btf_params(physical)[i].type);
   auto *word = id > 0 ? btf__type_by_id(compiled, id) : nullptr;
   if (word && btf_is_int(word) && word->size == 8 &&
       !strcmp(btf__name_by_offset(compiled, word->name_off), "__ebpfos_address_bits"))
    cfg.pointers &= ~(1u << i);
  }
  long size = btf__resolve_size(types, params[i].type);
  cfg.masks[i] = size > 0 && size < 8 ? (1ULL << (size * 8)) - 1 : ~0ULL;
 }
 int result = btf__resolve_type(types, proto->type);
 if (result > 0) cfg.result_pointer = btf_is_ptr(btf__type_by_id(types, result));
 long result_size = proto->type ? btf__resolve_size(types, proto->type) : 0;
 cfg.result_mask = !proto->type ? 0 : result_size > 0 && result_size < 8 ? (1ULL << (result_size * 8)) - 1 : ~0ULL;
 return cfg;
}
static int observe(ScaleWatch &w, int fd, const std::string &name, scale_config cfg, ScaleWatch *parent = nullptr) {
 w.object = bpf_object__open_file("/observer.o", nullptr);
 int rc = libbpf_get_error(w.object); if (rc) { w.object = nullptr; return rc; }
 if (parent) for (const char *name : {"control", "buckets", "starts", "empty_stack"}) {
  if (!rc) rc = bpf_map__reuse_fd(bpf_object__find_map_by_name(w.object, name), bpf_object__find_map_fd_by_name(parent->object, name));
 }
 bpf_map *m; bpf_object__for_each_map(m, w.object) {
  size_t size = 0; auto *initial = bpf_map__initial_value(m, &size);
  if (!rc && initial && bpf_map__is_internal(m) && size == sizeof(cfg)) rc = bpf_map__set_initial_value(m, &cfg, size);
 }
 bpf_program *p; bpf_object__for_each_program(p, w.object) if (!rc) rc = bpf_program__set_attach_target(p, fd, name.c_str());
 if (!rc) rc = bpf_object__load(w.object);
 if (!rc) bpf_object__for_each_program(p, w.object) {
  auto *link = bpf_program__attach(p); rc = libbpf_get_error(link); if (rc) break; w.links.push_back(link);
 }
 if (rc) { for (auto *link : w.links) bpf_link__destroy(link); bpf_object__close(w.object); w = {}; return rc; }
 w.control = bpf_object__find_map_fd_by_name(w.object, "control");
 w.buckets = bpf_object__find_map_fd_by_name(w.object, "buckets"); return 0;
}
static int enable(ScaleWatch &w, unsigned enabled, unsigned window) {
 if (!w.object) return 0; unsigned zero = 0; scale_control ctl{enabled, window};
 return bpf_map_update_elem(w.control, &zero, &ctl, BPF_ANY);
}
static int dump(ScaleWatch &w, const std::string &name, const std::string &job, unsigned window,
 std::ofstream &samples, std::ofstream &counts) {
 if (!w.object) return 0;
 std::vector<scale_bucket> values(libbpf_num_possible_cpus()); unsigned zero = 0;
 if (bpf_map_lookup_elem(w.buckets, &zero, values.data())) return 1;
 for (unsigned cpu = 0; cpu < values.size(); ++cpu) {
  auto &v = values[cpu];
  counts << name << ',' << job << ',' << window << ',' << cpu << ',' << v.entries << ',' << v.exits << ',' << v.selected << ',' << v.completed << ',' << v.overwritten << ',' << v.unpaired << ',' << v.migrated << ',' << v.read_failed << ',' << v.omitted << ',' << v.count << '\n';
  for (unsigned i = 0; i < v.count && i < SCALE_SAMPLES; ++i) {
   auto &s = v.sample[i]; samples << name << ',' << job << ',' << window << ',' << cpu << ',' << i << ',' << s.ns << ',' << s.switched << ',' << s.pid_tgid;
   for (auto a : s.args) samples << ',' << a; samples << ',' << s.result << ',' << s.child_calls << ',' << s.child_ns << '\n';
  }
 }
 std::fill(values.begin(), values.end(), scale_bucket{});
 return bpf_map_update_elem(w.buckets, &zero, values.data(), BPF_ANY);
}
static void unobserve(ScaleWatch &w, const std::string &name, std::ofstream &misses) {
 if (!w.object) return;
 bpf_program *p; bpf_object__for_each_program(p, w.object) { bpf_prog_info info{}; unsigned size = sizeof(info);
  if (!bpf_obj_get_info_by_fd(bpf_program__fd(p), &info, &size)) misses << name << ',' << info.id << ',' << info.recursion_misses << '\n'; }
 for (auto *link : w.links) bpf_link__destroy(link); bpf_object__close(w.object); w = {};
}
static int run_job(const std::string &command, const std::string &output) {
 pid_t child = fork(); if (child < 0) return -1;
 if (!child) {
  if (!freopen(output.c_str(), "w", stdout)) _exit(126); dup2(1, 2);
  if (getenv("SCALE_FIXED_ADDRESSES")) {
   int current = personality(0xffffffffUL);
   if (current < 0 || personality(current | ADDR_NO_RANDOMIZE) < 0) _exit(125);
  }
  execl("/bin/busybox", "busybox", "sh", "-c", command.c_str(), (char *)nullptr); _exit(127);
 }
 int status = 0; pid_t got; do { got = waitpid(child, &status, 0); } while (got < 0 && errno == EINTR);
 return got == child && WIFEXITED(status) ? WEXITSTATUS(status) : -1;
}
#ifndef SCALE_CONTROLLER_LIBRARY
int main(int argc, char **argv) {
 if (argc != 3) return 2;
 bool native = !strcmp(argv[1], "native"), observed = !strcmp(argv[2], "observed"); int errors = 0;
 rlimit limit{65536, 65536}; if (setrlimit(RLIMIT_NOFILE, &limit)) return 3;
 auto input = llvm::MemoryBuffer::getFile("/functions.json"); if (!input) return 4;
 auto parsed = llvm::json::parse((*input)->getBuffer()); if (!parsed || !parsed->getAsArray()) return 4;
 auto *types = btf__parse("/sys/kernel/btf/vmlinux", nullptr); if (libbpf_get_error(types)) return 5;
 std::ofstream admissions("/output/admissions.csv"), journal("/output/journal.csv"), bytes("/output/entry-bytes.csv"),
  samples("/output/call-samples.csv"), counts("/output/sample-counts.csv"), jobs("/output/workload.csv"), misses("/output/observer-misses.csv"), signatures("/output/input-classes.csv");
 admissions << "function,prepared,load_rc,cold_rc,switch_rc,observer_rc,active\n";
 journal << "step,transport_rc,result,active_version,descriptor,recovery\n";
 bytes << "phase,module,function,version,trace_address,word0,word1,target,matched,dump_prefix\n";
 samples << "function,job,window,cpu,sample,ns,context_switched,pid_tgid,arg0,arg1,arg2,arg3,arg4,result,child_calls,child_ns\n";
 counts << "function,job,window,cpu,entries,exits,selected,completed,overwritten,unpaired,migrated,read_failed,omitted,retained\n";
 jobs << "job,window,begin_ns,end_ns,duration_ns,rc\n"; misses << "function,program_id,recursion_misses\n";
 signatures << "function,argument_count,pointer_mask,result_pointer,sampling_period,arg0_mask,arg1_mask,arg2_mask,arg3_mask,arg4_mask,result_mask\n";
 std::vector<ScaleFunction> functions;
 for (auto &value : *parsed->getAsArray()) {
  auto *row = value.getAsObject(); if (!row) return 6;
  ScaleFunction f; f.c.name = row->getString("function")->str(); f.c.module = row->getString("module")->str();
  btf *physical = nullptr;
  if (row->getString("status") == "emitted") {
   physical = btf__parse(row->getString("object")->str().c_str(), nullptr);
   if (libbpf_get_error(physical)) return 8;
  }
  auto cfg = signature(types, f.c.name, physical);
  btf__free(physical);
  if (auto *roles = row->getObject("argument_roles")) {
   if (roles->getInteger("argc") != cfg.argc) return 8;
   unsigned unused = roles->getInteger("unused_mask").value_or(0);
   unsigned memory = roles->getInteger("memory_mask").value_or(0);
   unsigned numerical = roles->getInteger("numerical_mask").value_or(0);
   cfg.pointers = (cfg.pointers & ~(unused | numerical)) | memory;
   for (unsigned i = 0; i < cfg.argc; ++i) if (unused & (1u << i)) cfg.masks[i] = 0;
  }
  if (auto period = row->getInteger("sampling_period")) cfg.period = *period;
  signatures << f.c.name << ',' << cfg.argc << ',' << cfg.pointers << ',' << cfg.result_pointer << ',' << cfg.period;
  for (auto mask : cfg.masks) signatures << ',' << mask; signatures << ',' << cfg.result_mask << '\n';
  bool prepared = row->getString("status") == "emitted"; int cold = 0, switched = 0;
  if (!native && prepared) {
   f.c.ip = *row->getObject("site")->getInteger("trace_address");
   f.c.first = load(row->getString("object")->str().c_str(), f.c.name.c_str(), row->getString("fields")->str().c_str(), "/output/" + f.c.name);
   f.load_rc = f.c.first.rc;
   if (!f.load_rc) {
    int nid = btf__find_by_name_kind(types, f.c.name.c_str(), BTF_KIND_FUNC);
    int id = btf__find_by_name_kind(bpf_object__btf(f.c.first.object), f.c.name.c_str(), BTF_KIND_FUNC);
    f.c.first_target = target(f.c.first, id, "/output/" + f.c.name); f.c.second_target = f.c.first_target;
    f.manager = load("/manager.o", nullptr, nullptr, "/output/manager-" + f.c.name);
    if (f.manager.fd < 0) return 7;
    auto &r = f.request; r.count = 1; r.entries[0] = {unsigned(nid), unsigned(id), unsigned(f.c.first.fd), unsigned(f.c.first.fd)};
    cold = request(f.manager, r, journal, f.c.name + "-prepare");
    if (!cold) { r.operation = 5; r.probe_address = f.c.ip; cold = request(f.manager, r, journal, f.c.name + "-read"); f.c.before[0] = r.probe_first; f.c.before[1] = r.probe_second; }
    if (!cold) { r.operation = 1; r.from = r.state; r.to = 1; switched = request(f.manager, r, journal, f.c.name + "-link"); f.active = !switched; }
    if (f.active) errors += !code(f.manager, r, journal, bytes, f.c, 1, "active");
   }
  }
  if (observed && row->getBoolean("observe").value_or(true) && ((native && prepared) || f.active)) {
   // Reserved notrace entries are not safe fentry probe sites.
   auto *site = row->getObject("site"); bool reserved = site && site->getString("entry_site_kind") == "reserved_instruction";
   f.watch_rc = reserved ? -EOPNOTSUPP : observe(f.watch, native ? 0 : f.c.first.fd, f.c.name, cfg);
   if (!f.watch_rc) if (auto *children = row->getArray("observe_native_children")) {
    for (auto &child : *children) {
     auto name = child.getAsString(); if (!name) return 8;
     ScaleWatch watch; scale_config child_cfg{}; child_cfg.child = 1;
     int rc = observe(watch, 0, name->str(), child_cfg, &f.watch);
     if (rc) { f.watch_rc = rc; ++errors; break; }
     f.children.push_back({name->str(), std::move(watch)});
    }
   }
  }
  admissions << f.c.name << ',' << prepared << ',' << f.load_rc << ',' << cold << ',' << switched << ',' << f.watch_rc << ',' << f.active << '\n'; admissions.flush();
  functions.push_back(std::move(f));
 }
 btf__free(types);
 std::vector<std::pair<std::string, std::string>> work = {
  {"busybox", "RT_CPU_HOTPLUG=1 /bin/busybox sh /workload"},
  {"files", "/scale-workload files"}, {"pipes", "/scale-workload pipes"},
  {"processes", "/scale-workload processes"}, {"memory", "/scale-workload memory"},
  {"syscalls", "/scale-workload syscalls"}, {"devices", "/scale-workload devices"}, {"perf", "/scale-workload perf"},
  {"jit", "/scale-workload jit"}, {"balance", "/scale-workload balance"}};
 if (const char *job = getenv("SCALE_ONLY_JOB")) work = {{job, std::string("/scale-workload ")+job}};
 if (const char *jobs = getenv("SCALE_EXTRA_JOB")) {
  std::istringstream extra(jobs); std::string job;
  while (std::getline(extra, job, ','))
   work.push_back({job, job == "admission" ? "/bpf-admission" : std::string("/scale-workload ")+job});
 }
 unsigned sequence = 0;
 unsigned rounds = getenv("SCALE_ROUNDS") ? strtoul(getenv("SCALE_ROUNDS"), nullptr, 10) : 5;
 for (unsigned round = 0; round < rounds; ++round) for (auto &job : work) {
  for (auto &f : functions) errors += !!enable(f.watch, 1, sequence);
  auto begin = mono_ns(); int rc = run_job("SCALE_WINDOW=" + std::to_string(sequence) + " " + job.second,
      "/output/job-" + std::to_string(sequence) + ".log"); auto end = mono_ns();
  for (auto &f : functions) errors += !!enable(f.watch, 0, sequence);
  jobs << job.first << ',' << sequence << ',' << begin << ',' << end << ',' << end - begin << ',' << rc << '\n'; jobs.flush();
  if (rc) ++errors;
  for (auto &f : functions) errors += !!dump(f.watch, f.c.name, job.first, sequence, samples, counts);
  samples.flush(); counts.flush(); ++sequence;
  if (rc) break;
 }
 for (auto it = functions.rbegin(); it != functions.rend(); ++it) {
  auto &f = *it;
  for (auto &child : f.children) unobserve(child.second, child.first, misses);
  unobserve(f.watch, f.c.name, misses);
  if (f.active) { f.request.operation = 4; errors += !!request(f.manager, f.request, journal, f.c.name + "-restore"); errors += !code(f.manager, f.request, journal, bytes, f.c, 0, "restored"); }
  if (f.manager.fd >= 0) { f.request.operation = 3; request(f.manager, f.request, journal, f.c.name + "-release"); }
  close(f.manager); close(f.c.first);
 }
 std::ofstream("/output/summary.json") << "{\"functions\":" << functions.size() << ",\"errors\":" << errors << ",\"native\":" << native << ",\"observed\":" << observed << "}\n";
 return errors ? 1 : 0;
}
#endif
