// SPDX-License-Identifier: GPL-2.0-only
// Evaluation transport for one ordinary-memory proposal inside the full RT cohort.
#define main rt_existing_controller_main
#include "../rt-live/ondemand_switch.cpp"
#undef main
#include "../rt-live/function_entries_observe.h"
#include "usefulness/merge_observe.h"
#include "usefulness/lifecycle.h"
#include "usefulness/live_records.h"
#include "overhead/memory_states.h"
#include <time.h>
#include <algorithm>
#include <cstdio>
static void ev_progress(const std::string &stage) {
 if(!getenv("EV_PROGRESS"))return;
 unsigned long long available=0;char line[128];FILE *memory=fopen("/proc/meminfo","r");
 if(memory){while(fgets(line,sizeof(line),memory))if(sscanf(line,"MemAvailable: %llu kB",&available)==1)break;fclose(memory);}
 FILE *console=fopen("/dev/console","w");if(console){fprintf(console,"EV_PROGRESS %s mem_available_kib=%llu\n",stage.c_str(),available);fclose(console);}
}
// Stock log level1 retains admission summaries without level2 state dumps.
// This evaluation-only caller uses the unchanged runtime loading primitive;
// any failure and its actual log are retained, with no admission retry here.
static Loaded ev_summary_load(const char *path,const char *name,const char *fields,const std::string &prefix){
 std::vector<char> log(16<<20);auto out=load_attempt(path,name,fields,log,1);
 size_t bytes=strnlen(log.data(),log.size());
 std::ofstream dump(prefix+".verifier",std::ios::binary);dump.write(log.data(),bytes);
 std::ofstream attempts(prefix+".load-attempts.csv");
 attempts<<"attempt,log_level,log_capacity,log_bytes,load_rc,program_fd,retry\n";
 attempts<<0<<','<<1<<','<<log.size()<<','<<bytes<<','<<out.rc<<','<<out.fd<<','<<0<<'\n';
 return out;
}
static unsigned long long now_ns() {
 timespec t{};clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000000000ULL+t.tv_nsec;
}
static int measured_request(Loaded &m,rt_entry_request &r,std::ofstream &out,const std::string &label) {
 unsigned key=0;int fd=bpf_object__find_map_fd_by_name(m.object,"requests");
 unsigned op=r.operation,from=r.from,to=r.to;auto begin=now_ns();
 int rc=bpf_map_update_elem(fd,&key,&r,BPF_ANY);
 LIBBPF_OPTS(bpf_test_run_opts,o);if(!rc)rc=bpf_prog_test_run_opts(m.fd,&o);
 if(!rc)rc=bpf_map_lookup_elem(fd,&key,&r);auto end=now_ns();
 out<<label<<','<<op<<','<<from<<','<<to<<','<<rc<<','<<r.result<<','<<r.state<<','<<begin<<','<<end<<','<<end-begin<<'\n';out.flush();return rc?rc:r.result;
}
struct Watch { bpf_object *object;std::vector<bpf_link*> links; };
static std::vector<Watch> watches;static int samples=-1,starts=-1;
static int merge_map=-1;
static int attach_merge(int fd,const std::string &name,unsigned version) {
 auto *obj=bpf_object__open_file("/merge-observer.o",nullptr);int rc=libbpf_get_error(obj);if(rc)return rc;
 auto *data=bpf_object__find_map_by_name(obj,"merge_stats");if(merge_map>=0)rc=bpf_map__reuse_fd(data,merge_map);
 bpf_map *map;bpf_object__for_each_map(map,obj){size_t size=0;auto *initial=bpf_map__initial_value(map,&size);
  if(initial&&bpf_map__is_internal(map)&&size==sizeof(version))rc=bpf_map__set_initial_value(map,&version,size);}
 bpf_program *p;bpf_object__for_each_program(p,obj)if(!rc)rc=bpf_program__set_attach_target(p,fd,name.c_str());
 if(!rc)rc=bpf_object__load(obj);Watch w{obj,{}};
 if(!rc)bpf_object__for_each_program(p,obj){auto *link=bpf_program__attach(p);rc=libbpf_get_error(link);if(rc)break;w.links.push_back(link);}
 if(rc){for(auto *link:w.links)bpf_link__destroy(link);bpf_object__close(obj);return rc;}
 if(merge_map<0)merge_map=dup(bpf_map__fd(data));watches.push_back(w);return 0;
}
static int hit_map=-1,phase_map=-1,state_map=-1,span_phase_map=-1,decision_map=-1;static unsigned current_phase=0;
static void count_phase(unsigned value) {
 current_phase=value;unsigned key=0;if(phase_map>=0)bpf_map_update_elem(phase_map,&key,&value,BPF_ANY);
 if(span_phase_map>=0)bpf_map_update_elem(span_phase_map,&key,&value,BPF_ANY);
}
static int attach_count(const char *path,int fd,const std::string &name,unsigned slot) {
 auto *obj=bpf_object__open_file(path,nullptr);int rc=libbpf_get_error(obj);if(rc)return rc;
 auto *hits=bpf_object__find_map_by_name(obj,"hits"),*phase=bpf_object__find_map_by_name(obj,"phase");
 auto *decisions=bpf_object__find_map_by_name(obj,"decisions");
 if(hit_map>=0)rc=bpf_map__reuse_fd(hits,hit_map);if(!rc&&phase_map>=0)rc=bpf_map__reuse_fd(phase,phase_map);
 if(!rc&&decisions&&decision_map>=0)rc=bpf_map__reuse_fd(decisions,decision_map);
 bpf_map *map;bpf_object__for_each_map(map,obj){size_t size=0;auto *data=bpf_map__initial_value(map,&size);
  if(data&&bpf_map__is_internal(map)&&size==sizeof(slot))rc=bpf_map__set_initial_value(map,&slot,size);}
 bpf_program *p;bpf_object__for_each_program(p,obj)if(!rc)rc=bpf_program__set_attach_target(p,fd,name.c_str());
 if(!rc)rc=bpf_object__load(obj);Watch w{obj,{}};
 if(!rc)bpf_object__for_each_program(p,obj){auto *link=bpf_program__attach(p);rc=libbpf_get_error(link);if(rc)break;w.links.push_back(link);}
 if(rc){for(auto *link:w.links)bpf_link__destroy(link);bpf_object__close(obj);return rc;}
 if(hit_map<0)hit_map=dup(bpf_map__fd(hits));if(phase_map<0)phase_map=dup(bpf_map__fd(phase));
 if(decisions&&decision_map<0)decision_map=dup(bpf_map__fd(decisions));watches.push_back(w);return 0;
}
static int attach_watch(const char *path,int fd,const std::string &name,unsigned slot) {
 auto *obj=bpf_object__open_file(path,nullptr);int rc=libbpf_get_error(obj);if(rc)return rc;
 auto *sm=bpf_object__find_map_by_name(obj,"samples"),*st=bpf_object__find_map_by_name(obj,"starts");
 if(samples>=0)rc=bpf_map__reuse_fd(sm,samples);if(!rc&&starts>=0)rc=bpf_map__reuse_fd(st,starts);
 auto *states=bpf_object__find_map_by_name(obj,"state_samples"),*phase=bpf_object__find_map_by_name(obj,"span_phase");
 if(!rc&&states&&state_map>=0)rc=bpf_map__reuse_fd(states,state_map);
 if(!rc&&phase&&span_phase_map>=0)rc=bpf_map__reuse_fd(phase,span_phase_map);
 rt_observer_config cfg{slot,0,0};bpf_map *map;
 bpf_object__for_each_map(map,obj){size_t size=0;auto *data=bpf_map__initial_value(map,&size);
  if(data&&bpf_map__is_internal(map)&&size==sizeof(cfg))rc=bpf_map__set_initial_value(map,&cfg,size);}
 bpf_program *p;bpf_object__for_each_program(p,obj)if(!rc)rc=bpf_program__set_attach_target(p,fd,name.c_str());
 if(!rc)rc=bpf_object__load(obj);Watch w{obj,{}};
 if(!rc)bpf_object__for_each_program(p,obj){auto *link=bpf_program__attach(p);rc=libbpf_get_error(link);if(rc)break;w.links.push_back(link);}
 if(rc){for(auto *link:w.links)bpf_link__destroy(link);bpf_object__close(obj);return rc;}
 if(samples<0)samples=dup(bpf_map__fd(sm));if(starts<0)starts=dup(bpf_map__fd(st));
 if(states&&state_map<0)state_map=dup(bpf_map__fd(states));if(phase&&span_phase_map<0)span_phase_map=dup(bpf_map__fd(phase));
 watches.push_back(w);return 0;
}
static void detach_watches() {
 std::ofstream misses("/output/observer-misses.csv");misses<<"program_id,recursion_misses\n";
 for(auto &w:watches){bpf_program *p;bpf_object__for_each_program(p,w.object){bpf_prog_info i{};unsigned n=sizeof(i);
  if(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&i,&n))misses<<i.id<<','<<i.recursion_misses<<'\n';}
  for(auto *link:w.links)bpf_link__destroy(link);bpf_object__close(w.object);}watches.clear();
}
static int run_work(const char *command,const std::string &path) {
 pid_t child=fork();if(child<0)return -1;
 if(!child){setpgid(0,0);FILE *f=freopen(path.c_str(),"w",stdout);if(!f)_exit(126);dup2(1,2);execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);}
 int status=0;pid_t result;do{result=waitpid(child,&status,0);}while(result<0&&errno==EINTR);
 return result==child&&WIFEXITED(status)?WEXITSTATUS(status):-1;
}
#include "usefulness/live_records_control.h"
int main(int argc,char **argv) {
 if(argc!=6)return 2;bool native=!strcmp(argv[4],"native"),observed=!strcmp(argv[5],"observed"),counted=!strcmp(argv[5],"counted");int errors=0;
 rlimit limit{};if(getrlimit(RLIMIT_NOFILE,&limit))return 2;
 auto soft_before=limit.rlim_cur,hard_before=limit.rlim_max;
 // Function objects and removable observers each retain multiple descriptors.
 limit.rlim_max=std::max(limit.rlim_max,rlim_t(65536));limit.rlim_cur=limit.rlim_max;
 int limit_rc=setrlimit(RLIMIT_NOFILE,&limit);
 std::ofstream("/output/fd-limits.csv")<<"soft_before,hard_before,soft_after,hard_after,setrlimit_rc\n"<<soft_before<<','<<hard_before<<','<<limit.rlim_cur<<','<<limit.rlim_max<<','<<limit_rc<<'\n';
 if(limit_rc)return 2;
 auto input=llvm::MemoryBuffer::getFile(argv[1]);if(!input)return 2;auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed||!parsed->getAsArray())return 2;
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 2;
 std::ofstream sizes("/output/type-sizes.csv");sizes<<"type,bytes\n";
 for(const char *name:{"vm_area_struct","maple_node"}){int id=btf__find_by_name_kind(types,name,BTF_KIND_STRUCT);
  if(id>0)sizes<<name<<','<<btf__resolve_size(types,id)<<'\n';}sizes.close();
 std::ofstream timing("/output/switch.csv"),loads("/output/loads.csv"),coverage("/output/coverage.csv"),checks("/output/checks.csv"),bytes("/output/entry-bytes.csv"),journal("/output/entry-journal.csv");
 timing<<"step,operation,from,to,transport_rc,result,state,begin_ns,end_ns,duration_ns\n";
 loads<<"function,version,rc,duration_ns\n";coverage<<"module,function,installed,observed_selection\n";
 checks<<"check,result,expected,passed\n";bytes<<"phase,module,function,version,trace_address,word0,word1,target,matched,binding_dump\n";
 journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";
 auto check=[&](const char *name,int actual,int expected){bool ok=actual==expected;checks<<name<<','<<actual<<','<<expected<<','<<ok<<'\n';checks.flush();errors+=!ok;};
 std::set<std::string> selected={"account_system_time","arch_cpu_idle_exit","arch_cpu_idle_prepare","avg_vruntime","balance_push_set","calc_global_load","cputime_adjust","place_entity","post_init_entity_util_avg","rq_offline_fair","rq_online_fair","sched_cpu_starting","sd_degenerate","task_tick_stop","vruntime_eligible","group_balance_cpu"};
 if(const char *names=getenv("EV_OBSERVE_FUNCTION")){
  selected.clear();std::string list=names;size_t begin=0;
  while(begin<list.size()){auto end=list.find(',',begin);auto name=list.substr(begin,end-begin);
   if(!name.empty())selected.insert(name);if(end==std::string::npos)break;begin=end+1;}
 }
 std::vector<Candidate> ready;std::vector<std::pair<unsigned,std::string>> slots;
 std::ofstream attachments("/output/count-attachments.csv");attachments<<"function,version,slot,rc\n";
 std::vector<std::pair<unsigned,std::string>> counted_slots;
 std::string faulty_name,faulty_object,faulty_fields;
 Loaded manager;rt_entry_request r{};
 if(!native){manager=load(argv[2],nullptr,nullptr,"/output/manager");if(manager.fd<0)return 3;}
 for(auto &item:*parsed->getAsArray()) {
  auto *row=item.getAsObject();if(!row||row->getString("status")!="emitted")continue;
  Candidate c{};c.name=row->getString("function")->str();c.module=row->getString("module")->str();
  auto obj=row->getString("object")->str(),table=row->getString("fields")->str();auto next=row->getString("next_object"),nt=row->getString("next_fields");
  c.ip=*row->getObject("site")->getInteger("trace_address");unsigned index=ready.size();
  if(!native){ev_progress("load first "+c.name);auto begin=now_ns();c.first=ev_summary_load(obj.c_str(),c.name.c_str(),table.c_str(),"/output/"+c.name+"-first");loads<<c.name<<",1,"<<c.first.rc<<','<<now_ns()-begin<<'\n';
   ev_progress("load second "+c.name);begin=now_ns();c.second=ev_summary_load(next?next->str().c_str():obj.c_str(),c.name.c_str(),nt?nt->str().c_str():table.c_str(),"/output/"+c.name+"-second");loads<<c.name<<",2,"<<c.second.rc<<','<<now_ns()-begin<<'\n';
   if(c.first.rc||c.second.rc){++errors;close(c.first);close(c.second);continue;}
   int nid=btf__find_by_name_kind(types,c.name.c_str(),BTF_KIND_FUNC),id=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC),id2=btf__find_by_name_kind(bpf_object__btf(c.second.object),c.name.c_str(),BTF_KIND_FUNC);
   if(nid<=0||id<=0||id!=id2){++errors;close(c.first);close(c.second);continue;}
   c.entry={unsigned(nid),unsigned(id),unsigned(c.first.fd),unsigned(c.second.fd)};
   c.first_target=target(c.first,id,"/output/"+c.name+"-first");c.second_target=target(c.second,id,"/output/"+c.name+"-second");
  }
  if(observed&&selected.count(c.name))for(unsigned v=0;v<(native?1u:2u);++v){unsigned slot=v*RT_ENTRY_CAPACITY+index;
   int rc=attach_watch(argv[3],native?0:v?c.second.fd:c.first.fd,c.name,slot);
   check(("observer-"+c.name+"-"+std::to_string(v)).c_str(),rc,0);if(!rc)slots.push_back({slot,c.name});}
  if(getenv("EV_MERGE_OBSERVE")&&c.name=="is_mergeable_anon_vma")for(unsigned v=0;v<(native?1u:2u);++v)
   check("merge-observer",attach_merge(native?0:v?c.second.fd:c.first.fd,c.name,native?0:v+1),0);
  ev_progress("prepared "+c.name);
  coverage<<c.module<<','<<c.name<<','<<!native<<','<<(observed&&selected.count(c.name))<<'\n';ready.push_back(c);
 }
 ev_progress("prepared all "+std::to_string(ready.size()));
 btf__free(types);if(ready.empty()||ready.size()>RT_ENTRY_CAPACITY)return 4;
 // Prepare every body before adding removable call counters.
 if(counted)for(unsigned index=0;index<ready.size();++index){auto &c=ready[index];
  if(!selected.count(c.name))continue;
  for(unsigned v=0;v<(native?1u:2u);++v){unsigned slot=v*RT_ENTRY_CAPACITY+index;
   ev_progress("attach count "+c.name+" "+std::to_string(v));
   int rc=attach_count("/hits.o",native?0:v?c.second.fd:c.first.fd,c.name,slot);
   attachments<<c.name<<','<<(native?0:v+1)<<','<<slot<<','<<rc<<'\n';attachments.flush();check("count-observer",rc,0);if(!rc)counted_slots.push_back({slot,c.name});}
 }
 if(!native){r.count=ready.size();for(unsigned i=0;i<ready.size();++i)r.entries[i]=ready[i].entry;
  unsigned saved=r.entries[r.count-1].compiled_function;r.entries[r.count-1].compiled_function=0;
  int bad=measured_request(manager,r,timing,"invalid-function");check("invalid-function-refused",bad<0,1);check("invalid-function-inactive",r.state,-1);r.entries[r.count-1].compiled_function=saved;
  ev_progress("opening");
  check("open",measured_request(manager,r,timing,"open"),0);
  for(auto &c:ready){r.operation=5;r.probe_address=c.ip;check("read-native",request(manager,r,journal,"before-"+c.name),0);c.before[0]=r.probe_first;c.before[1]=r.probe_second;}
  auto badcode=load("/invalid.o",nullptr,nullptr,"/output/invalid");check("invalid-memory-rejected",badcode.rc<0,1);close(badcode);
  if(exists("/faulty.json")) {
   auto input=llvm::MemoryBuffer::getFile("/faulty.json");if(!input)return 5;
   auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed||!parsed->getAsObject())return 5;
   auto *fault=parsed->getAsObject();auto name=fault->getString("function"),obj=fault->getString("object"),table=fault->getString("fields");if(!name||!obj||!table)return 5;
   faulty_name=name->str();faulty_object=obj->str();faulty_fields=table->str();
   auto rejected=load(faulty_object.c_str(),faulty_name.c_str(),faulty_fields.c_str(),"/output/faulty-replacement");
   check("faulty-real-replacement-rejected",rejected.rc<0,1);close(rejected);
   check("faulty-replacement-preserves-native-state",r.state,0);
  }
 }
 auto switch_to=[&](unsigned version,const std::string &label){ev_progress("begin "+label);auto phase=current_phase;count_phase(0);if(!native){r.operation=1;r.from=r.state;r.to=version;check(label.c_str(),measured_request(manager,r,timing,label),0);}count_phase(phase);ev_progress("end "+label);};
 auto inspect=[&](int v,const char *phase){if(!native)for(auto &c:ready)errors+=!code(manager,r,journal,bytes,c,v,phase);};
 // A periodic userspace observer and a real BusyBox workload run during updates.
 ev_progress("concurrent work");
 count_phase(1);
 pid_t heartbeat=fork();if(!heartbeat){execl("/bench","bench","heartbeat",(char*)nullptr);_exit(127);}
 pid_t busy=fork();if(!busy){setpgid(0,0);freopen("/output/concurrent-workload.log","w",stdout);dup2(1,2);execl("/bin/busybox","busybox","sh","-c","i=0; while [ ! -e /tmp/concurrent-stop ]; do if [ -x /extra-bench ]; then /extra-bench /output/concurrent-extra-$i || exit $?; fi; /bin/busybox sh /workload || exit $?; echo EV_BLOCK_OK $i; i=$((i+1)); done",(char*)nullptr);_exit(127);}setpgid(busy,busy);
 std::unique_ptr<EvLiveRecords> live_records;
 if(exists("/live-records-bench")){
  switch_to(1,"live-record-start");live_records=std::make_unique<EvLiveRecords>(native,counted,ready,check);
  if(!live_records->start(native?0:r.state))return 8;
  live_records->send(EV_LR_STREAM,0,1048576);live_records->receive(EV_LR_STREAM_BEGIN,1,native?0:r.state,"stream-begin");
 }
 usleep(100000);
 for(unsigned i=0;i<12;++i){switch_to(getenv("EV_LOADED_KEEP_SECOND")?2:i%2+1,"loaded-switch-"+std::to_string(i));usleep(20000);}
 inspect(2,"after-loaded-switches");
 if(!native){r.operation=1;r.from=0;r.to=1;check("stale-update",measured_request(manager,r,timing,"stale-update"),-ESTALE);check("stale-preserves-second",r.state,2);}
 marker("/tmp/concurrent-stop",1);int status=0;waitpid(busy,&status,0);check("concurrent-workload",status,0);count_phase(0);
 if(live_records){live_records->receive(EV_LR_STREAM_DONE,2,native?0:r.state,"stream-done");
  if(getenv("EV_BALANCED_RECORDS"))live_records->balanced(manager,r,timing,journal,bytes,faulty_name,faulty_object,faulty_fields,switch_to);
  else live_records->controlled(manager,r,timing,journal,bytes,faulty_name,faulty_object,faulty_fields,switch_to);}
 // Refuse a new body while normal callers continue using an active resident.
 if(!native&&getenv("EV_LIVE_REFUSAL")&&!faulty_name.empty()) {
  auto resident=std::find_if(ready.begin(),ready.end(),[&](const Candidate &c){return c.name==faulty_name;});
  if(resident==ready.end()||!exists("/extra-bench"))return 7;
  unsigned index=resident-ready.begin();
  auto calls=[&](unsigned version,unsigned long long &value){
   value=0;if(hit_map<0)return -1;unsigned key=3*(RT_ENTRY_CAPACITY*2)+(version-1)*RT_ENTRY_CAPACITY+index;
   std::vector<__u64> per_cpu(libbpf_num_possible_cpus());int rc=bpf_map_lookup_elem(hit_map,&key,per_cpu.data());
   if(!rc)for(auto count:per_cpu)value+=count;return rc;
  };
  std::ofstream refused("/output/live-refusal.csv");refused<<"active_version,attempt,admission_rc,admission_ns,before_work_rc,after_work_rc,reported_state,entry_matched,counter_rc,after_window_calls\n";
  for(unsigned version=1;version<=2;++version){
   switch_to(version,"live-resident-"+std::to_string(version));inspect(version,"live-before");
   std::string base="/output/live-before-"+std::to_string(version);
   count_phase(3);int before=run_work(("/extra-bench "+base).c_str(),base+".log");count_phase(0);check("live-before-workload",before,0);
   for(unsigned attempt=0;attempt<3;++attempt){
    std::string label="live-faulty-"+std::to_string(version)+"-"+std::to_string(attempt);auto begin=now_ns();
    auto rejected=load(faulty_object.c_str(),faulty_name.c_str(),faulty_fields.c_str(),"/output/"+label);auto duration=now_ns()-begin;int admission=rejected.rc;
    check("live-candidate-refused",admission<0,1);close(rejected);
    bool matched=code(manager,r,journal,bytes,*resident,version,label);check("live-resident-entry",matched,1);check("live-resident-state",r.state,version);
    unsigned long long first=0,last=0;int counter=calls(version,first);std::string out="/output/live-after-"+std::to_string(version)+"-"+std::to_string(attempt);
    count_phase(3);int after=run_work(("/extra-bench "+out).c_str(),out+".log");count_phase(0);int end_counter=calls(version,last);
    check("live-after-workload",after,0);if(counted){check("live-call-counter",counter||end_counter,0);check("live-resident-called",last>first,1);}
    refused<<version<<','<<attempt<<','<<admission<<','<<duration<<','<<before<<','<<after<<','<<r.state<<','<<matched<<','<<(counter?counter:end_counter)<<',';
    if(!counter&&!end_counter)refused<<last-first;refused<<'\n';refused.flush();
   }
  }
 }
 // Alternating versions; all timed work has fixed operations and separate output.
 std::ofstream workloads("/output/workloads.csv");workloads<<"sequence,version,workload,begin_ns,end_ns,duration_ns,rc\n";
 std::ofstream job_calls("/output/workload-calls.csv");job_calls<<"sequence,workload,function,version,before,after,calls,lookup_rc\n";
 auto job_snapshot=[&](unsigned version,std::vector<unsigned long long> &counts){
  counts.assign(ready.size(),0);if(!counted)return 0;
  int cpus=libbpf_num_possible_cpus();if(cpus<1)return -1;std::vector<__u64> values(cpus);
  for(unsigned index=0;index<ready.size();++index){unsigned key=2*(RT_ENTRY_CAPACITY*2)+(native?0:version-1)*RT_ENTRY_CAPACITY+index;
   int rc=bpf_map_lookup_elem(hit_map,&key,values.data());if(rc)return rc;
   for(auto count:values)counts[index]+=count;
  }return 0;
 };
 unsigned sequence=0;
 for(unsigned round=0;round<(getenv("EV_ONE_WORKLOAD_ROUND")?1u:4u);++round)for(unsigned j=0;j<2;++j){unsigned v=((round%2)?1-j:j)+1;switch_to(v,"workload-version-"+std::to_string(sequence));
  std::vector<std::pair<std::string,std::string>> jobs={{"busybox","/bin/busybox sh /workload"},{"rr-workers","/scheduler-load"},{"syscalls-pipe","/bench simple"},{"cpu-accounting","/bench accounting"}};
  if(exists("/extra-bench"))jobs.push_back({"memory-mappings","/extra-bench /output/extra-"+std::to_string(sequence)});
  if(exists("/thread-bench"))jobs.push_back({"threaded-memory","/thread-bench /output/thread-"+std::to_string(sequence)});
  if(exists("/resource-bench"))jobs.push_back({"memory-resources","/resource-bench /output/resource-"+std::to_string(sequence)});
  if(exists("/records-bench"))jobs.push_back({"protected-records","/records-bench /output/records-"+std::to_string(sequence)});
  for(const auto &job:jobs){
   ev_progress("begin job "+job.first);
   bool count_job=counted&&(job.first=="protected-records"||getenv("EV_JOB_COUNTS"));std::vector<unsigned long long> before,after;
   if(count_job)check("job-counter-before",job_snapshot(v,before),0);
   count_phase(2);auto begin=now_ns();int rc=run_work(job.second.c_str(),"/output/work-"+std::to_string(sequence)+"-"+job.first+".log");auto end=now_ns();count_phase(0);
   if(count_job){int lookup=job_snapshot(v,after);check("job-counter-after",lookup,0);
    for(unsigned index=0;!lookup&&index<ready.size();++index)job_calls<<sequence<<','<<job.first<<','<<ready[index].name<<','<<(native?0:v)<<','<<before[index]<<','<<after[index]<<','<<after[index]-before[index]<<','<<lookup<<'\n';
    job_calls.flush();}
   workloads<<sequence<<','<<(native?0:v)<<','<<job.first<<','<<begin<<','<<end<<','<<end-begin<<','<<rc<<'\n';workloads.flush();check(job.first.c_str(),rc,0);ev_progress("end job "+job.first);
  }++sequence;
 }
 // Keep one application's address space alive while testing code restoration.
 if(exists("/lifecycle-bench")) {
  switch_to(2,"lifecycle-policy");int commands[2],reports[2];
  if(pipe(commands)||pipe(reports))return 6;
  pid_t worker=fork();if(worker<0)return 6;
  if(!worker){close(commands[1]);close(reports[0]);std::string in=std::to_string(commands[0]),out=std::to_string(reports[1]);execl("/lifecycle-bench","lifecycle-bench",in.c_str(),out.c_str(),(char*)nullptr);_exit(127);}
  close(commands[0]);close(reports[1]);bool rolled_back=false;
  std::ofstream state("/output/lifecycle.csv");state<<"phase,active_version,rollback_triggered,arena_before,arena_now,total_before,total_now,probe_errno,repair_errno,data_ok,remaining,original_limit,current_limit,operation_ns\n";
  for(unsigned phase=EV_LC_WARM;phase<=EV_LC_CLEANUP;++phase){
   char command='n';if(phase&&ev_lifecycle_transfer(commands[1],&command,1,1)){check("lifecycle-command",-1,0);break;}
   ev_lifecycle_sample sample{};int rc=ev_lifecycle_transfer(reports[0],&sample,sizeof(sample),0);check("lifecycle-report",rc,0);if(rc)break;
   check("lifecycle-phase",sample.phase,phase);check("lifecycle-data",sample.data_ok,1);
   state<<phase<<','<<(native?0:r.state)<<','<<rolled_back<<','<<sample.arena_before<<','<<sample.arena_now<<','<<sample.total_before<<','<<sample.total_now<<','<<sample.probe_errno<<','<<sample.repair_errno<<','<<sample.data_ok<<','<<sample.remaining<<','<<sample.original_limit<<','<<sample.current_limit<<','<<sample.operation_ns<<'\n';state.flush();
   if(phase==EV_LC_PRESSURE&&!native&&sample.probe_errno){r.operation=4;check("resource-failure-rollback",measured_request(manager,r,timing,"resource-failure-rollback"),0);inspect(0,"resource-restored");rolled_back=true;}
   if(phase==EV_LC_RECOVERED){check("lifecycle-limit-restored",sample.current_limit==sample.original_limit,1);check("lifecycle-recovered-allocation",sample.probe_errno,0);}
   if(phase==EV_LC_CLEANUP)check("lifecycle-vmas-released",sample.remaining,0);
  }
  close(commands[1]);close(reports[0]);waitpid(worker,&status,0);check("lifecycle-worker",status,0);
 }
 // Failed workload recovery changes bindings, not prior Linux memory effects.
 if(!native){switch_to(1,"before-failure");pid_t child=fork();if(!child){setpgid(0,0);execl("/bin/busybox","busybox","sleep","20",(char*)nullptr);_exit(127);}setpgid(child,child);kill(-child,SIGTERM);waitpid(child,&status,0);check("workload-failure-observed",WIFSIGNALED(status),1);
  r.operation=4;check("failure-rollback",measured_request(manager,r,timing,"failure-rollback"),0);inspect(0,"restored");
  count_phase(3);check("post-rollback-workload",run_work("/bin/busybox sh /workload","/output/recovery-workload.log"),0);
  if(getenv("EV_RECOVERY_EXTRA")&&exists("/extra-bench"))check("post-rollback-extra",run_work("/extra-bench /output/recovery-extra","/output/recovery-extra.log"),0);
  count_phase(0);r.operation=3;check("close",measured_request(manager,r,timing,"close"),0);
 }
 marker("/tmp/heartbeat-stop",1);waitpid(heartbeat,&status,0);check("heartbeat",status,0);
 detach_watches();std::ofstream spans("/output/spans.csv");spans<<"function,version,cpu,entries,total,omitted,unpaired,migrated,switched,entry_lost,sample,ns\n";
 if(decision_map>=0){std::ofstream counts("/output/decisions.csv");counts<<"key,cpu,entries\n";
  bpf_map_info info{};unsigned size=sizeof(info);int rc=bpf_obj_get_info_by_fd(decision_map,&info,&size);check("decision-map-info",rc,0);
  std::vector<__u64> values(libbpf_num_possible_cpus());
  for(unsigned key=0;!rc&&key<info.max_entries;++key){int lookup=bpf_map_lookup_elem(decision_map,&key,values.data());check("decision-map-read",lookup,0);if(lookup)continue;
   for(unsigned cpu=0;cpu<values.size();++cpu)counts<<key<<','<<cpu<<','<<values[cpu]<<'\n';}
  ::close(decision_map);
 }
 if(merge_map>=0){std::ofstream stats("/output/merge-stats.csv");stats<<"version,cpu,calls,read_failed,shared,unequal,shared_false,returned_true,populated_shared,populated_false,small_populated,small_false,large_populated,large_false,single_user,multi_user,single_false,multi_false,other_user\n";
  std::vector<ev_merge_stats> values(libbpf_num_possible_cpus());for(unsigned v=0;v<3;++v){if(bpf_map_lookup_elem(merge_map,&v,values.data())){++errors;continue;}
   for(unsigned cpu=0;cpu<values.size();++cpu){auto &s=values[cpu];stats<<v<<','<<cpu<<','<<s.calls<<','<<s.read_failed<<','<<s.shared<<','<<s.unequal<<','<<s.shared_false<<','<<s.returned_true<<','<<s.populated_shared<<','<<s.populated_false<<','<<s.small_populated<<','<<s.small_false<<','<<s.large_populated<<','<<s.large_false<<','<<s.single_user<<','<<s.multi_user<<','<<s.single_false<<','<<s.multi_false<<','<<s.other_user<<'\n';}}
  ::close(merge_map);
 }
 if(hit_map>=0){std::ofstream counts("/output/hits.csv");counts<<"function,version,phase,cpu,entries\n";std::vector<__u64> values(libbpf_num_possible_cpus());
  for(auto &slot:counted_slots)for(unsigned phase=0;phase<4;++phase){unsigned key=phase*(RT_ENTRY_CAPACITY*2)+slot.first;
   if(bpf_map_lookup_elem(hit_map,&key,values.data())){++errors;continue;}
   for(unsigned cpu=0;cpu<values.size();++cpu)counts<<slot.second<<','<<(native?0:slot.first/RT_ENTRY_CAPACITY+1)<<','<<phase<<','<<cpu<<','<<values[cpu]<<'\n';}
  ::close(hit_map);::close(phase_map);
 }
 if(samples>=0){std::vector<rt_cell_samples> data(libbpf_num_possible_cpus());for(auto &slot:slots){unsigned key=slot.first;if(bpf_map_lookup_elem(samples,&key,data.data())){++errors;continue;}
  for(unsigned cpu=0;cpu<data.size();++cpu){auto &d=data[cpu];for(unsigned i=0;i<std::max(1u,std::min(d.count,unsigned(RT_CELL_TIMING_SAMPLES)));++i){spans<<slot.second<<','<<(native?0:key/RT_ENTRY_CAPACITY+1)<<','<<cpu<<','<<d.entries<<','<<d.total<<','<<d.omitted<<','<<d.unpaired<<','<<d.migrated<<','<<d.switched<<','<<d.entry_lost<<',';if(d.count)spans<<i<<','<<d.duration[i];else spans<<',';spans<<'\n';}}}::close(samples);}
 if(state_map>=0){std::ofstream states("/output/state-spans.csv");states<<"version,relation,merge_next,returned_true,cpu,total,omitted,sample,ns\n";
  std::vector<rt_cell_samples> data(libbpf_num_possible_cpus());
  for(unsigned key=0;key<EV_MEMORY_STATE_SLOTS;++key){if(bpf_map_lookup_elem(state_map,&key,data.data())){++errors;continue;}
   unsigned state=key%EV_MEMORY_STATES;
   for(unsigned cpu=0;cpu<data.size();++cpu){auto &d=data[cpu];if(!d.total)continue;
    for(unsigned i=0;i<d.count&&i<RT_CELL_TIMING_SAMPLES;++i)states<<(native?0:key/EV_MEMORY_STATES+1)<<','<<state/4<<','<<((state/2)%2)<<','<<state%2<<','<<cpu<<','<<d.total<<','<<d.omitted<<','<<i<<','<<d.duration[i]<<'\n';}}
  ::close(state_map);::close(span_phase_map);
 }
 for(auto &c:ready){close(c.first);close(c.second);}close(manager);
 std::ofstream("/output/summary.json")<<"{\"functions\":"<<ready.size()<<",\"native\":"<<native<<",\"observed\":"<<observed<<",\"errors\":"<<errors<<"}\n";return errors?1:0;
}
