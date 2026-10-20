// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <map>
#include <sched.h>
#include <sstream>
#include <string>
#include <sys/syscall.h>
#include <time.h>
#include <tuple>
#include <unistd.h>
#include <vector>
#include "batch.h"
#include "manager.h"
#include "reference.h"
extern "C" {
extern rt_sha_state native_sha_owned;
int native_sha_batch_entry(wk_sha_batch *);
unsigned long long wk_native_clock(void) {
 timespec value={};if(clock_gettime(CLOCK_MONOTONIC,&value))_exit(90);
 return value.tv_sec*1000000000ULL+value.tv_nsec;
}
}
static void fail(const char *reason){fprintf(stderr,"%s errno=%d\n",reason,errno);_exit(91);}
static int state_map(bpf_object *object,unsigned bytes) {
 bpf_map *map;bpf_object__for_each_map(map,object)
  if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==bytes)return bpf_map__fd(map);
 return -1;
}
static bpf_object *load(const char *path,const char *label) {
 static char log[16<<20];log[0]=0;
 bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log;
 opts.kernel_log_size=sizeof(log);opts.kernel_log_level=2;
 auto *object=bpf_object__open_file(path,&opts);
 if(libbpf_get_error(object))fail("object open");
 int rc=bpf_object__load(object);std::ofstream(std::string("/output/")+label+"-verifier.log")<<log;
 if(rc)fail("object load");return object;
}
static void invoke_program(int fd,void *context,unsigned bytes) {
 bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.ctx_in=context;opts.ctx_size_in=bytes;
 if(bpf_prog_test_run_opts(fd,&opts) || opts.retval)fail("program run");
}
static rt_sha_state expected(rt_sha_state before,unsigned algorithm,unsigned count) {
 if(!count)return before;
 static const unsigned iv[2][8]={
  {0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19},
  {0xc1059ed8,0x367cd507,0x3070dd17,0xf70e5939,0xffc00b31,0x68581511,0x64f98fa7,0xbefa4fa4}};
 auto &context=algorithm?before.sha224.ctx:before.sha256.ctx;
 memcpy(context.state.h,iv[algorithm],sizeof(iv[algorithm]));context.bytecount=0;
 reference_block(context.state.h,context.buf);
 before.calls=count;before.last=algorithm;return before;
}
static unsigned long long median(std::vector<unsigned long long> values) {
 std::sort(values.begin(),values.end());return values[values.size()/2];
}
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 unsigned repeat=std::stoul(argv[2]);unsigned long long setup=std::stoull(argv[3]);
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);
 if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("CPU affinity");
 // Retained boots observed both tsc-early refinement and inter-vCPU TSC
 // skew. Use the emulated HPET consistently for this longer experiment;
 // do not force an unstable TSC or subtract the clock-control measurement.
 {std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";if(!clock)fail("select HPET");}
 usleep(2000000);
 std::string source;{std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>source;}
 if(source!="hpet")fail("unexpected clocksource");
 auto control_begin=wk_native_clock();
 using Key=std::tuple<unsigned,unsigned,unsigned>;
 std::map<Key,unsigned long long> native;
 if(compiled){
  setup+=wk_native_clock()-control_begin;
  std::ifstream in("/native-costs.csv");std::string line;getline(in,line);
  while(getline(in,line)){std::stringstream s(line);std::string field;std::vector<unsigned long long> row;
   while(getline(s,field,','))row.push_back(std::stoull(field));
   if(row.size()!=4)fail("native cost input");native[{row[0],row[1],row[2]}]=row[3];}
 }
 int target=-1,owned=-1,manager_fd=-1,manager_map=-1,btf_id=-1;unsigned key=0;
 bpf_object *base=nullptr,*manager=nullptr,*provider=nullptr;
 struct rt_sha_manager_state state={};
 auto write=[&](){if(bpf_map_update_elem(manager_map,&key,&state,BPF_ANY))fail("manager write");};
 auto read=[&](){if(bpf_map_lookup_elem(manager_map,&key,&state))fail("manager read");};
 auto operation=[&](unsigned op){rt_sha_command command={op,0};invoke_program(manager_fd,&command,sizeof(command));read();return command.result;};
 if(compiled){
  base=load("/base.o","base");auto *program=bpf_object__find_program_by_name(base,"wk_sha_batch_entry");if(!program)fail("batch entry");
  target=bpf_program__fd(program);owned=state_map(base,sizeof(rt_sha_state));if(owned<0)fail("owned state");
  btf_id=btf__find_by_name_kind(bpf_object__btf(base),"rt_sha_apply",BTF_KIND_FUNC);if(btf_id<=0)fail("target prototype");
  manager=load("/manager.o","manager");program=bpf_object__find_program_by_name(manager,"rt_sha_manager");if(!program)fail("manager entry");
  manager_fd=bpf_program__fd(program);manager_map=state_map(manager,sizeof(state));if(manager_map<0)fail("manager state");
  std::ifstream in("/required.bin",std::ios::binary);in.read((char *)&state.required,sizeof(state.required));if(!in)fail("required contract");
 }
 std::ofstream transitions("/output/transitions.csv");transitions<<"phase,operation,elapsed_ns,result\n";
 auto detach=[&](){if(!provider)return;
  for(unsigned op:{3U,4U}){auto begin=wk_native_clock();int rc=operation(op);transitions<<"restore,"<<op<<','<<wk_native_clock()-begin<<','<<rc<<'\n';if(rc)fail("restore/close");}
  bpf_object__close(provider);provider=nullptr;};
 auto publish=[&](const std::string &phase){
  provider=bpf_object__open_file(("/"+phase+".o").c_str(),nullptr);if(libbpf_get_error(provider))fail("provider open");
  auto *program=bpf_object__find_program_by_name(provider,"rt_sha_apply");if(!program || bpf_program__set_attach_target(program,target,"rt_sha_apply"))fail("provider target");
  auto *map=bpf_object__find_map_by_name(provider,".bss");if(!map || bpf_map__reuse_fd(map,owned) || bpf_object__prepare(provider))fail("provider preparation");
  static char log[16<<20];memset(log,0,sizeof(log));
  state.description={(unsigned)bpf_program__type(program),bpf_program__flags(program),(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(provider)),bpf_program__func_info_cnt(program),sizeof(log),2,(unsigned long long)log};
  if(state.description.instructions>8192 || state.description.functions>64)fail("manager buffer capacity");
  memcpy(state.instructions,bpf_program__insns(program),state.description.instructions*sizeof(bpf_insn));
  memcpy(state.functions,bpf_program__func_info(program),state.description.functions*sizeof(bpf_func_info));
  state.attachment={bpf_program__expected_attach_type(program),(unsigned)btf_id,(unsigned)target};state.target_fd=target;state.target_btf_id=btf_id;
  std::ifstream in("/candidate.bin",std::ios::binary);in.read((char *)&state.candidate,sizeof(state.candidate));if(!in)fail("candidate contract");write();
  for(unsigned op:{0U,1U,2U}){auto begin=wk_native_clock();int rc=operation(op);transitions<<phase<<','<<op<<','<<wk_native_clock()-begin<<','<<rc<<'\n';if(rc<0)fail("candidate publication");}
  std::ofstream("/output/"+phase+"-verifier.log")<<log;
 };
 std::ofstream cases("/output/cases.csv");cases<<"phase,block,algorithm,count,inner_ns,job_ns,state\n";
 std::map<Key,unsigned long long> baseline,proposal;
 auto request=[&](const std::string &phase,unsigned block,unsigned algorithm,unsigned count,bool record){
  rt_sha_state initial;memset(&initial,(block*29+algorithm*13+7)&255,sizeof(initial));initial.calls=0;
  for(auto *context:{&initial.sha256.ctx,&initial.sha224.ctx}){
   context->buf[55]=0x80;memset(context->buf+56,0,8);context->buf[62]=1;context->buf[63]=0xb8;
  }
  auto wanted=expected(initial,algorithm,count);
  if(compiled){if(bpf_map_update_elem(owned,&key,&initial,BPF_ANY))fail("owned write");}else native_sha_owned=initial;
  wk_sha_batch batch={algorithm,count,0,0,0};
  auto begin=wk_native_clock();
  if(compiled)invoke_program(target,&batch,sizeof(batch));else if(native_sha_batch_entry(&batch))fail("native request");
  rt_sha_state observed={};if(compiled){if(bpf_map_lookup_elem(owned,&key,&observed))fail("owned read");}else observed=native_sha_owned;
  if(memcmp(&observed,&wanted,sizeof(wanted)) || batch.result!=count*(compiled && phase!="base"?2U:1U))fail("complete state/return mismatch");
  auto elapsed=wk_native_clock()-begin;
  if(!record)return;
  cases<<phase<<','<<block<<','<<algorithm<<','<<count<<','<<batch.elapsed<<','<<elapsed<<',';
  for(unsigned char byte:reinterpret_cast<unsigned char (&)[sizeof(observed)]>(observed))cases<<"0123456789abcdef"[byte>>4]<<"0123456789abcdef"[byte&15];cases<<'\n';
  if(count){if(phase=="base")baseline[{block,algorithm,count}]=elapsed;if(phase=="proposal")proposal[{block,algorithm,count}]=elapsed;}
 };
 std::vector<std::string> phases={"base",repeat==1?"unchanged":"proposal",repeat==1?"proposal":"unchanged"};
 for(const auto &phase:phases){
  if(compiled && phase!="base")publish(phase);
  for(unsigned algorithm:{0U,1U})for(unsigned i=0;i<8;++i)request(phase,i,algorithm,256,false);
  for(unsigned block=0;block<32;++block)for(unsigned algorithm:{0U,1U})for(unsigned count:{0U,64U,256U})request(phase,block,algorithm,count,true);
  if(compiled)detach();
 }
 bool keep=false;unsigned wins=0;long double gain=0,credit=0;
 if(compiled){
  std::vector<unsigned long long> proposed,reference;
  for(unsigned block=0;block<32;++block){unsigned long long p=0,r=0;
   for(unsigned algorithm:{0U,1U}){Key k={block,algorithm,256};p+=proposal.at(k);r+=std::min(baseline.at(k),native.at(k));}
   proposed.push_back(p);reference.push_back(r);wins+=p*100ULL<=r*95ULL;}
  gain=100.L*(1.L-(long double)median(proposed)/median(reference));
  credit=std::max(0.L,(long double)median(reference)-median(proposed))*1000.L;
  keep=gain>=5 && wins>=24 && credit>=setup;
  if(keep)publish("proposal");
 }
 std::ofstream decision("/output/decision.csv");decision<<"repeat,median_gain_percent,qualifying_wins,keep,future_jobs,setup_ns,projected_credit_ns\n"<<repeat<<','<<(double)gain<<','<<wins<<','<<keep<<",1000,"<<setup<<','<<(double)credit<<'\n';
 for(unsigned block=0;block<1000;++block)request(compiled && keep?"proposal":"base",block,block&1,256,false);
 if(compiled)detach();
 if(manager)bpf_object__close(manager);if(base)bpf_object__close(base);
 std::string endsource;{std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>endsource;}
 if(endsource!=source)fail("clocksource changed");
 std::ofstream("/output/clock.csv")<<"clock,start,end\nCLOCK_MONOTONIC,"<<source<<','<<endsource<<'\n';
 std::ofstream("/output/results.csv")<<"repeat,compiled,priced_requests,future_jobs,full_state_checks,failures\n"<<repeat<<','<<compiled<<",576,1000,1624,0\n";
 return 0;
}
