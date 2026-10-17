// SPDX-License-Identifier: GPL-2.0-only
// Scoped measurement. Reuse the ordinary loader and entry-switch interface.
#define main rt_retained_main
#include "../../rt-live/ondemand_switch.cpp"
#undef main
#include <time.h>
#include <sched.h>
#include <sys/syscall.h>
static unsigned long long stamp(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(91);return t.tv_sec*1000000000ull+t.tv_nsec;}
int main(int argc,char **argv){
 if(argc!=3)return 2;
 const bool sham=!strcmp(argv[1],"sham"),observed=!strcmp(argv[1],"observed");
 const bool reverse=!strcmp(argv[2],"reverse");
 if(!sham&&!observed&&strcmp(argv[1],"active"))return 2;
 if(!reverse&&strcmp(argv[2],"forward"))return 2;
 constexpr unsigned trials=31,calls=8192,warm=2048;
 std::ofstream journal("/output/journal.csv");journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";
 std::ofstream patches("/output/entry-bytes.csv");patches<<"phase,module,function,version,trace_address,word0,word1,target,matched,dump_prefix\n";
 std::ofstream switches("/output/switches.csv");switches<<"phase,from,to,start_ns,end_ns,transport_and_switch_ns,rc\n";
 std::ofstream timings("/output/trials.csv");timings<<"phase,requested_copy,active_copy,trial,calls,start_ns,end_ns,cpu_before,cpu_after,errors,return_sum\n";
 std::ofstream phases("/output/phases.csv");phases<<"phase,requested_copy,active_copy,warm_calls,measured_calls,errors\n";
 std::ofstream("/output/sample-attachments.csv")<<"function,version,slot,rc\n";
 Candidate c{};c.name="do_sched_yield";c.module="kernel/sched";
 auto input=llvm::MemoryBuffer::getFile("/site.json");if(!input)return 2;
 auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed||!parsed->getAsObject())return 2;
 auto *entries=parsed->getAsObject()->getArray("entries");if(!entries||entries->size()!=1)return 2;
 auto *site=(*entries)[0].getAsObject();if(!site)return 2;
 auto ip=site->getInteger("trace_address");if(!ip)return 2;c.ip=*ip;
 Loaded manager=load("/manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
 c.first=load("/component.o",c.name.c_str(),"/fields.tsv","/output/first");
 c.second=load("/component.o",c.name.c_str(),"/fields.tsv","/output/second");
 if(c.first.rc||c.second.rc)return 4;
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 5;
 int nid=btf__find_by_name_kind(native,c.name.c_str(),BTF_KIND_FUNC);
 int id=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC);
 int id2=btf__find_by_name_kind(bpf_object__btf(c.second.object),c.name.c_str(),BTF_KIND_FUNC);
 if(nid<=0||id<=0||id2!=id)return 5;
 c.first_target=target(c.first,id,"/output/first");c.second_target=target(c.second,id2,"/output/second");
 if(!c.first_target||!c.second_target||c.first_target==c.second_target)return 6;
 c.bindings[0].dump="first";c.bindings[1].dump="second";
 c.entry={unsigned(nid),unsigned(id),unsigned(c.first.fd),unsigned(c.second.fd)};
 rt_entry_request r{};r.count=1;r.entries[0]=c.entry;
 // Refused cold descriptors remain uncallable. The normal entry contract
 // checks both real bodies before any timing or publication.
 r.entries[0].compiled_function=0;
 if(request(manager,r,journal,"invalid-open")>=0||r.descriptor>=0)return 7;
 r.entries[0]=c.entry;if(request(manager,r,journal,"open"))return 7;
 r.operation=5;r.probe_address=c.ip;
 if(request(manager,r,journal,"native-before")||r.probe_result)return 8;
 c.before[0]=r.probe_first;c.before[1]=r.probe_second;
 RtObserver observer;
 if(observed){if(!observer.open("/sample-plan.json","/observer.o",true))return 9;
  observer.attach(c.first.fd,c.name,1);observer.attach(c.second.fd,c.name,2);}
 unsigned active=0,errors=0;
 const unsigned order[]={0,reverse?2u:1u,0,reverse?1u:2u,0};
 for(unsigned phase=0;phase<5&&!errors;++phase){
  unsigned requested=order[phase],desired=sham?0:requested;
  std::string label="phase"+std::to_string(phase);
  if(!code(manager,r,journal,patches,c,active,label+"-before")){++errors;break;}
  r.operation=1;r.from=active;r.to=desired;
  auto start=stamp();int rc=request(manager,r,journal,label+"-switch");auto end=stamp();
  switches<<phase<<','<<active<<','<<desired<<','<<start<<','<<end<<','<<end-start<<','<<rc<<'\n';switches.flush();
  if(rc){++errors;break;}active=desired;
  if(!code(manager,r,journal,patches,c,active,label+"-after")){++errors;break;}
  // No entry or control-plane operation occurs within a timing trial.
  unsigned phaseErrors=0;
  for(unsigned i=0;i<warm;++i)phaseErrors+=syscall(SYS_sched_yield)!=0;
  for(unsigned trial=0;trial<trials;++trial){
   unsigned bad=0;long sum=0;int cpu=sched_getcpu();start=stamp();
   for(unsigned i=0;i<calls;++i){long result=syscall(SYS_sched_yield);bad+=result!=0;sum+=result;}
   end=stamp();int after=sched_getcpu();
   timings<<phase<<','<<requested<<','<<active<<','<<trial<<','<<calls<<','<<start<<','<<end<<','<<cpu<<','<<after<<','<<bad<<','<<sum<<'\n';
   phaseErrors+=bad+(cpu!=0)+(after!=0);
  }
  timings.flush();phases<<phase<<','<<requested<<','<<active<<','<<warm<<','<<trials*calls<<','<<phaseErrors<<'\n';phases.flush();errors+=phaseErrors;
  if(!code(manager,r,journal,patches,c,active,label+"-complete"))++errors;
 }
 // Every measured phase finished before restoration and descriptor release.
 r.operation=4;if(request(manager,r,journal,"rollback"))++errors;
 if(!code(manager,r,journal,patches,c,0,"restored"))++errors;
 if(observed)observer.finish();
 r.operation=3;if(request(manager,r,journal,"release"))++errors;
 btf__free(native);close(c.first);close(c.second);close(manager);
 std::ofstream("/output/summary.csv")<<"errors,phases,trials_per_phase,calls_per_trial,warm_calls_per_phase,observed,sham\n"<<errors<<",5,"<<trials<<','<<calls<<','<<warm<<','<<observed<<','<<sham<<'\n';
 return errors?10:0;
}
