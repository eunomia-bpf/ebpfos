// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <cstdio>
#include <fstream>
#include <sched.h>
#include <sstream>
#include <string>
#include <time.h>
#include <unistd.h>
#include <vector>
struct request {unsigned count,seed;unsigned long long result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,request *);
extern "C" unsigned long long wk_native_clock(){timespec t={};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(90);return t.tv_sec*1000000000ULL+t.tv_nsec;}
static void fail(const char *text){perror(text);_exit(91);}
struct item{unsigned id;std::string function,entry,status;int fd=-1;bpf_object *base=nullptr,*replacement=nullptr;bpf_program *extension=nullptr;bpf_link *link=nullptr;bool replaceable=true;};
int main(int argc,char **argv){
 if(argc!=3)return 2;bool compiled=std::string(argv[1])=="compiled";unsigned repeat=std::stoul(argv[2]);
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))fail("affinity");
 {std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";}usleep(2000000);
 std::string clock;{std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>clock;}if(clock!="hpet")fail("clocksource");
 std::ifstream manifest("/manifest.csv");std::string line;getline(manifest,line);std::vector<item> items;
 while(getline(manifest,line)){std::stringstream in(line);std::vector<std::string> cells;std::string cell;while(getline(in,cell,','))cells.push_back(cell);if(cells.size()<4)fail("manifest");if(cells[3]=="ready")items.push_back({(unsigned)std::stoul(cells[0]),cells[1],cells[2],cells[3],-1,nullptr,nullptr,nullptr,nullptr,true});}
 std::ofstream admission("/output/admission.csv");admission<<"id,function,role,status,result,instructions,translated_slots,jit_bytes,program_type,block\n";
 std::ofstream transitions("/output/transitions.csv");transitions<<"id,function,block,operation,elapsed_ns,result\n";
 auto load=[&](item &item,bool extension,unsigned block=0){
  static char log[4<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=4;
  std::string role=extension?"replacement":"original",path="/"+std::to_string(item.id)+(extension?"-replacement.o":".o");
  auto begin=wk_native_clock();auto *object=bpf_object__open_file(path.c_str(),&options);int rc=libbpf_get_error(object);bpf_program *program=nullptr;unsigned insns=0;bpf_prog_info info={};unsigned bytes=sizeof(info);
  if(!rc){program=bpf_object__find_program_by_name(object,(extension?item.function:item.entry).c_str());if(!program)fail("program");insns=bpf_program__insn_cnt(program);if(extension)rc=bpf_program__set_attach_target(program,item.fd,item.function.c_str());if(!rc)rc=bpf_object__load(object);}
  transitions<<item.id<<','<<item.function<<','<<block<<','<<role<<"_load,"<<wk_native_clock()-begin<<','<<rc<<'\n';
  std::ofstream("/output/"+std::to_string(item.id)+"-"+role+"-"+std::to_string(block)+"-verifier.log")<<log;
  if(!rc&&bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&bytes))fail("program info");
  admission<<item.id<<','<<item.function<<','<<role<<','<<(rc?"load_failure":"admitted")<<','<<rc<<','<<insns<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.type<<','<<block<<'\n';admission.flush();
  if(rc){if(!libbpf_get_error(object))bpf_object__close(object);return false;}
  if(extension){item.replacement=object;item.extension=program;}else{item.base=object;item.fd=bpf_program__fd(program);}return true;
 };
 if(compiled)for(auto &item:items)load(item,false);
 auto invoke=[&](item &item,request &request){if(compiled){bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&request;options.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(item.fd,&options)||options.retval)fail("BPF request");}else if(wk_scalar_native_invoke(item.id,&request))fail("native request");};
 auto detach=[&](item &item,unsigned block){if(!item.link)return;auto begin=wk_native_clock();int rc=bpf_link__destroy(item.link);item.link=nullptr;transitions<<item.id<<','<<item.function<<','<<block<<",detach,"<<wk_native_clock()-begin<<','<<rc<<'\n';if(rc)fail("detach");bpf_object__close(item.replacement);item.replacement=nullptr;item.extension=nullptr;};
 auto attach=[&](item &item,unsigned block){auto begin=wk_native_clock();item.link=bpf_program__attach(item.extension);int rc=libbpf_get_error(item.link);transitions<<item.id<<','<<item.function<<','<<block<<",attach,"<<wk_native_clock()-begin<<','<<rc<<'\n';if(rc){item.link=nullptr;item.replaceable=false;bpf_object__close(item.replacement);item.replacement=nullptr;item.extension=nullptr;return false;}return true;};
 std::ofstream samples("/output/cases.csv");samples<<"id,function,phase,block,count,seed,result,inner_ns,job_ns,replays\n";
 unsigned requests=0;
 for(unsigned block=0;block<32;++block)for(unsigned offset=0;offset<items.size();++offset){
  auto &item=items[(block+repeat)&1?items.size()-1-offset:offset];if(compiled&&item.fd<0)continue;
  // Bracket every attachment with direct measurements. Both direct
  // measurements bracket a real attachment, while native repeats the recipe.
  std::vector<std::string> phases={"original","unchanged","restored"};
  for(auto &phase:phases){
   if(compiled){if(phase=="unchanged"){if(!item.replaceable)continue;if(!load(item,true,block)){item.replaceable=false;continue;}if(!attach(item,block))continue;}else detach(item,block);}
   for(unsigned warmup=0;warmup<4;++warmup){request r={256,(block+1)*2654435761U+item.id*1013904223U,0,0};invoke(item,r);}
   std::vector<unsigned> counts={0,64,256,1024};if((block+repeat)&1)std::reverse(counts.begin(),counts.end());
   for(unsigned count:counts){request r={count,(block+1)*2654435761U+item.id*1013904223U,0,0};auto begin=wk_native_clock();unsigned long long sum=0,expected=0;
    for(unsigned replay=0;replay<256;++replay){r.result=r.elapsed=0;invoke(item,r);if(replay&&r.result!=expected)fail("repeated request changed");expected=r.result;sum+=r.elapsed;}
    samples<<item.id<<','<<item.function<<','<<phase<<','<<block<<','<<count<<','<<r.seed<<','<<r.result<<','<<sum/256<<','<<wk_native_clock()-begin<<",256\n";++requests;
   }
  }
  if(compiled)detach(item,block);
 }
 for(auto &item:items){if(item.replacement)bpf_object__close(item.replacement);if(item.base)bpf_object__close(item.base);}
 std::string after;{std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>after;}std::ofstream("/output/clock.csv")<<"start,end\n"<<clock<<','<<after<<'\n';if(after!=clock)fail("clock changed");
 std::ofstream("/output/results.csv")<<"priced_requests,execution_failures\n"<<requests<<",0\n";return 0;
}
