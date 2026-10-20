// SPDX-License-Identifier: GPL-2.0-only
#include "api.h"
#include "manager.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <fstream>
#include <iterator>
#include <map>
#include <sched.h>
#include <sstream>
#include <string>
#include <sys/mman.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <vector>
#include <zlib.h>
static unsigned long long now(){timespec t={};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(90);return t.tv_sec*1000000000ULL+t.tv_nsec;}
[[noreturn]] static void fail(const char *s){perror(s);_exit(91);}
static std::string read(const std::string &path){std::ifstream in(path,std::ios::binary);if(!in)fail("read file");return {std::istreambuf_iterator<char>(in),{}};}
static int state_map(bpf_object *object,unsigned size){bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")&&bpf_map__value_size(map)==size)return bpf_map__fd(map);return -1;}
static bpf_object *load(const char *path,const char *label){
 static char log[16<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=4;
 auto *object=bpf_object__open_file(path,&options);if(libbpf_get_error(object))fail("object open");int rc=bpf_object__load(object);std::ofstream(std::string("/output/")+label+"-verifier.log")<<log;if(rc)fail("object load");return object;
}
static void invoke(int fd,void *ctx,unsigned size){bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=ctx;options.ctx_size_in=size;if(bpf_prog_test_run_opts(fd,&options)||options.retval)fail("program run");}
static unsigned long long median(std::vector<unsigned long long> a){std::sort(a.begin(),a.end());return a[a.size()/2];}
int main(int argc,char **argv){
 if(argc!=6)return 2;bool compiled=!strcmp(argv[1],"compiled");unsigned repeat=std::stoul(argv[2]),future=std::stoul(argv[4]),blocks=std::stoul(argv[5]);auto setup=std::stoull(argv[3]);
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("affinity");
 {std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";}usleep(2000000);
 if(read("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clocksource");
 const auto expected_idx=read("/expected.idx"),expected_hash=read("/expected.hash");
 int target=-1,owned=-1,manager_fd=-1,manager_map=-1,btf_id=-1;unsigned key=0;
 bpf_object *base=nullptr,*manager=nullptr,*provider=nullptr;struct rt_sha_manager_state state={};wk_crc_owner *owner=nullptr;
 auto operation=[&](unsigned op){rt_sha_command c={op,0};invoke(manager_fd,&c,sizeof(c));if(bpf_map_lookup_elem(manager_map,&key,&state))fail("manager read");return c.result;};
 if(compiled){base=load("/base.o","base");auto *p=bpf_object__find_program_by_name(base,"wk_crc_entry");if(!p)fail("entry");target=bpf_program__fd(p);owned=state_map(base,sizeof(wk_crc_owner));if(owned<0)fail("owner");
  void *memory=mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_SHARED,owned,0);if(memory==MAP_FAILED)fail("owner mmap");owner=(wk_crc_owner *)memory;
  btf_id=btf__find_by_name_kind(bpf_object__btf(base),"rt_crc_apply",BTF_KIND_FUNC);if(btf_id<=0)fail("export BTF");
  manager=load("/manager.o","manager");p=bpf_object__find_program_by_name(manager,"rt_sha_manager");if(!p)fail("manager");manager_fd=bpf_program__fd(p);manager_map=state_map(manager,sizeof(state));if(manager_map<0)fail("manager map");
  std::ifstream in("/required.bin",std::ios::binary);in.read((char *)&state.required,sizeof(state.required));if(!in)fail("required contract");
  if(fcntl(target,F_SETFD,0)||fcntl(owned,F_SETFD,0))fail("delegate descriptors");
 }
 std::ofstream transitions("/output/transitions.csv");transitions<<"phase,operation,elapsed_ns,result,crc,calls\n";
 auto detach=[&](){if(!provider)return;auto crc=owner->crc,calls=owner->calls;for(unsigned op:{3U,4U}){auto begin=now();int rc=operation(op);transitions<<"restore,"<<op<<','<<now()-begin<<','<<rc<<','<<owner->crc<<','<<owner->calls<<'\n';transitions.flush();if(rc||crc!=owner->crc||calls!=owner->calls)fail("restore");}bpf_object__close(provider);provider=nullptr;};
 auto publish=[&](const std::string &phase){
  auto crc=owner->crc,calls=owner->calls;provider=bpf_object__open_file(("/"+phase+".o").c_str(),nullptr);if(libbpf_get_error(provider))fail("provider open");auto *p=bpf_object__find_program_by_name(provider,"rt_crc_apply");if(!p||bpf_program__set_attach_target(p,target,"rt_crc_apply"))fail("target");
  auto *map=bpf_object__find_map_by_name(provider,".bss");if(!map||bpf_map__reuse_fd(map,owned)||bpf_object__prepare(provider))fail("prepare");
  static char log[16<<20];memset(log,0,sizeof(log));state.description={(unsigned)bpf_program__type(p),bpf_program__flags(p),(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(provider)),bpf_program__func_info_cnt(p),sizeof(log),4,(unsigned long long)log};
  if(state.description.instructions>8192||state.description.functions>64)fail("manager buffers");memcpy(state.instructions,bpf_program__insns(p),state.description.instructions*sizeof(bpf_insn));memcpy(state.functions,bpf_program__func_info(p),state.description.functions*sizeof(bpf_func_info));
  state.attachment={bpf_program__expected_attach_type(p),(unsigned)btf_id,(unsigned)target};state.target_fd=target;state.target_btf_id=btf_id;std::ifstream in("/candidate.bin",std::ios::binary);in.read((char *)&state.candidate,sizeof(state.candidate));if(!in)fail("candidate contract");if(bpf_map_update_elem(manager_map,&key,&state,BPF_ANY))fail("manager write");
  for(unsigned op:{0U,1U,2U}){auto begin=now();int rc=operation(op);transitions<<phase<<','<<op<<','<<now()-begin<<','<<rc<<','<<owner->crc<<','<<owner->calls<<'\n';transitions.flush();std::ofstream("/output/"+phase+"-verifier.log")<<log;if(rc<0||crc!=owner->crc||calls!=owner->calls)fail("publication");}
 };
 std::ofstream checks("/output/checks.csv");checks<<"phase,seed,length,expected,result,version\n";
 auto boundaries=[&](const std::string &phase){if(!compiled)return;for(u32 seed:{0U,1U,0x80000000U,0xffffffffU})for(unsigned length:{0U,1U,7U,8U,63U,64U,127U,128U,8191U,8192U}){
  for(unsigned i=0;i<8192;++i)owner->input[i]=u8(i*29+seed);u32 expected=~u32(crc32(~seed,owner->input,length));owner->crc=seed;wk_crc_request request={length,0};invoke(target,&request,sizeof(request));
  unsigned version=phase=="proposal"?3:phase=="unchanged"?2:1;checks<<phase<<','<<seed<<','<<length<<','<<expected<<','<<owner->crc<<','<<request.result<<'\n';checks.flush();if(expected!=owner->crc||request.result!=version)fail("CRC differential");
 }};
 std::ofstream jobs("/output/jobs.csv");jobs<<"phase,block,job_ns,compiled,version,hash,index_bytes,index_match,calls,bytes,commands\n";
 auto job=[&](const std::string &phase,unsigned block){
  unsigned version=phase=="proposal"?3:phase=="unchanged"?2:1;auto begin=now();pid_t child=fork();if(child<0)fail("fork");
  if(!child){int fd=open("/output/job.stdout",O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(93);close(fd);setenv("GIT_CONFIG_NOSYSTEM","1",1);setenv("GIT_CONFIG_GLOBAL","/dev/null",1);
   if(phase!="builtin"){setenv("WK_CRC_MODE",compiled?"compiled":"native",1);setenv("WK_CRC_PROGRAM_FD",std::to_string(target).c_str(),1);setenv("WK_CRC_MAP_FD",std::to_string(owned).c_str(),1);setenv("WK_CRC_VERSION",std::to_string(version).c_str(),1);setenv("WK_CRC_RECEIPT","/output/job.receipt",1);}
   if(phase=="builtin")execl("/ld.so","ld.so","--library-path","/","/git","index-pack","-o","/output/job.idx","/input.pack",nullptr);
   else execl("/ld.so","ld.so","--library-path","/","--preload","/wkcrc.so","/git","index-pack","-o","/output/job.idx","/input.pack",nullptr);_exit(94);
  }
  int status=0;if(waitpid(child,&status,0)!=child||status)fail("Git job");auto elapsed=now()-begin;auto hash=read("/output/job.stdout");while(!hash.empty()&&(hash.back()=='\n'||hash.back()=='\r'))hash.pop_back();auto index=read("/output/job.idx");if(hash!=expected_hash||index!=expected_idx)fail("Git output differs");
  unsigned long long calls=0,bytes=0,commands=0;if(phase!="builtin"){std::ifstream in("/output/job.receipt");std::string line;getline(in,line);getline(in,line);std::replace(line.begin(),line.end(),',',' ');std::istringstream fields(line);unsigned c=0,v=0;fields>>c>>calls>>bytes>>commands>>v;if(!fields||c!=unsigned(compiled)||v!=(compiled?version:1)||!calls||!bytes||!commands)fail("provider receipt");unlink("/output/job.receipt");}
  jobs<<phase<<','<<block<<','<<elapsed<<','<<compiled<<','<<version<<','<<hash<<','<<index.size()<<",1,"<<calls<<','<<bytes<<','<<commands<<'\n';jobs.flush();unlink("/output/job.idx");unlink("/output/job.stdout");return elapsed;
 };
 std::map<std::string,std::map<unsigned,unsigned long long>> costs;auto calibration_start=now();
 if(!compiled){for(unsigned block=0;block<blocks;++block){if((block+repeat)&1){job("builtin",block);job("base",block);}else{job("base",block);job("builtin",block);}}}
 else{
  const std::vector<std::vector<std::string>> orders={{"base","unchanged","proposal"},{"base","proposal","unchanged"},{"unchanged","base","proposal"},{"unchanged","proposal","base"},{"proposal","base","unchanged"},{"proposal","unchanged","base"}};
  for(unsigned block=0;block<blocks;++block){auto order=orders[block%6];if(repeat==2)std::reverse(order.begin(),order.end());for(auto &phase:order){if(phase!="base")publish(phase);if(block==0)boundaries(phase);costs[phase][block]=job(phase,block);detach();}}
 }
 bool keep=false;unsigned original_wins=0,unchanged_wins=0;long double gain=0,unchanged_gain=0,credit=0;auto fee=setup+now()-calibration_start;
 if(compiled){std::vector<unsigned long long> a,b,c;for(unsigned block=0;block<blocks;++block){auto x=costs["base"][block],y=costs["unchanged"][block],z=costs["proposal"][block];a.push_back(x);b.push_back(y);c.push_back(z);original_wins+=z*100<=x*95;unchanged_wins+=z*100<=y*95;}
  gain=100.L*(1.L-(long double)median(c)/median(a));unchanged_gain=100.L*(1.L-(long double)median(c)/median(b));credit=std::max(0.L,(long double)std::min(median(a),median(b))-median(c))*future;keep=blocks==32&&gain>=5&&unchanged_gain>=5&&original_wins>=24&&unchanged_wins>=24&&credit>=fee;
 }
 std::ofstream decision("/output/decision.csv");decision<<"keep,original_wins,unchanged_wins,gain_percent,unchanged_gain_percent,fee_ns,credit_ns,future_jobs,blocks\n"<<keep<<','<<original_wins<<','<<unchanged_wins<<','<<(double)gain<<','<<(double)unchanged_gain<<','<<fee<<','<<(double)credit<<','<<future<<','<<blocks<<'\n';decision.flush();
 if(compiled&&keep)publish("proposal");
 for(unsigned block=0;block<future;++block){if(compiled)job(keep?"proposal":"base",20000+block);else if((block+repeat)&1){job("builtin",20000+block);job("base",20000+block);}else{job("base",20000+block);job("builtin",20000+block);}}
 detach();if(owner)munmap(owner,12288);if(manager)bpf_object__close(manager);if(base)bpf_object__close(base);
 if(read("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clock changed");std::ofstream("/output/complete.csv")<<"complete,errors\n1,0\n";return 0;
}
