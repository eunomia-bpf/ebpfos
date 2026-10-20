// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <fstream>
#include <map>
#include <sched.h>
#include <sstream>
#include <string>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <vector>
#include "api.h"
#ifndef WK_FUTURE_JOBS
#define WK_FUTURE_JOBS 1024
#endif
#ifndef WK_RECORD_FUTURE
#define WK_RECORD_FUTURE 0
#endif
#ifndef WK_DEFAULT_FUTURE
#define WK_DEFAULT_FUTURE 0
#endif
static constexpr unsigned priced_bytes=64U<<20, future_jobs=WK_FUTURE_JOBS;
#include "manager.h"
static unsigned long long now(){timespec t={};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(90);return t.tv_sec*1000000000ULL+t.tv_nsec;}
static void fail(const char *text){perror(text);_exit(91);}
static int state_map(bpf_object *object,unsigned size){bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==size)return bpf_map__fd(map);return -1;}
static bpf_object *load(const char *path,const char *label){
 static char log[16<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=4;
 auto *object=bpf_object__open_file(path,&options);if(libbpf_get_error(object))fail("object open");int rc=bpf_object__load(object);std::ofstream(std::string("/output/")+label+"-verifier.log")<<log;if(rc)fail("object load");return object;
}
static void invoke(int fd,void *ctx,unsigned size){bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=ctx;options.ctx_size_in=size;if(bpf_prog_test_run_opts(fd,&options)||options.retval)fail("program run");}
static unsigned long long median(std::vector<unsigned long long> values){std::sort(values.begin(),values.end());return values[values.size()/2];}
int main(int argc,char **argv){
 if(argc!=4)return 2;bool compiled=!strcmp(argv[1],"compiled");unsigned repeat=std::stoul(argv[2]);auto setup=std::stoull(argv[3]);
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("affinity");
 {std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";}usleep(2000000);
 std::string clock;{std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>clock;}if(clock!="hpet")fail("clocksource");
 auto evaluation_started=now();
 int target=-1,owned=-1,manager_fd=-1,manager_map=-1,btf_id=-1;unsigned key=0;
 bpf_object *base=nullptr,*manager=nullptr,*provider=nullptr;struct rt_sha_manager_state state={};
 auto operation=[&](unsigned op){rt_sha_command command={op,0};invoke(manager_fd,&command,sizeof(command));if(bpf_map_lookup_elem(manager_map,&key,&state))fail("manager read");return command.result;};
 if(compiled){base=load("/base.o","base");auto *program=bpf_object__find_program_by_name(base,"wk_sha_entry");if(!program)fail("entry");target=bpf_program__fd(program);owned=state_map(base,sizeof(wk_sha_owner));if(owned<0)fail("owner");
  btf_id=btf__find_by_name_kind(bpf_object__btf(base),"rt_sha_apply",BTF_KIND_FUNC);if(btf_id<=0)fail("export BTF");
  manager=load("/manager.o","manager");program=bpf_object__find_program_by_name(manager,"rt_sha_manager");if(!program)fail("manager");manager_fd=bpf_program__fd(program);manager_map=state_map(manager,sizeof(state));if(manager_map<0)fail("manager map");
  std::ifstream in("/required.bin",std::ios::binary);in.read((char *)&state.required,sizeof(state.required));if(!in)fail("required contract");
  if(fcntl(target,F_SETFD,0)||fcntl(owned,F_SETFD,0))fail("delegate component descriptors");
 }
 std::string epoch="calibration";
 std::ofstream transitions("/output/transitions.csv");transitions<<(WK_RECORD_FUTURE?"epoch,":"")<<"phase,operation,elapsed_ns,result\n";
 auto detach=[&](){if(!provider)return;for(unsigned op:{3U,4U}){auto begin=now();int rc=operation(op);transitions<<(WK_RECORD_FUTURE?epoch+",":"")<<"restore,"<<op<<','<<now()-begin<<','<<rc<<'\n';if(rc)fail("restore");}bpf_object__close(provider);provider=nullptr;};
 auto publish=[&](const std::string &phase){
  provider=bpf_object__open_file(("/"+phase+".o").c_str(),nullptr);if(libbpf_get_error(provider))fail("provider open");auto *program=bpf_object__find_program_by_name(provider,"rt_sha_apply");if(!program||bpf_program__set_attach_target(program,target,"rt_sha_apply"))fail("target");
  auto *map=bpf_object__find_map_by_name(provider,".bss");if(!map||bpf_map__reuse_fd(map,owned)||bpf_object__prepare(provider))fail("prepare");
  static char log[16<<20];memset(log,0,sizeof(log));state.description={(unsigned)bpf_program__type(program),bpf_program__flags(program),(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(provider)),bpf_program__func_info_cnt(program),sizeof(log),4,(unsigned long long)log};
  if(state.description.instructions>8192||state.description.functions>64)fail("manager buffers");memcpy(state.instructions,bpf_program__insns(program),state.description.instructions*sizeof(bpf_insn));memcpy(state.functions,bpf_program__func_info(program),state.description.functions*sizeof(bpf_func_info));
  state.attachment={bpf_program__expected_attach_type(program),(unsigned)btf_id,(unsigned)target};state.target_fd=target;state.target_btf_id=btf_id;std::ifstream in("/candidate.bin",std::ios::binary);in.read((char *)&state.candidate,sizeof(state.candidate));if(!in)fail("candidate contract");if(bpf_map_update_elem(manager_map,&key,&state,BPF_ANY))fail("manager write");
  for(unsigned op:{0U,1U,2U}){auto begin=now();int rc=operation(op);transitions<<(WK_RECORD_FUTURE?epoch+",":"")<<phase<<','<<op<<','<<now()-begin<<','<<rc<<'\n';if(rc<0)fail("publication");}std::ofstream("/output/"+phase+"-verifier.log")<<log;
 };
 std::ofstream jobs("/output/jobs.csv");jobs<<"phase,block,size,job_ns,compiled,version\n";
 auto job=[&](const std::string &phase,unsigned block,unsigned size,bool record){
  std::string label=phase+"-"+std::to_string(block)+"-"+std::to_string(size),output="/output/"+label+".digest",receipt="/output/"+label+".provider.csv";
  unsigned version=phase=="proposal"?3:phase=="unchanged"?2:1;auto begin=now();pid_t child=fork();if(child<0)fail("fork");
  if(!child){int fd=open(output.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(93);close(fd);setenv("OPENSSL_CONF","/dev/null",1);
   if(phase!="builtin"){setenv("WK_SHA_MODE",compiled?"compiled":"native",1);setenv("WK_SHA_PROGRAM_FD",std::to_string(target).c_str(),1);setenv("WK_SHA_MAP_FD",std::to_string(owned).c_str(),1);setenv("WK_SHA_VERSION",std::to_string(version).c_str(),1);setenv("WK_SHA_RECEIPT",receipt.c_str(),1);}
   std::string input="/input-"+std::to_string(size);
   if(phase=="builtin")execl("/ld.so","ld.so","--library-path","/","/openssl","dgst","-sha256",input.c_str(),nullptr);
   else execl("/ld.so","ld.so","--library-path","/","/openssl","dgst","-sha256","-provider-path","/","-provider","wksha","-propquery","provider=wksha",input.c_str(),nullptr);_exit(94);
  }
  int status=0;if(waitpid(child,&status,0)!=child||status)fail("OpenSSL job");auto elapsed=now()-begin;
  if(record)jobs<<phase<<','<<block<<','<<size<<','<<elapsed<<','<<compiled<<','<<version<<'\n';
  return elapsed;
 };
 for(unsigned size:{0U,1U,55U,56U,63U,64U,65U,1024U,4096U,65536U,1048576U})job("base",10000+size,size,true);
 std::map<unsigned,unsigned long long> baseline,proposal,unchanged;
 // Six orders balance the comparison position, with an independent reverse repeat.
 const std::vector<std::vector<std::string>> orders={
  {"base","unchanged","proposal"},{"unchanged","proposal","base"},{"proposal","base","unchanged"},
  {"base","proposal","unchanged"},{"proposal","unchanged","base"},{"unchanged","base","proposal"}};
 for(unsigned block=0;block<32;++block){
  unsigned order=repeat==1?block%6:5-block%6;
  for(auto &phase:orders[order]){
   if(compiled&&phase!="base")publish(phase);
   auto cost=job(phase,block,priced_bytes,true);
   (phase=="base"?baseline:phase=="proposal"?proposal:unchanged)[block]=cost;
   if(compiled)detach();
  }
  if(!compiled)job("builtin",block,priced_bytes,true);
 }
 bool keep=false;unsigned wins=0,control_wins=0;long double gain=0,control_gain=0,credit=0;
 setup+=now()-evaluation_started;
 if(compiled){
  std::vector<unsigned long long> proposed,reference,control;
  for(unsigned block=0;block<32;++block){auto p=proposal[block],r=baseline[block],c=unchanged[block];proposed.push_back(p);reference.push_back(r);control.push_back(c);wins+=p*100<=r*95;control_wins+=p*100<=c*95;}
  gain=100.L*(1.L-(long double)median(proposed)/median(reference));
  control_gain=100.L*(1.L-(long double)median(proposed)/median(control));
  credit=std::max(0.L,(long double)std::min(median(reference),median(control))-median(proposed))*future_jobs;
  keep=gain>=5&&control_gain>=5&&wins>=24&&control_wins>=24&&credit>=setup;
  if(WK_RECORD_FUTURE)epoch="future";
  if(keep)publish("proposal");
 }
 std::ofstream decision("/output/decision.csv");if(WK_RECORD_FUTURE)decision.precision(17);decision<<"keep,wins,control_wins,gain_percent,control_gain_percent,setup_ns,credit_ns,future_jobs\n"<<keep<<','<<wins<<','<<control_wins<<','<<(double)gain<<','<<(double)control_gain<<','<<setup<<','<<(double)credit<<','<<future_jobs<<'\n';
 for(unsigned block=0;block<((compiled||WK_RECORD_FUTURE)?future_jobs:0U);++block) {
  if(WK_DEFAULT_FUTURE && !compiled) {
   if((block+repeat)&1){job("base",20000+block,priced_bytes,true);job("builtin",20000+block,priced_bytes,true);}
   else {job("builtin",20000+block,priced_bytes,true);job("base",20000+block,priced_bytes,true);}
  }else if(WK_RECORD_FUTURE && compiled && keep) {
   if(block&1){detach();job("base",30000+block,priced_bytes,true);publish("proposal");job("proposal",20000+block,priced_bytes,true);}
   else {job("proposal",20000+block,priced_bytes,true);detach();job("base",30000+block,priced_bytes,true);publish("proposal");}
  }else job(compiled&&keep?"proposal":"base",20000+block,priced_bytes,WK_RECORD_FUTURE);
 }
 if(compiled)detach();if(manager)bpf_object__close(manager);if(base)bpf_object__close(base);
 std::string after;{std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>after;}std::ofstream("/output/clock.csv")<<"start,end\n"<<clock<<','<<after<<'\n';if(after!=clock)fail("clock changed");return 0;
}
