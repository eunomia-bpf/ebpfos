// SPDX-License-Identifier: GPL-2.0-only
// Evaluation transport; the included runtime is recovered from a frozen build.
#define main ev_existing_runtime_main
#include "../rt-live/ondemand_switch.cpp"
#undef main
#include "usefulness/protected_stream.h"
#include <algorithm>
#include <time.h>

static uint64_t clock_ns(){timespec t{};clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*1000000000ULL+t.tv_nsec;}
struct Watch {bpf_object *object;std::vector<bpf_link*> links;};
static std::vector<Watch> watches;static int hit_map=-1,phase_map=-1,decision_map=-1;
static int attach_count(const char *path,int fd,const std::string &name,unsigned slot){
 auto *obj=bpf_object__open_file(path,nullptr);int rc=libbpf_get_error(obj);if(rc)return rc;
 auto *hits=bpf_object__find_map_by_name(obj,"hits"),*phase=bpf_object__find_map_by_name(obj,"phase"),*decisions=bpf_object__find_map_by_name(obj,"decisions");
 if(hit_map>=0)rc=bpf_map__reuse_fd(hits,hit_map);if(!rc&&phase_map>=0)rc=bpf_map__reuse_fd(phase,phase_map);if(!rc&&decision_map>=0)rc=bpf_map__reuse_fd(decisions,decision_map);
 bpf_map *m;bpf_object__for_each_map(m,obj){size_t size=0;auto *data=bpf_map__initial_value(m,&size);if(data&&bpf_map__is_internal(m)&&size==sizeof(slot))rc=bpf_map__set_initial_value(m,&slot,size);}
 bpf_program *p;bpf_object__for_each_program(p,obj)if(!rc)rc=bpf_program__set_attach_target(p,fd,name.c_str());
 if(!rc)rc=bpf_object__load(obj);Watch w{obj,{}};
 if(!rc)bpf_object__for_each_program(p,obj){auto *link=bpf_program__attach(p);rc=libbpf_get_error(link);if(rc)break;w.links.push_back(link);}
 if(rc){for(auto *link:w.links)bpf_link__destroy(link);bpf_object__close(obj);return rc;}
 if(hit_map<0)hit_map=dup(bpf_map__fd(hits));if(phase_map<0)phase_map=dup(bpf_map__fd(phase));if(decision_map<0)decision_map=dup(bpf_map__fd(decisions));watches.push_back(w);return 0;
}
static void count_phase(unsigned phase){if(phase_map>=0){unsigned key=0;bpf_map_update_elem(phase_map,&key,&phase,BPF_ANY);}}
static int run_work(const char *command,const std::string &path){
 pid_t child=fork();if(child<0)return -1;if(!child){if(!freopen(path.c_str(),"w",stdout))_exit(126);dup2(1,2);execl("/bin/busybox","busybox","sh","-c",command,(char*)0);_exit(127);}
 int status=0;pid_t rc;do{rc=waitpid(child,&status,0);}while(rc<0&&errno==EINTR);return rc==child&&WIFEXITED(status)?WEXITSTATUS(status):-1;
}
int main(int argc,char **argv){
 if(argc!=6)return 2;bool native=!strcmp(argv[4],"native"),counted=!strcmp(argv[5],"counted");int errors=0;
 rlimit limit{};if(getrlimit(RLIMIT_NOFILE,&limit))return 2;limit.rlim_cur=limit.rlim_max;if(setrlimit(RLIMIT_NOFILE,&limit))return 2;
 std::ofstream checks("/output/checks.csv");checks<<"check,result,expected,passed\n";
 auto check=[&](const std::string &label,int actual,int expected){bool ok=actual==expected;checks<<label<<','<<actual<<','<<expected<<','<<ok<<'\n';checks.flush();errors+=!ok;};
 auto input=llvm::MemoryBuffer::getFile(argv[1]);if(!input)return 3;auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed||!parsed->getAsArray()||parsed->getAsArray()->size()!=1)return 3;
 auto *row=(*parsed->getAsArray())[0].getAsObject();Candidate c{};c.name=row->getString("function")->str();c.module=row->getString("module")->str();c.ip=*row->getObject("site")->getInteger("trace_address");
 std::ofstream journal("/output/journal.csv"),patches("/output/entry-bytes.csv"),events("/output/requests.csv"),loads("/output/loads.csv");
 journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";patches<<"phase,module,function,version,trace_address,word0,word1,target,matched,binding_dump\n";
 events<<"trial,kind,from,to,result,state,begin_ns,end_ns,duration_ns\n";loads<<"function,version,rc,duration_ns\n";
 Loaded manager;rt_entry_request r{};
 auto measured=[&](unsigned operation,unsigned from,unsigned to,int trial,const std::string &kind){
  unsigned phase=1;count_phase(0);auto begin=clock_ns();int rc=0;
  if(!native){r.operation=operation;r.from=from;r.to=to;rc=request(manager,r,journal,kind+"-"+std::to_string(trial));}
  auto end=clock_ns();count_phase(phase);events<<trial<<','<<kind<<','<<from<<','<<to<<','<<rc<<','<<(native?0:r.state)<<','<<begin<<','<<end<<','<<end-begin<<'\n';events.flush();return rc;
 };
 if(!native){
  manager=load(argv[2],nullptr,nullptr,"/output/manager");check("manager",manager.rc,0);if(manager.rc)return 4;
  for(unsigned v=1;v<=2;++v){auto begin=clock_ns();auto object=row->getString(v==1?"object":"next_object"),table=row->getString(v==1?"fields":"next_fields");
   auto loaded=load(object->str().c_str(),c.name.c_str(),table->str().c_str(),"/output/body-"+std::to_string(v));loads<<c.name<<','<<v<<','<<loaded.rc<<','<<clock_ns()-begin<<'\n';check("healthy-load",loaded.rc,0);if(loaded.rc)return 4;
   if(v==1)c.first=loaded;else c.second=loaded;
  }
  auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 4;
  int native_id=btf__find_by_name_kind(types,c.name.c_str(),BTF_KIND_FUNC),first=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC),second=btf__find_by_name_kind(bpf_object__btf(c.second.object),c.name.c_str(),BTF_KIND_FUNC);btf__free(types);
  if(native_id<=0||first<=0||first!=second)return 4;
  c.first_target=target(c.first,first,"/output/body-1");c.second_target=target(c.second,second,"/output/body-2");
  r.count=1;r.entries[0]={unsigned(native_id),unsigned(first),unsigned(c.first.fd),unsigned(c.second.fd)};
  check("open",measured(0,0,0,-1,"open"),0);
  r.operation=5;r.probe_address=c.ip;check("native-prefix-read",request(manager,r,journal,"native-prefix"),0);c.before[0]=r.probe_first;c.before[1]=r.probe_second;
 }
 if(counted)for(unsigned v=0;v<(native?1u:2u);++v)check("attach-count",attach_count(argv[3],native?0:v?c.second.fd:c.first.fd,c.name,v*RT_ENTRY_CAPACITY),0);
 if(!native){check("initial-select",measured(1,0,1,-1,"initial-select"),0);check("initial-entry",code(manager,r,journal,patches,c,1,"initial"),1);}
 struct Worker{pid_t pid;int command,report;};std::vector<Worker> workers;
 std::ofstream samples("/output/worker-states.csv");samples<<"phase,worker,pid,arena,begin_ns,end_ns,updates,cow_checks,checksum,locked_kb,remaining,data_ok,cpu_begin,cpu_end\n";
 auto receive=[&](Worker &w,unsigned phase){ev_stream_sample s{};check("worker-report",ev_lifecycle_transfer(w.report,&s,sizeof(s),0),0);check("worker-phase",s.phase,phase);check("worker-pid",s.pid==uint64_t(w.pid),1);check("worker-data",s.data_ok,1);
  samples<<s.phase<<','<<s.worker<<','<<s.pid<<','<<s.arena<<','<<s.begin_ns<<','<<s.end_ns<<','<<s.updates<<','<<s.cow_checks<<','<<s.checksum<<','<<s.locked_kb<<','<<s.remaining<<','<<s.data_ok<<','<<s.cpu_begin<<','<<s.cpu_end<<'\n';samples.flush();return s;};
 const char *locked=getenv("EV_STREAM_LOCKED")?"1":"0";
 for(unsigned i=0;i<4;++i){int in[2],out[2];if(pipe(in)||pipe(out))return 5;pid_t pid=fork();if(pid<0)return 5;
  if(!pid){close(in[1]);close(out[0]);std::string cpu=std::to_string(i),commands=std::to_string(in[0]),reports=std::to_string(out[1]);execl("/ld-linux-x86-64.so.2","ld-linux-x86-64.so.2","--library-path","/","/stream-worker",cpu.c_str(),commands.c_str(),reports.c_str(),locked,(char*)0);_exit(127);}
  close(in[0]);close(out[1]);workers.push_back({pid,in[1],out[0]});
 }
 for(auto &w:workers)receive(w,1);count_phase(1);
 for(auto &w:workers){char go='g';check("worker-go",ev_lifecycle_transfer(w.command,&go,1,1),0);}for(auto &w:workers)receive(w,2);
 auto fault_input=llvm::MemoryBuffer::getFile("/faulty.json");if(!fault_input)return 5;auto fault_json=llvm::json::parse((*fault_input)->getBuffer());auto *fault=fault_json->getAsObject();
 std::ofstream refused("/output/refusals.csv");refused<<"trial,active_version,admission_rc,begin_ns,end_ns,entry_matched,reported_state,work_begin_ns,work_end_ns,active_calls_before,active_calls_after,inactive_calls_before,inactive_calls_after\n";
 auto calls=[&](unsigned version){uint64_t total=0;if(!counted)return total;unsigned key=RT_ENTRY_CAPACITY*2+(version-1)*RT_ENTRY_CAPACITY;std::vector<__u64> values(libbpf_num_possible_cpus());check("counter-snapshot",bpf_map_lookup_elem(hit_map,&key,values.data()),0);for(auto n:values)total+=n;return total;};
 unsigned selected=1;
 usleep(100000);
 for(unsigned trial=0;trial<32;++trial){bool change=trial%2;unsigned next=change?3-selected:selected;std::string kind=change?"retarget":"unchanged";
  check(kind,measured(1,selected,next,trial,kind),0);selected=next;if(!native)check("selected-entry",code(manager,r,journal,patches,c,selected,"trial-"+std::to_string(trial)),1);
  bool waited=false;
  if(!native&&(trial==4||trial==6)){auto begin=clock_ns();auto bad=load(fault->getString("object")->str().c_str(),fault->getString("function")->str().c_str(),fault->getString("fields")->str().c_str(),"/output/faulty-"+std::to_string(trial));auto end=clock_ns();check("faulty-refused",bad.rc,-EACCES);int rc=bad.rc;close(bad);bool match=code(manager,r,journal,patches,c,selected,"refusal-"+std::to_string(trial));check("refusal-entry",match,1);check("refusal-state",r.state,selected);auto work_begin=clock_ns(),before=calls(selected),inactive_before=calls(3-selected);usleep(20000);auto after=calls(selected),inactive_after=calls(3-selected),work_end=clock_ns();waited=true;
   refused<<trial<<','<<selected<<','<<rc<<','<<begin<<','<<end<<','<<match<<','<<r.state<<','<<work_begin<<','<<work_end<<',';
   if(counted)refused<<before;refused<<',';if(counted)refused<<after;refused<<',';if(counted)refused<<inactive_before;refused<<',';if(counted)refused<<inactive_after;refused<<'\n';refused.flush();}
  if(!waited)usleep(20000);
 }
 if(!native){unsigned stale=3-selected;check("stale",measured(1,stale,stale,32,"stale"),-ESTALE);check("stale-state",r.state,selected);}
 check("restore-native",measured(4,selected,0,33,"restore-native"),0);if(!native)check("restored-entry",code(manager,r,journal,patches,c,0,"restored"),1);
 usleep(100000);
 for(auto &w:workers){char stop='s';check("worker-stop",ev_lifecycle_transfer(w.command,&stop,1,1),0);}
 uint64_t updates=0,copies=0;
 for(auto &w:workers){auto s=receive(w,3);updates+=s.updates;copies+=s.cow_checks;check("worker-freed",s.remaining,0);check("worker-unlocked",s.locked_kb,0);close(w.command);close(w.report);int status=0;check("worker-wait",waitpid(w.pid,&status,0)==w.pid,1);check("worker-exit",status,0);}
 std::ofstream jobs("/output/workloads.csv");jobs<<"sequence,version,workload,begin_ns,end_ns,duration_ns,rc\n";
 for(unsigned v=1;v<=2;++v){if(!native)check("fixed-select",measured(1,v==1?0:1,v,40+v,"fixed-select"),0);
  for(auto job:std::vector<std::pair<std::string,std::string>>{{"busybox","/bin/busybox sh /workload"},{"rr-workers","/scheduler-load"},{"syscalls-pipe","/bench simple"},{"cpu-accounting","/bench accounting"}}){auto begin=clock_ns();int rc=run_work(job.second.c_str(),"/output/work-"+std::to_string(v)+"-"+job.first+".log");auto end=clock_ns();check(job.first,rc,0);jobs<<v<<','<<(native?0:v)<<','<<job.first<<','<<begin<<','<<end<<','<<end-begin<<','<<rc<<'\n';}
 }
 if(!native){check("final-restore",measured(4,2,0,44,"final-restore"),0);check("final-entry",code(manager,r,journal,patches,c,0,"final"),1);check("close",measured(3,0,0,45,"close"),0);}
 if(counted){std::ofstream hits("/output/hits.csv"),decisions("/output/decisions.csv");hits<<"version,phase,cpu,entries\n";decisions<<"key,cpu,entries\n";std::vector<__u64> values(libbpf_num_possible_cpus());
  for(unsigned v=0;v<(native?1u:2u);++v)for(unsigned phase=0;phase<4;++phase){unsigned key=phase*(RT_ENTRY_CAPACITY*2)+v*RT_ENTRY_CAPACITY;check("read-hits",bpf_map_lookup_elem(hit_map,&key,values.data()),0);for(unsigned cpu=0;cpu<values.size();++cpu)hits<<(native?0:v+1)<<','<<phase<<','<<cpu<<','<<values[cpu]<<'\n';}
  for(unsigned key=0;key<513;++key){check("read-decisions",bpf_map_lookup_elem(decision_map,&key,values.data()),0);for(unsigned cpu=0;cpu<values.size();++cpu)decisions<<key<<','<<cpu<<','<<values[cpu]<<'\n';}
 }
 std::ofstream misses("/output/observer-misses.csv");misses<<"program_id,recursion_misses\n";
 for(auto &w:watches){bpf_program *p;bpf_object__for_each_program(p,w.object){bpf_prog_info info{};unsigned size=sizeof(info);if(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&info,&size))misses<<info.id<<','<<info.recursion_misses<<'\n';}for(auto *link:w.links)bpf_link__destroy(link);bpf_object__close(w.object);}
 std::ofstream("/output/summary.json")<<"{\"native\":"<<native<<",\"counted\":"<<counted<<",\"errors\":"<<errors<<",\"workers\":4,\"updates\":"<<updates<<",\"cow_checks\":"<<copies<<"}\n";
 close(c.first);close(c.second);close(manager);return errors?1:0;
}
