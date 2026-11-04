// SPDX-License-Identifier: GPL-2.0-only
#define main wk_archived_stream_main
#include "stream-control.cpp"
#undef main
#include <array>
#include <sys/resource.h>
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
 unsigned worker;bool proposed;std::string label;std::ofstream &transitions;
 struct rt_sha_manager_state state={};
 component(unsigned w,bool proposal,std::ofstream &log):worker(w),proposed(proposal),
  label((proposal?"proposal-":"original-")+std::to_string(w)),transitions(log) {
  base=load("/base.o",label.c_str());auto *program=bpf_object__find_program_by_name(base,"wk_sha_entry");
  if(!program)fail("SHA entry");target=bpf_program__fd(program);owned=state_map(base,sizeof(wk_sha_owner));
  if(owned<0)fail("SHA owner");if(fcntl(target,F_SETFD,0)||fcntl(owned,F_SETFD,0))fail("delegate descriptors");
  if(!proposed)return;
  btf_id=btf__find_by_name_kind(bpf_object__btf(base),"rt_sha_apply",BTF_KIND_FUNC);if(btf_id<=0)fail("export BTF");
  manager=load("/manager.o",("manager-"+label).c_str());program=bpf_object__find_program_by_name(manager,"rt_sha_manager");
  if(!program)fail("SHA manager");manager_fd=bpf_program__fd(program);manager_map=state_map(manager,sizeof(state));if(manager_map<0)fail("manager state");
  std::ifstream in("/required.bin",std::ios::binary);in.read((char *)&state.required,sizeof(state.required));if(!in)fail("required contract");
 }
 int operation(unsigned op) {
  rt_sha_command command={op,0};auto begin=now();invoke(manager_fd,&command,sizeof(command));
  if(bpf_map_lookup_elem(manager_map,&zero,&state))fail("manager read");
  transitions<<worker<<','<<(proposed?"proposal":"original")<<','<<op<<','<<now()-begin<<','<<command.result<<'\n';
  return command.result;
 }
 void publish() {
  provider=bpf_object__open_file("/proposal.o",nullptr);if(libbpf_get_error(provider))fail("proposal open");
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
  std::ofstream("/output/"+label+"-verifier.log")<<log;
 }
 ~component(){if(provider){for(unsigned op:{3U,4U})if(operation(op))fail("restore original");bpf_object__close(provider);}if(manager)bpf_object__close(manager);if(base)bpf_object__close(base);}
 static constexpr unsigned zero=0;
};

int main(int argc,char **argv) {
 rlimit files={};if(getrlimit(RLIMIT_NOFILE,&files))fail("fd limit read");auto inherited=files;
 if(files.rlim_cur<4096){if(files.rlim_max<4096)fail("fd hard limit");files.rlim_cur=4096;if(setrlimit(RLIMIT_NOFILE,&files))fail("fd soft limit");}
 if(getrlimit(RLIMIT_NOFILE,&files))fail("fd limit readback");std::ofstream("/output/fd-limit.csv")<<"inherited_soft,inherited_hard,actual_soft,actual_hard\n"<<inherited.rlim_cur<<','<<inherited.rlim_max<<','<<files.rlim_cur<<','<<files.rlim_max<<'\n';
 if(argc!=2)return 2;unsigned copy=std::stoul(argv[1]);if(copy!=1&&copy!=2)return 2;
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(0,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))fail("controller affinity");
 {std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";}usleep(2000000);
 if(text("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clocksource");
 if(sysconf(_SC_NPROCESSORS_ONLN)!=8)fail("eight guest CPUs");
 std::ofstream("/output/counter.csv")<<"counter,unit,inherit,sampling,scope\nPERF_COUNT_SW_TASK_CLOCK,ns,1,0,child enable before release through exit;descendants included;controller excluded\n";
 std::ofstream transitions("/output/transitions.csv");transitions<<"worker,arm,operation,elapsed_ns,result\n";
 std::array<std::unique_ptr<component>,32> original,proposal;
 std::ofstream owners("/output/owners.csv");owners<<"worker,arm,map_id,cpu\n";std::set<unsigned> map_ids;
 for(unsigned i=0;i<32;++i){unsigned worker=copy==1?i:31-i;
  if(copy==2)proposal[worker]=std::make_unique<component>(worker,true,transitions);
  original[worker]=std::make_unique<component>(worker,false,transitions);
  if(!proposal[worker])proposal[worker]=std::make_unique<component>(worker,true,transitions);
  for(unsigned arm=0;arm<2;++arm){auto *part=arm?proposal[worker].get():original[worker].get();bpf_map_info info={};unsigned size=sizeof(info);
   if(bpf_obj_get_info_by_fd(part->owned,&info,&size)||!map_ids.insert(info.id).second)fail("private owner");
   owners<<worker<<','<<(arm?"proposal":"original")<<','<<info.id<<','<<worker%8<<'\n';}
 }
 owners.close();
 std::ofstream jobs("/output/jobs.csv"),batches("/output/batches.csv");
 jobs<<"stage,size,workers,arm,block,replay,ordinal,worker,compiled,version,digest,input_bytes,initializations,source_blocks,commands,failures,task_clock_ns\n";
 batches<<"stage,size,workers,arm,block,replay,ordinal,batch_ns,jobs,task_clock_ns\n";
 const std::array<std::string,5> arms={"original","proposal","native-16","native-128","openssl-default"};
 auto batch=[&](const std::string &stage,unsigned bytes,unsigned workers,unsigned arm,unsigned block,unsigned replay,unsigned ordinal) {
  std::array<unsigned,32> active={};for(unsigned slot=0;slot<workers;++slot)active[slot]=(2*block+replay+(copy==2?16:0)+slot)%32;
  int release[2];if(pipe(release))fail("release pipe");std::array<pid_t,32> children={};std::array<int,32> counters={};std::array<unsigned long long,32> cpus={};
  auto begin=now();
  for(unsigned slot=0;slot<workers;++slot){unsigned worker=active[slot];auto *part=arm==0?original[worker].get():arm==1?proposal[worker].get():nullptr;
   unsigned version=((arm==1&&stage!="before")||arm==3)?3:1;children[slot]=fork();if(children[slot]<0)fail("fork");
   if(!children[slot]){close(release[1]);cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(worker%8,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))_exit(92);
    char token;if(::read(release[0],&token,1)!=1)_exit(93);close(release[0]);std::string path="/output/job-"+std::to_string(worker);
    int fd=open((path+".digest").c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(94);close(fd);setenv("OPENSSL_CONF","/dev/null",1);
    if(arm!=4){setenv("WK_SHA_MODE",part?"compiled":"native",1);setenv("WK_SHA_PROGRAM_FD",std::to_string(part?part->target:-1).c_str(),1);setenv("WK_SHA_MAP_FD",std::to_string(part?part->owned:-1).c_str(),1);setenv("WK_SHA_VERSION",std::to_string(version).c_str(),1);setenv("WK_SHA_RECEIPT",(path+".receipt").c_str(),1);}
    std::string input="/input-"+std::to_string(bytes);
    if(arm==4)execl("/ld.so","ld.so","--library-path","/","/openssl","dgst","-sha256",input.c_str(),nullptr);
    else execl("/ld.so","ld.so","--library-path","/","/openssl","dgst","-sha256","-provider-path","/","-provider","wksha","-propquery","provider=wksha",input.c_str(),nullptr);_exit(95);
   }
  }
  for(unsigned slot=0;slot<workers;++slot){counters[slot]=child_counter(children[slot]);if(ioctl(counters[slot],PERF_EVENT_IOC_ENABLE,0))fail("enable task-clock");}
  close(release[0]);std::array<char,32> tokens;tokens.fill(1);if(write(release[1],tokens.data(),workers)!=ssize_t(workers))fail("release children");close(release[1]);
  for(unsigned slot=0;slot<workers;++slot){int status=0;if(waitpid(children[slot],&status,0)!=children[slot]||status)fail("OpenSSL job");}
  auto elapsed=now()-begin;unsigned long long sum=0;
  for(unsigned slot=0;slot<workers;++slot){if(::read(counters[slot],&cpus[slot],sizeof(cpus[slot]))!=ssize_t(sizeof(cpus[slot])))fail("read task-clock");close(counters[slot]);sum+=cpus[slot];}
  batches<<stage<<','<<bytes<<','<<workers<<','<<arms[arm]<<','<<block<<','<<replay<<','<<ordinal<<','<<elapsed<<','<<workers<<','<<sum<<'\n';batches.flush();
  auto expected=text("/input-"+std::to_string(bytes)+".sha256");
  for(unsigned slot=0;slot<workers;++slot){unsigned worker=active[slot];std::string path="/output/job-"+std::to_string(worker),digest=text(path+".digest");
   while(!digest.empty()&&(digest.back()=='\n'||digest.back()=='\r'))digest.pop_back();digest=digest.substr(digest.find_last_of(' ')+1);
   if(digest!=expected)fail("digest differs");unsigned compiled=arm<2,version=((arm==1&&stage!="before")||arm==3)?3:1;unsigned long long input=0,initializations=0,blocks=0,commands=0,failures=0;
   if(arm!=4){std::ifstream in(path+".receipt");std::string line;getline(in,line);getline(in,line);std::replace(line.begin(),line.end(),',',' ');std::istringstream fields(line);unsigned actual=0;fields>>actual>>input>>initializations>>blocks>>commands>>failures;
    if(!fields||actual!=compiled||input!=bytes||initializations!=2||blocks!=bytes/64+1+(bytes%64>=56)||failures||!commands)fail("provider receipt");unlink((path+".receipt").c_str());}
   jobs<<stage<<','<<bytes<<','<<workers<<','<<arms[arm]<<','<<block<<','<<replay<<','<<ordinal<<','<<worker<<','<<compiled<<','<<version<<','<<digest<<','<<input<<','<<initializations<<','<<blocks<<','<<commands<<','<<failures<<','<<cpus[slot]<<'\n';jobs.flush();unlink((path+".digest").c_str());
  }
 };
 // Exercise each private original before publication, then every replacement.
 for(unsigned bytes:{0U,1U,55U,56U,63U,64U,65U,4096U})for(unsigned arm=0;arm<2;++arm)batch("before",bytes,32,arm,0,0,arm);
 for(auto &part:proposal)part->publish();
 for(unsigned bytes:{0U,1U,55U,56U,63U,64U,65U,4096U})for(unsigned arm=0;arm<5;++arm)batch("boundary",bytes,32,arm,0,0,arm);
 std::array<unsigned,1> sizes={64U<<20};std::array<unsigned,2> fanouts={16,32};if(copy==2){std::reverse(sizes.begin(),sizes.end());std::reverse(fanouts.begin(),fanouts.end());}
 for(unsigned bytes:sizes){for(unsigned arm=0;arm<5;++arm)batch("warmup",bytes,32,arm,0,0,arm);
  for(unsigned workers:fanouts)for(unsigned block=0;block<20;++block){std::array<unsigned,5> order={0,1,2,3,4};if((block/5)%2)std::reverse(order.begin(),order.end());if(copy==2)std::reverse(order.begin(),order.end());
   for(unsigned replay=0;replay<2;++replay)for(unsigned ordinal=0;ordinal<5;++ordinal)batch("timed",bytes,workers,order[(ordinal+block%5+replay)%5],block,replay,ordinal);
  }
 }
 for(unsigned i=0;i<32;++i){proposal[i].reset();original[i].reset();}
 if(text("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clock changed");
 std::ofstream("/output/clock.csv")<<"start,end\nhpet,hpet\n";std::ofstream("/output/complete.csv")<<"complete,errors\n1,0\n";return 0;
}
