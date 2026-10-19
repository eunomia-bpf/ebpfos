// SPDX-License-Identifier: GPL-2.0-only
// The existing task-view service admits syscall-context functions. Its scope
// is distinct from the native-entry bindings used by scale_controller.cpp.
#define SCALE_CONTROLLER_LIBRARY
#include "scale_controller.cpp"

struct TaskFunction {
 RtFunctionCandidate candidate;
 ScaleWatch watch;
 std::string name;
};

static bool syscall_arguments(const btf *types, const std::string &name, scale_config &cfg) {
 int id=btf__find_by_name_kind(types,name.c_str(),BTF_KIND_FUNC); if(id<=0) return false;
 const btf_type *func=btf__type_by_id(types,id), *proto=btf__type_by_id(types,func->type);
 if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=1) return false;
 int pointer=btf__resolve_type(types,btf_params(proto)[0].type);
 const btf_type *ptr=pointer>0?btf__type_by_id(types,pointer):nullptr;
 if(!ptr || !btf_is_ptr(ptr)) return false;
 int pointee=btf__resolve_type(types,ptr->type);
 const btf_type *frame=pointee>0?btf__type_by_id(types,pointee):nullptr;
 if(!frame || !btf_is_struct(frame) || strcmp(btf__name_by_offset(types,frame->name_off),"pt_regs")) return false;
 // These are the x86-64 syscall ABI's first five words. Resolve their actual
 // image offsets instead of assuming a kernel structure layout. This suite's
 // selected calls use at most four semantic arguments; the sixth is unpriced.
 const char *fields[]={"di","si","dx","r10","r8"};
 for(unsigned i=0;i<5;++i) {
  bool found=false; const btf_member *members=btf_members(frame);
  for(unsigned j=0;j<btf_vlen(frame);++j) if(!strcmp(fields[i],btf__name_by_offset(types,members[j].name_off))) {
   unsigned bits=btf_member_bit_offset(frame,j);
   if(bits%8 || btf_member_bitfield_size(frame,j) || btf__resolve_size(types,members[j].type)!=8) return false;
   cfg.frame_offsets[i]=bits/8; cfg.masks[i]=~0ULL; found=true; break;
  }
  if(!found) return false;
 }
 cfg.frame_arguments=1; cfg.argc=5; cfg.pointers=0; return true;
}

int main(int argc, char **argv) {
 if (argc != 3) return 2;
 bool native = !strcmp(argv[1], "native"), observed = !strcmp(argv[2], "observed");
 int errors = 0;
 auto input = llvm::MemoryBuffer::getFile("/functions.json"); if (!input) return 3;
 auto parsed = llvm::json::parse((*input)->getBuffer()); if (!parsed || !parsed->getAsArray()) return 3;
 auto *types = btf__parse("/sys/kernel/btf/vmlinux", nullptr); if (libbpf_get_error(types)) return 4;
 Loaded manager = load("/manager.o", nullptr, nullptr, "/output/task-manager");
 if (manager.rc) return 5;
 rt_task_view_owner owner = RT_TASK_VIEW_OWNER_INITIALIZER;
 if (rt_task_view_owner_init(&owner, manager.object)) return 5;
 std::vector<TaskFunction> functions;
 rt_task_request view{}; view.operation = 1; view.generation = 1;
 std::ofstream admissions("/output/admissions.csv"), selection("/output/task-selection.csv"),
  samples("/output/call-samples.csv"), counts("/output/sample-counts.csv"),
  jobs("/output/workload.csv"), misses("/output/observer-misses.csv"), signatures("/output/input-classes.csv");
 admissions << "function,prepared,load_rc,cold_rc,switch_rc,observer_rc,active\n";
 selection << "phase,result,descriptor,exports,pending\n";
 samples << "function,job,window,cpu,sample,ns,context_switched,pid_tgid,arg0,arg1,arg2,arg3,arg4,result,child_calls,child_ns\n";
 counts << "function,job,window,cpu,entries,exits,selected,completed,overwritten,unpaired,migrated,read_failed,omitted,retained\n";
 jobs << "job,window,begin_ns,end_ns,duration_ns,rc\n";
 misses << "function,program_id,recursion_misses\n";
 signatures << "function,argument_count,pointer_mask,result_pointer,sampling_period,arg0_mask,arg1_mask,arg2_mask,arg3_mask,arg4_mask,result_mask,input_mode\n";
 for (auto &value : *parsed->getAsArray()) {
  auto *row = value.getAsObject(); if (!row) return 6;
  TaskFunction f; f.name = row->getString("function")->str();
  if (row->getString("status") != "emitted") {
   admissions << f.name << ",0,0,0,0,0,0\n";
   functions.push_back(std::move(f)); continue;
  }
  if (!native) {
   f.candidate = rt_function_candidate(*row, types, LoadContext::syscall, "/output/" + f.name);
   if (f.candidate.result) { admissions << f.name << ",1," << f.candidate.result << ",0,0,0,0\n"; return 7; }
   if (view.count == RT_TASK_EXPORTS) return 8;
   view.sources[view.count++] = {unsigned(f.candidate.program.fd), unsigned(f.candidate.native_id), unsigned(f.candidate.compiled_id)};
   if (!target(f.candidate.program, f.candidate.compiled_id, "/output/" + f.name)) return 8;
  }
  auto cfg = signature(types, f.name); cfg.period = 1;
  if(!syscall_arguments(types,f.name,cfg)) return 12;
  signatures << f.name << ',' << cfg.argc << ',' << cfg.pointers << ',' << cfg.result_pointer << ',' << cfg.period;
  for (auto mask : cfg.masks) signatures << ',' << mask; signatures << ',' << cfg.result_mask << ",x86_syscall_first_five_words\n";
  int watched = observed ? observe(f.watch, native ? 0 : f.candidate.program.fd, f.name, cfg) : 0;
  admissions << f.name << ",1,0,0,0," << watched << ',' << !native << '\n'; admissions.flush();
  if (watched) return 9;
  functions.push_back(std::move(f));
 }
 int descriptor = native ? -1 : rt_task_view_request(manager.object, &view);
 if (!native && descriptor < 0) return 10;
 int selected = rt_task_view_owner_choose(&owner, manager.object, descriptor);
 selection << "active," << selected << ',' << owner.current << ',' << view.count << ',' << owner.active << '\n'; selection.flush();
 if (descriptor >= 0) ::close(descriptor);
 if (selected) return 11;
 btf__free(types);
 std::vector<std::pair<std::string, std::string>> work = {
  {"taskcalls", "/scale-task-calls"}, {"busybox", "RT_CPU_HOTPLUG=0 /bin/busybox sh /workload"},
  {"files", "/scale-workload files"}, {"pipes", "/scale-workload pipes"}, {"processes", "/scale-workload processes"}};
 unsigned rounds = getenv("SCALE_ROUNDS") ? strtoul(getenv("SCALE_ROUNDS"), nullptr, 10) : 3, sequence = 0;
 for (unsigned round = 0; round < rounds && !errors; ++round) for (auto &job : work) {
  for (auto &f : functions) errors += !!enable(f.watch, 1, sequence);
  auto begin = mono_ns();
  int rc = run_job("SCALE_WINDOW=" + std::to_string(sequence) + " " + job.second, "/output/job-" + std::to_string(sequence) + ".log");
  auto end = mono_ns();
  for (auto &f : functions) errors += !!enable(f.watch, 0, sequence);
  jobs << job.first << ',' << sequence << ',' << begin << ',' << end << ',' << end - begin << ',' << rc << '\n'; jobs.flush();
  errors += rc != 0;
  for (auto &f : functions) errors += !!dump(f.watch, f.name, job.first, sequence, samples, counts);
  samples.flush(); counts.flush(); ++sequence;
  if (errors) break;
 }
 int restored = rt_task_view_owner_close(&owner, manager.object);
 selection << "restored," << restored << ',' << owner.current << ",0," << owner.active << '\n'; selection.flush(); errors += restored != 0;
 for (auto &f : functions) { unobserve(f.watch, f.name, misses); close(f.candidate.program); }
 close(manager);
 std::ofstream("/output/summary.json") << "{\"functions\":" << functions.size() << ",\"errors\":" << errors << ",\"native\":" << native << ",\"observed\":" << observed << "}\n";
 return errors ? 1 : 0;
}
