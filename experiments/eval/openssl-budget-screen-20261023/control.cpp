// SPDX-License-Identifier: GPL-2.0-only
#define main wk_archived_stream_main
#include "stream-control.cpp"
#undef main
#include <array>
#include <memory>
#include <set>
#include <linux/perf_event.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>

static std::string text(const std::string &path) {
 std::ifstream in(path,std::ios::binary);if(!in)fail(path.c_str());
 return std::string(std::istreambuf_iterator<char>(in),{});
}
static int child_counter(pid_t pid) {
 perf_event_attr attr={};attr.type=PERF_TYPE_SOFTWARE;attr.size=sizeof(attr);
 attr.config=PERF_COUNT_SW_TASK_CLOCK;attr.disabled=1;attr.inherit=1;
 int fd=syscall(SYS_perf_event_open,&attr,pid,-1,-1,PERF_FLAG_FD_CLOEXEC);
 if(fd<0)fail("child task-clock");return fd;
}
struct component {
 bpf_object *base=nullptr,*manager=nullptr,*provider=nullptr;
 int target=-1,owned=-1,manager_fd=-1,manager_map=-1,btf_id=-1;
 unsigned worker,arm,version=1;bool proposed;std::string label;std::ofstream &transitions;
 struct rt_sha_manager_state state={};
 component(unsigned w,unsigned a,std::ofstream &log,bool managed=true):worker(w),arm(a),proposed(a!=0),
  label(std::string(a==0?"original-":a==1?"unchanged-":"proposal-")+std::to_string(w)),transitions(log) {
  base=load("/base.o",label.c_str());auto *program=bpf_object__find_program_by_name(base,"wk_sha_entry");
  if(!program)fail("SHA entry");target=bpf_program__fd(program);owned=state_map(base,sizeof(wk_sha_owner));
  if(owned<0)fail("SHA owner");if(fcntl(target,F_SETFD,0)||fcntl(owned,F_SETFD,0))fail("delegate descriptors");
  if(!managed)return;
  btf_id=btf__find_by_name_kind(bpf_object__btf(base),"rt_sha_apply",BTF_KIND_FUNC);if(btf_id<=0)fail("export BTF");
  manager=load("/manager.o",("manager-"+label).c_str());program=bpf_object__find_program_by_name(manager,"rt_sha_manager");
  if(!program)fail("SHA manager");manager_fd=bpf_program__fd(program);manager_map=state_map(manager,sizeof(state));if(manager_map<0)fail("manager state");
  std::ifstream in("/required.bin",std::ios::binary);in.read((char *)&state.required,sizeof(state.required));if(!in)fail("required contract");
 }
 std::vector<char> snapshot(){std::vector<char> bytes(sizeof(wk_sha_owner));if(bpf_map_lookup_elem(owned,&zero,bytes.data()))fail("owner snapshot");return bytes;}
 unsigned calls(){auto bytes=snapshot();wk_sha_owner value;memcpy(&value,bytes.data(),sizeof(value));return value.calls;}
 unsigned map_id(){bpf_map_info info={};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(owned,&info,&size))fail("owner identity");return info.id;}
 int operation(unsigned op) {
  rt_sha_command command={op,0};auto begin=now();invoke(manager_fd,&command,sizeof(command));
  if(bpf_map_lookup_elem(manager_map,&zero,&state))fail("manager read");
  transitions<<worker<<','<<(arm==0?"original":arm==1?"unchanged":"proposal")<<','<<op<<','<<now()-begin<<','<<command.result<<'\n';
  return command.result;
 }
 void publish(unsigned variant) {
  auto before=snapshot();
  provider=bpf_object__open_file(variant==1?"/unchanged.o":"/proposal.o",nullptr);if(libbpf_get_error(provider))fail("proposal open");
  auto *program=bpf_object__find_program_by_name(provider,"rt_sha_apply");
  if(!program||bpf_program__set_attach_target(program,target,"rt_sha_apply"))fail("proposal target");
  auto *map=bpf_object__find_map_by_name(provider,".bss");if(!map||bpf_map__reuse_fd(map,owned)||bpf_object__prepare(provider))fail("proposal prepare");
  static char log[16<<20];memset(log,0,sizeof(log));
  state.description={(unsigned)bpf_program__type(program),bpf_program__flags(program),(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(provider)),bpf_program__func_info_cnt(program),sizeof(log),4,(unsigned long long)log};
  if(state.description.instructions>8192||state.description.functions>64)fail("manager buffers");
  memcpy(state.instructions,bpf_program__insns(program),state.description.instructions*sizeof(bpf_insn));
  memcpy(state.functions,bpf_program__func_info(program),state.description.functions*sizeof(bpf_func_info));
  state.attachment={bpf_program__expected_attach_type(program),(unsigned)btf_id,(unsigned)target};state.target_fd=target;state.target_btf_id=btf_id;
  std::ifstream in("/candidate.bin",std::ios::binary);in.read((char *)&state.candidate,sizeof(state.candidate));if(!in)fail("candidate contract");
  if(bpf_map_update_elem(manager_map,&zero,&state,BPF_ANY))fail("manager write");
  for(unsigned op:{0U,1U,2U})if(operation(op)<0)fail("proposal publication");
  std::ofstream("/output/"+label+"-verifier-"+std::to_string(variant)+".log")<<log;
  auto after=snapshot();if(before!=after)fail("publication changed SHA owner");version=variant+1;
  for(auto item:{std::make_pair("before",&before),std::make_pair("after",&after)}){std::ofstream file("/output/state-"+label+"-"+std::to_string(variant)+"-"+item.first+".bin",std::ios::binary);file.write(item.second->data(),item.second->size());}
 }
 ~component(){if(provider){for(unsigned op:{3U,4U})if(operation(op))fail("restore original");bpf_object__close(provider);}if(manager)bpf_object__close(manager);if(base)bpf_object__close(base);}
 static constexpr unsigned zero=0;
};

int main(int argc,char **argv){
 auto controller_begin=now();if(argc!=8)return 2;std::string mode=argv[1];unsigned copy=std::stoul(argv[2]),count=std::stoul(argv[3]);unsigned long long prefix_cost=std::stoull(argv[4]),history=std::stoull(argv[5]),allowance=std::stoull(argv[6]);unsigned screen_enabled=std::stoul(argv[7]);if(screen_enabled>1)return 2;
 if((mode!="agent"&&mode!="control"&&mode!="native")||(copy!=1&&copy!=2)||count!=3072)return 2;
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(0,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))fail("controller affinity");
 {std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";}usleep(2000000);
 if(text("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n"||sysconf(_SC_NPROCESSORS_ONLN)!=8)fail("eight CPUs and HPET");
 std::ofstream transitions("/output/transitions.csv");transitions<<"worker,owner_arm,operation,elapsed_ns,result\n";
 std::array<std::array<std::unique_ptr<component>,16>,3> parts;
 std::ofstream owners("/output/owners.csv");owners<<"worker,owner_arm,map_id,cpu\n";std::set<unsigned> identities;
 for(unsigned pos=0;pos<16;++pos){unsigned worker=copy==1?pos:15-pos;
  for(unsigned n=0;n<(mode=="agent"?3U:mode=="control"?1U:0U);++n){unsigned arm=mode=="agent"&&copy==2?2-n:n;parts[arm][worker]=std::make_unique<component>(worker,arm,transitions);auto *p=parts[arm][worker].get();if(!identities.insert(p->map_id()).second)fail("private owner");owners<<worker<<','<<arm<<','<<p->map_id()<<','<<worker%8<<'\n';}
 }owners.close();
 std::ofstream jobs("/output/jobs.csv"),batches("/output/batches.csv");
 jobs<<"stage,size,owner_arm,block,ordinal,worker,compiled,version,digest,input_bytes,initializations,source_blocks,commands,failures,task_clock_ns\n";
 batches<<"stage,size,owner_arm,block,ordinal,batch_ns,jobs,task_clock_ns,job_ns\n";
 auto batch=[&](const std::string &stage,unsigned bytes,unsigned arm,unsigned block,unsigned ordinal){
  bool compiled=mode!="native";int release[2];if(pipe(release))fail("release pipe");std::array<pid_t,16> children={};std::array<int,16> counters={};std::array<unsigned long long,16> cpus={};auto begin=now();
  for(unsigned slot=0;slot<16;++slot){unsigned worker=copy==1?slot:15-slot;auto *p=compiled?parts[arm][worker].get():nullptr;unsigned version=p?p->version:3;
   children[slot]=fork();if(children[slot]<0)fail("fork");if(!children[slot]){close(release[1]);cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(worker%8,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))_exit(92);char token;if(::read(release[0],&token,1)!=1)_exit(93);close(release[0]);std::string path="/output/job-"+std::to_string(worker);int fd=open((path+".digest").c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(94);close(fd);
    setenv("OPENSSL_CONF","/dev/null",1);setenv("WK_SHA_MODE",compiled?"compiled":"native",1);setenv("WK_SHA_PROGRAM_FD",std::to_string(p?p->target:-1).c_str(),1);setenv("WK_SHA_MAP_FD",std::to_string(p?p->owned:-1).c_str(),1);setenv("WK_SHA_VERSION",std::to_string(version).c_str(),1);setenv("WK_SHA_RECEIPT",(path+".receipt").c_str(),1);std::string input="/input-"+std::to_string(bytes);execl("/ld.so","ld.so","--library-path","/","/openssl","dgst","-sha256","-provider-path","/","-provider","wksha","-propquery","provider=wksha",input.c_str(),nullptr);_exit(95);
   }
  }
  for(unsigned slot=0;slot<16;++slot){counters[slot]=child_counter(children[slot]);if(ioctl(counters[slot],PERF_EVENT_IOC_ENABLE,0))fail("enable child counter");}
  close(release[0]);const char tokens[16]={1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1};if(write(release[1],tokens,16)!=16)fail("release");close(release[1]);for(auto pid:children){int status=0;if(waitpid(pid,&status,0)!=pid||status)fail("OpenSSL job");}auto elapsed=now()-begin;unsigned long long sum=0;
  for(unsigned slot=0;slot<16;++slot){if(::read(counters[slot],&cpus[slot],sizeof(cpus[slot]))!=ssize_t(sizeof(cpus[slot])))fail("child counter read");close(counters[slot]);sum+=cpus[slot];}
  batches<<stage<<','<<bytes<<','<<arm<<','<<block<<','<<ordinal<<','<<elapsed<<",16,"<<sum<<','<<elapsed/16<<'\n';batches.flush();auto expected=text("/input-"+std::to_string(bytes)+".sha256");
  for(unsigned slot=0;slot<16;++slot){unsigned worker=copy==1?slot:15-slot;std::string path="/output/job-"+std::to_string(worker),digest=text(path+".digest");while(!digest.empty()&&(digest.back()=='\n'||digest.back()=='\r'))digest.pop_back();digest=digest.substr(digest.find_last_of(' ')+1);if(digest!=expected)fail("SHA digest differs");unsigned version=compiled?parts[arm][worker]->version:3,actual=99;unsigned long long input=0,inits=0,blocks=0,commands=0,failures=0;
   std::ifstream in(path+".receipt");std::string line;getline(in,line);getline(in,line);std::replace(line.begin(),line.end(),',',' ');std::istringstream fields(line);fields>>actual>>input>>inits>>blocks>>commands>>failures;unsigned chunk=version==3?128:16;unsigned long long expected_commands=(bytes/64+chunk-1)/chunk+3;
   if(!fields||actual!=unsigned(compiled)||input!=bytes||inits!=2||blocks!=bytes/64+1+(bytes%64>=56)||commands!=expected_commands||failures)fail("provider receipt");
   jobs<<stage<<','<<bytes<<','<<arm<<','<<block<<','<<ordinal<<','<<worker<<','<<compiled<<','<<version<<','<<digest<<','<<input<<','<<inits<<','<<blocks<<','<<commands<<','<<failures<<','<<cpus[slot]<<'\n';jobs.flush();unlink((path+".receipt").c_str());unlink((path+".digest").c_str());
  }
 };
 unsigned arms=mode=="agent"?3:1;
 for(unsigned bytes:{0U,1U,55U,56U,63U,64U,65U,4096U})for(unsigned arm=0;arm<arms;++arm)batch("before",bytes,arm,0,arm);
 if(mode=="agent")for(unsigned arm=1;arm<3;++arm)for(auto &p:parts[arm])p->publish(arm);
 if(mode=="control")for(auto &p:parts[0])p->publish(1);
 for(unsigned bytes:{0U,1U,55U,56U,63U,64U,65U,4096U})for(unsigned arm=0;arm<arms;++arm)batch("boundary",bytes,arm,0,arm);
 bool screened_out=false;unsigned sampled_blocks=0;unsigned long long screen_wall_ns=0,calibration_begin=now();
 if(mode=="agent"){
  const std::array<std::array<unsigned,3>,6> orders={{{0,1,2},{1,2,0},{2,0,1},{0,2,1},{2,1,0},{1,0,2}}};
  for(unsigned block=0;block<32;++block){auto order=orders[block%6];if(copy==2)std::reverse(order.begin(),order.end());for(unsigned ordinal=0;ordinal<3;++ordinal)batch("calibration",1U<<20,order[ordinal],block,ordinal);sampled_blocks=block+1;
   if(screen_enabled&&block==7){auto sampled_ns=now()-calibration_begin,prefix_ns=prefix_cost+now()-controller_begin,before=now();pid_t pid=fork();if(pid<0)fail("screen fork");
    if(!pid){int fd=open("/output/screen.csv",O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(96);close(fd);execl("/screen","screen","/output/batches.csv",std::to_string(prefix_ns).c_str(),std::to_string(count*16ULL).c_str(),std::to_string(allowance).c_str(),std::to_string(sampled_ns).c_str(),nullptr);_exit(97);}
    int status=0;if(waitpid(pid,&status,0)!=pid||status)fail("screen result");screen_wall_ns=now()-before;std::ifstream in("/output/screen.csv");std::string line;getline(in,line);getline(in,line);unsigned advance=std::stoul(line.substr(0,line.find(',')));if(advance>1)fail("screen verdict");if(!advance){screened_out=true;break;}
   }
  }
 }
 bool keep=false;
 if(mode=="agent"){
  auto qualification=now()-controller_begin;auto before=now();
  if(!screened_out){pid_t pid=fork();if(pid<0)fail("selector fork");if(!pid){int fd=open("/output/decision.csv",O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(96);close(fd);execl("/select","select","/output/batches.csv",std::to_string(prefix_cost+qualification).c_str(),std::to_string(history).c_str(),std::to_string(count*16ULL).c_str(),std::to_string(allowance).c_str(),nullptr);_exit(97);}int status=0;if(waitpid(pid,&status,0)!=pid||status)fail("selector result");std::ifstream in("/output/decision.csv");std::string line;getline(in,line);getline(in,line);keep=std::stoul(line.substr(0,line.find(',')));}
  std::ofstream("/output/outcome.csv")<<"screen_enabled,screened_out,sampled_blocks,full_decision_available,keep,screen_wall_ns\n"<<screen_enabled<<','<<screened_out<<','<<sampled_blocks<<','<<!screened_out<<','<<keep<<','<<screen_wall_ns<<'\n';
  std::ofstream("/output/decision-cost.csv")<<"prefix_ns,qualification_ns,decision_finalize_wall_ns,boot_before_main_excluded\n"<<prefix_cost<<','<<qualification<<','<<now()-before<<",1\n";
  std::ofstream live("/output/live-publication.csv");live<<"worker,keep,map_before,map_after,calls_before,calls_after,state_equal\n";
  for(unsigned worker=0;worker<16;++worker){auto &p=parts[0][worker];auto map=p->map_id(),calls=p->calls();if(!calls)fail("unexercised owner");if(keep)p->publish(2);if(map!=p->map_id()||calls!=p->calls())fail("live owner continuity");live<<worker<<','<<keep<<','<<map<<','<<p->map_id()<<','<<calls<<','<<p->calls()<<",1\n";parts[1][worker].reset();parts[2][worker].reset();}
 }
 std::ofstream starts("/output/production-start.csv");starts<<"worker,map_id,calls,version\n";
 if(mode!="native")for(unsigned worker=0;worker<16;++worker)starts<<worker<<','<<parts[0][worker]->map_id()<<','<<parts[0][worker]->calls()<<','<<parts[0][worker]->version<<'\n';starts.close();
 for(unsigned block=0;block<count;++block)batch("production",1U<<20,0,block,0);
 std::ofstream ends("/output/production-end.csv");ends<<"worker,map_id,calls,version\n";
 if(mode!="native")for(unsigned worker=0;worker<16;++worker)ends<<worker<<','<<parts[0][worker]->map_id()<<','<<parts[0][worker]->calls()<<','<<parts[0][worker]->version<<'\n';ends.close();
 for(auto &group:parts)for(auto &p:group)p.reset();if(text("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clock changed");std::ofstream("/output/complete.csv")<<"complete,errors\n1,0\n";return 0;
}
