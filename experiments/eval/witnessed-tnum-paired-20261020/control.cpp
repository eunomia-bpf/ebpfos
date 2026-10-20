// SPDX-License-Identifier: GPL-2.0-only
// Compare unchanged, separately loaded callers in interleaved timing blocks.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <array>
#include <cstdio>
#include <fstream>
#include <sched.h>
#include <string>
#include <time.h>
#include <unistd.h>
#include <vector>
struct request {unsigned count,seed;unsigned long long result,elapsed;};
extern "C" int wk_scalar_native_invoke(unsigned,request *);
extern "C" unsigned long long wk_native_clock(){timespec t={};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(90);return t.tv_sec*1000000000ULL+t.tv_nsec;}
static void fail(const char *text){perror(text);_exit(91);}
struct arm {const char *name,*path;int fd=-1;bpf_object *object=nullptr;};
static void jit(arm &a,std::ofstream &table){
 bpf_prog_info info={};unsigned bytes=sizeof(info);if(bpf_prog_get_info_by_fd(a.fd,&info,&bytes))fail("JIT sizes");
 std::vector<unsigned char> code(info.jited_prog_len);std::vector<unsigned long long> addresses(info.nr_jited_ksyms);std::vector<unsigned> lengths(info.nr_jited_func_lens);std::vector<bpf_func_info> functions(info.nr_func_info);
 info={};info.jited_prog_len=code.size();info.nr_jited_ksyms=addresses.size();info.nr_jited_func_lens=lengths.size();info.nr_func_info=functions.size();info.jited_prog_insns=(unsigned long long)code.data();info.jited_ksyms=(unsigned long long)addresses.data();info.jited_func_lens=(unsigned long long)lengths.data();info.func_info=(unsigned long long)functions.data();info.func_info_rec_size=sizeof(bpf_func_info);bytes=sizeof(info);
 if(bpf_prog_get_info_by_fd(a.fd,&info,&bytes)||functions.size()>lengths.size()||addresses.size()!=lengths.size())fail("JIT data");
 unsigned offset=0;for(unsigned i=0;i<lengths.size();++i){auto *type=i<functions.size()?btf__type_by_id(bpf_object__btf(a.object),functions[i].type_id):nullptr;if((i<functions.size()&&!type)||offset+lengths[i]>code.size())fail("JIT function bounds");const char *name=type?btf__name_by_offset(bpf_object__btf(a.object),type->name_off):"<kernel-generated>";table<<a.name<<','<<i<<','<<name<<','<<addresses[i]<<','<<lengths[i]<<'\n';std::ofstream output("/output/"+std::string(a.name)+'-'+std::to_string(i)+".jit",std::ios::binary);output.write((char *)code.data()+offset,lengths[i]);offset+=lengths[i];}
 if(offset!=code.size())fail("JIT byte total");
}
int main(int argc,char **argv){
 bool kernelClock=false,scale=false,medium=false;
 if(argc<2)return 2;for(int i=2;i<argc;++i){std::string flag=argv[i];if(flag=="--kernel-clock")kernelClock=true;else if(flag=="--scale-counts")scale=true;else if(flag=="--medium-counts")medium=true;else return 2;}
 unsigned copy=std::stoul(argv[1]);if(copy!=1 && copy!=2)return 2;
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("affinity");
 if(!kernelClock){std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";if(!clock)fail("clocksource");}usleep(2000000);
 auto clocksource=[](){std::string s;std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>s;return s;};auto initialClock=clocksource();unsigned settle=0,stable=0;auto lastClock=initialClock;
 if(kernelClock)while(settle<300 && stable<20){usleep(100000);++settle;auto now=clocksource();stable=now==lastClock && now!="tsc-early"?stable+1:0;lastClock=now;}
 auto startClock=clocksource();if(kernelClock && (stable<20 || startClock=="tsc-early")){fprintf(stderr,"clock initialization did not settle: %s\n",startClock.c_str());_exit(91);}if(startClock.empty()||(!kernelClock && startClock!="hpet"))fail("clocksource");
 {std::ifstream in("/sys/devices/system/clocksource/clocksource0/available_clocksource");std::string available;std::getline(in,available);std::ofstream("/output/clock-context.csv")<<"selection,selected,available,cpu,initial,settle_polls\n"<<(kernelClock?"kernel-default":"hpet")<<','<<startClock<<','<<available<<','<<sched_getcpu()<<','<<initialClock<<','<<settle<<'\n';}
 std::array<arm,4> arms={{{"native",nullptr},{"older","/older.o"},{"older-copy","/older.o"},{"latest","/latest.o"}}};
 std::ofstream admissions("/output/admission.csv");admissions<<"arm,status,result,entry_slots,translated_slots,jit_bytes,program_type\n";
 std::ofstream functions("/output/functions.csv");functions<<"arm,index,function,address,jit_bytes\n";bool admitted=true;
 for(unsigned i=1;i<arms.size();++i){unsigned which=copy==1?i:unsigned(arms.size())-i;auto &a=arms[which];static char log[4<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=4;a.object=bpf_object__open_file(a.path,&options);int rc=libbpf_get_error(a.object);bpf_program *p=nullptr;unsigned slots=0;bpf_prog_info info={};unsigned bytes=sizeof(info);if(!rc){p=bpf_object__find_program_by_name(a.object,"wk_cost_0");if(!p)fail("entry");slots=bpf_program__insn_cnt(p);rc=bpf_object__load(a.object);}std::ofstream("/output/"+std::string(a.name)+"-verifier.log")<<log;if(!rc){a.fd=bpf_program__fd(p);if(bpf_prog_get_info_by_fd(a.fd,&info,&bytes))fail("program info");jit(a,functions);}admissions<<a.name<<','<<(rc?"load_failure":"admitted")<<','<<rc<<','<<slots<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.type<<'\n';admitted=admitted && !rc;}
 admissions.flush();functions.flush();if(!admitted)return 3;
 if(kernelClock){request r={0,0,0,0};bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&r;options.ctx_size_in=sizeof(r);options.repeat=2;int rc=bpf_prog_test_run_opts(arms[1].fd,&options);std::ofstream("/output/repeat-probe.csv")<<"repeat,result,errno,duration\n2,"<<rc<<','<<errno<<','<<options.duration<<'\n';}
 auto invoke=[&](unsigned a,request &r){if(!a){if(wk_scalar_native_invoke(0,&r))fail("native request");}else{bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&r;options.ctx_size_in=sizeof(r);if(bpf_prog_test_run_opts(arms[a].fd,&options)||options.retval)fail("compiled request");}};
 std::ofstream correctness("/output/correctness.csv");correctness<<"arm,seed,result,expected\n";
 for(unsigned i=0;i<128;++i){unsigned seed=i<64?i:~(i-64);request oracle={1,seed,0,0};invoke(0,oracle);for(unsigned a=0;a<4;++a){request r={1,seed,0,0};invoke(a,r);if(r.result!=oracle.result)fail("boundary differs");correctness<<arms[a].name<<','<<seed<<','<<r.result<<','<<oracle.result<<'\n';}}
 for(unsigned a=0;a<4;++a)for(unsigned i=0;i<8;++i){request r={16,i,0,0};invoke(a,r);}
 std::vector<std::array<unsigned,4>> permutations;std::array<unsigned,4> order={0,1,2,3};do{permutations.push_back(order);}while(std::next_permutation(order.begin(),order.end()));
 std::ofstream samples("/output/cases.csv");samples<<"arm,block,count,seed,result,inner_sum_ns,job_ns,replays\n";
 std::ofstream orders("/output/orders.csv");orders<<"block,count,chunk,ordinal,arm\n";
 unsigned long long requests=0;
 unsigned chunks=(scale||medium)?16:64,burst=scale?1:medium?16:64,replays=chunks*burst;
 for(unsigned block=0;block<48;++block){auto base=permutations[copy==1?block%24:23-block%24];std::array<unsigned,4> counts=scale?std::array<unsigned,4>{0,1024,4096,16384}:medium?std::array<unsigned,4>{0,64,256,1024}:std::array<unsigned,4>{0,4,16,64};if(block&1)std::reverse(counts.begin(),counts.end());unsigned seed=(block+1)*2654435761U;
  for(unsigned count:counts){request oracle={count,seed,0,0};invoke(0,oracle);std::array<unsigned long long,4> inner={},job={};
   for(unsigned chunk=0;chunk<chunks;++chunk)for(unsigned ordinal=0;ordinal<4;++ordinal){unsigned a=base[(ordinal+chunk)%4];orders<<block<<','<<count<<','<<chunk<<','<<ordinal<<','<<arms[a].name<<'\n';auto begin=wk_native_clock();for(unsigned replay=0;replay<burst;++replay){request r={count,seed,0,0};invoke(a,r);if(r.result!=oracle.result)fail("timed result differs");inner[a]+=r.elapsed;++requests;}job[a]+=wk_native_clock()-begin;}
   for(unsigned a=0;a<4;++a)samples<<arms[a].name<<','<<block<<','<<count<<','<<seed<<','<<oracle.result<<','<<inner[a]<<','<<job[a]<<','<<replays<<'\n';
  }
 }
 auto endClock=clocksource();std::ofstream("/output/clock.csv")<<"start,end\n"<<startClock<<','<<endClock<<'\n';if(endClock!=startClock){fprintf(stderr,"clock changed: %s -> %s\n",startClock.c_str(),endClock.c_str());_exit(91);}std::ofstream("/output/results.csv")<<"requests,blocks,replays,checked_boundaries\n"<<requests<<",48,"<<replays<<",512\n";
 for(auto &a:arms)if(a.object)bpf_object__close(a.object);return 0;
}
