// SPDX-License-Identifier: GPL-2.0-only
#define main wk_archived_paired_main
#include "paired-control.cpp"
#undef main
#include <sstream>
int main(int argc,char **argv){
 if(argc!=3&&argc!=4)return 2;unsigned copy=std::stoul(argv[1]);std::string label=argv[2],clock=argc==4?argv[3]:"hpet";if((copy!=1&&copy!=2)||(clock!="hpet"&&clock!="tsc"))return 2;
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("affinity");
 bool available=false;unsigned polls=0;std::string sources;
 for(;polls<300;++polls){std::ifstream in("/sys/devices/system/clocksource/clocksource0/available_clocksource");std::getline(in,sources);std::istringstream words(sources);std::string word;while(words>>word)available=available||word==clock;if(available)break;usleep(100000);}
 std::ofstream("/output/"+label+"-clock-selection.csv")<<"requested,available,polls,selectable\n"<<clock<<','<<sources<<','<<polls<<','<<available<<'\n';
 if(!available){fprintf(stderr,"requested clock unavailable: %s; eligible: %s\n",clock.c_str(),sources.c_str());return 4;}
 {std::ofstream out("/sys/devices/system/clocksource/clocksource0/current_clocksource");out<<clock;if(!out)fail("clocksource selection");}usleep(2000000);
 auto clocksource=[](){std::string value;std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>value;return value;};if(clocksource()!=clock)fail("clocksource");
 std::array<std::string,4> names={label+"-native",label+"-compiled-a",label+"-compiled-b",label+"-compiled-c"};std::string object="/"+label+".o";std::array<arm,4> arms={{{names[0].c_str(),nullptr},{names[1].c_str(),object.c_str()},{names[2].c_str(),object.c_str()},{names[3].c_str(),object.c_str()}}};
 std::ofstream admissions("/output/"+label+"-admission.csv");admissions<<"arm,status,result,entry_slots,translated_slots,jit_bytes,program_type\n";std::ofstream functions("/output/"+label+"-functions.csv");functions<<"arm,index,function,address,jit_bytes\n";bool admitted=true;
 for(unsigned i=1;i<4;++i){unsigned which=copy==1?i:4-i;auto &a=arms[which];static char log[4<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=4;a.object=bpf_object__open_file(a.path,&options);int rc=libbpf_get_error(a.object);bpf_program *p=nullptr;unsigned slots=0;bpf_prog_info info={};unsigned bytes=sizeof(info);if(!rc){p=bpf_object__find_program_by_name(a.object,"wk_cost_0");if(!p)fail("entry");slots=bpf_program__insn_cnt(p);rc=bpf_object__load(a.object);}std::ofstream("/output/"+std::string(a.name)+"-verifier.log")<<log;if(!rc){a.fd=bpf_program__fd(p);if(bpf_prog_get_info_by_fd(a.fd,&info,&bytes))fail("program info");jit(a,functions);}admissions<<a.name<<','<<(rc?"load_failure":"admitted")<<','<<rc<<','<<slots<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.type<<'\n';admitted=admitted&&!rc;}
 admissions.flush();functions.flush();if(!admitted)return 3;
 auto invoke=[&](unsigned a,request &r){if(!a){if(wk_scalar_native_invoke(0,&r))fail("native request");}else{bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&r;options.ctx_size_in=sizeof(r);if(bpf_prog_test_run_opts(arms[a].fd,&options)||options.retval)fail("compiled request");}};
 const std::array<unsigned,8> counts={0,1,16,64,256,1024,4096,16384};std::ofstream checks("/output/"+label+"-checks.csv");checks<<"arm,count,seed,result,expected\n";
 for(unsigned count:counts)for(unsigned i=0;i<16;++i){unsigned seed=i<8?i:~(i-8);request oracle={count,seed,0,0};invoke(0,oracle);for(unsigned a=0;a<4;++a){request r={count,seed,0,0};invoke(a,r);checks<<arms[a].name<<','<<count<<','<<seed<<','<<r.result<<','<<oracle.result<<'\n';if(r.result!=oracle.result)fail("boundary differs");}}
 for(unsigned a=0;a<4;++a)for(unsigned i=0;i<8;++i){request r={16,i,0,0};invoke(a,r);}
 std::vector<std::array<unsigned,4>> permutations;std::array<unsigned,4> order={0,1,2,3};do{permutations.push_back(order);}while(std::next_permutation(order.begin(),order.end()));
 std::ofstream samples("/output/"+label+"-cases.csv");samples<<"arm,block,count,seed,result,job_ns,replays\n";std::ofstream orders("/output/"+label+"-orders.csv");orders<<"block,count,chunk,ordinal,arm\n";unsigned long long requests=0;
 for(unsigned block=0;block<48;++block){auto base=permutations[copy==1?block%24:23-block%24];auto orderedCounts=counts;if(block&1)std::reverse(orderedCounts.begin(),orderedCounts.end());unsigned seed=(block+1)*2654435761U;
  for(unsigned count:orderedCounts){request oracle={count,seed,0,0};invoke(0,oracle);std::array<unsigned long long,4> elapsed={};
   for(unsigned chunk=0;chunk<16;++chunk)for(unsigned ordinal=0;ordinal<4;++ordinal){unsigned a=base[(ordinal+chunk)%4];orders<<block<<','<<count<<','<<chunk<<','<<ordinal<<','<<arms[a].name<<'\n';request r={count,seed,0,0};auto begin=wk_native_clock();invoke(a,r);elapsed[a]+=wk_native_clock()-begin;if(r.result!=oracle.result)fail("timed result differs");++requests;}
   for(unsigned a=0;a<4;++a)samples<<arms[a].name<<','<<block<<','<<count<<','<<seed<<','<<oracle.result<<','<<elapsed[a]<<",16\n";
  }
 }
 auto end=clocksource();std::ofstream("/output/"+label+"-clock.csv")<<"start,end\n"<<clock<<','<<end<<'\n';if(end!=clock)fail("clock changed");std::ofstream("/output/"+label+"-results.csv")<<"requests,blocks,replays,checked_boundaries\n"<<requests<<",48,16,512\n";for(auto &a:arms)if(a.object)bpf_object__close(a.object);return 0;
}
