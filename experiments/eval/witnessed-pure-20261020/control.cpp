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
extern "C" unsigned long long wk_native_clock() {
 timespec t={};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(90);return t.tv_sec*1000000000ULL+t.tv_nsec;
}
static void fail(const char *text){perror(text);_exit(91);}
struct item {unsigned id;std::string function,entry,status;int fd=-1;bpf_object *object=nullptr;};
int main(int argc,char **argv) {
 bool shortWindow=argc>2 && std::string(argv[argc-1])=="--short-counts";
 if(shortWindow)--argc;
 bool scale=argc>2 && std::string(argv[argc-1])=="--scale-counts";
 if(scale)--argc;
 bool writes=argc==3 && std::string(argv[2])=="owned-writes";
 bool sparse=argc==3 && std::string(argv[2])=="owned-sparse";
 if(argc!=2 && !writes && !sparse)return 2;bool compiled=std::string(argv[1])=="compiled";
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("affinity");
 {std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";if(!clock)fail("select HPET");}
 usleep(2000000);std::string clock;
 {std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>clock;}
 if(clock!="hpet")fail("clocksource");
 std::ifstream manifest("/manifest.csv");std::string line;getline(manifest,line);std::vector<item> items;
 while(getline(manifest,line)) {
  std::stringstream stream(line);std::vector<std::string> cells;std::string cell;while(getline(stream,cell,','))cells.push_back(cell);
  if(cells.size()<4)fail("manifest");items.push_back({(unsigned)std::stoul(cells[0]),cells[1],cells[2],cells[3],-1,nullptr});
 }
 std::ofstream admissions("/output/admission.csv");admissions<<"id,function,status,result,instructions,translated_slots,jit_bytes,program_type\n";
 for(auto &item:items) {
  if(item.status!="ready"){admissions<<item.id<<','<<item.function<<','<<item.status<<",0,0,0,0,0\n";continue;}
  if(!compiled){admissions<<item.id<<','<<item.function<<",native,0,0,0,0,0\n";continue;}
  static char log[4<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=4;
  auto path="/"+std::to_string(item.id)+".o";item.object=bpf_object__open_file(path.c_str(),&options);
  int rc=libbpf_get_error(item.object);bpf_program *program=nullptr;unsigned insns=0;bpf_prog_info info={};unsigned bytes=sizeof(info);
  if(!rc){program=bpf_object__find_program_by_name(item.object,item.entry.c_str());if(!program)fail("entry");insns=bpf_program__insn_cnt(program);rc=bpf_object__load(item.object);}
  std::ofstream("/output/"+std::to_string(item.id)+"-verifier.log")<<log;
  if(!rc){item.fd=bpf_program__fd(program);if(bpf_prog_get_info_by_fd(item.fd,&info,&bytes))fail("program info");}
  admissions<<item.id<<','<<item.function<<','<<(rc?"load_failure":"admitted")<<','<<rc<<','<<insns<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.type<<'\n';
 }
 admissions.flush();
 auto invoke=[&](item &item,request &request){
  if(compiled){bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&request;options.ctx_size_in=sizeof(request);
   int rc=bpf_prog_test_run_opts(item.fd,&options);
   if(rc || options.retval){fprintf(stderr,"BPF request id=%u rc=%d retval=%u errno=%d\n",item.id,rc,options.retval,errno);fail("BPF request");}
  }else if(wk_scalar_native_invoke(item.id,&request))fail("native request");
 };
 bool owned=writes || sparse;for(auto &item:items)if(item.function=="gid_cmp" && item.status=="ready")owned=true;
 bool signal=items.size()==1 && items[0].function=="siginfo_layout";
 bool tnum=items.size()==1 && items[0].function=="tnum_step";
 if(owned || signal || tnum) {
  std::ofstream checks("/output/correctness.csv");checks<<"id,function,seed,result\n";
  for(auto &item:items)if(item.status=="ready" && (!compiled || item.fd>=0))for(unsigned i=0;i<(signal?36U*144U:128U);++i) {
   request request={1,signal?i:i<64?i:~(i-64),0,0};invoke(item,request);
   checks<<item.id<<','<<item.function<<','<<request.seed<<','<<request.result<<'\n';
  }
 }
 for(auto &item:items)if(item.status=="ready" && (!compiled || item.fd>=0))for(unsigned i=0;i<8;++i){request request={shortWindow?16U:256U,item.id*1013904223U+i,0,0};invoke(item,request);}
 std::ofstream samples("/output/cases.csv");samples<<"id,function,block,count,seed,result,inner_ns,job_ns,replays\n";
 unsigned calls=0;
 for(unsigned block=0;block<32;++block)for(unsigned offset=0;offset<items.size();++offset) {
  auto &item=items[block&1?items.size()-1-offset:offset];if(item.status!="ready" || (compiled && item.fd<0))continue;
  std::vector<unsigned> counts=shortWindow?std::vector<unsigned>{0,4,16,64}:scale?std::vector<unsigned>{0,1024,4096,16384}:std::vector<unsigned>{0,64,256,1024};if(block&1)std::reverse(counts.begin(),counts.end());
  for(unsigned count:counts){request request={count,(block+1)*2654435761U+item.id*1013904223U,0,0};auto begin=wk_native_clock();unsigned long long sum=0,expected=0;
   unsigned replays=shortWindow?4096:scale?16:256;
   for(unsigned replay=0;replay<replays;++replay){request.result=request.elapsed=0;invoke(item,request);if(replay && request.result!=expected)fail("repeated pure request changed");expected=request.result;sum+=request.elapsed;}
   auto elapsed=wk_native_clock()-begin;
   samples<<item.id<<','<<item.function<<','<<block<<','<<count<<','<<request.seed<<','<<request.result<<','<<sum/replays<<','<<elapsed<<','<<replays<<'\n';++calls;}
 }
 for(auto &item:items)if(item.object && !libbpf_get_error(item.object))bpf_object__close(item.object);
 std::string after;{std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>after;}
 std::ofstream("/output/clock.csv")<<"start,end\n"<<clock<<','<<after<<'\n';if(after!=clock)fail("clock changed");
 std::ofstream("/output/results.csv")<<"priced_requests,execution_failures\n"<<calls<<",0\n";return 0;
}
