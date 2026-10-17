// SPDX-License-Identifier: GPL-2.0-only
// Userspace observation around the unchanged ordinary entry-switch interface.
#define main rt_retained_main
#include "../../rt-live/ondemand_switch.cpp"
#undef main
#include <atomic>
#include <time.h>
#include <sched.h>
#include <sys/mman.h>
#include <sys/syscall.h>
static unsigned long long stamp(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(91);return t.tv_sec*1000000000ull+t.tv_nsec;}
constexpr unsigned Operations=6,PairSamples=16,EventCapacity=8192;
constexpr unsigned long long SlowThreshold=2000;
struct Pair {unsigned long long begin=0,end=0;};
struct Slow {Pair time;unsigned kind=0,phase_before=0,phase_after=0;};
struct Cell {unsigned long long labeled=0;Pair first[PairSamples]{},last{};};
struct alignas(64) Worker {
 unsigned long long calls=0,errors=0,events=0,dropped=0;unsigned cpu_before=0,cpu_after=0;int affinity_rc=0;
 Pair lifetime{},maximum_call{},maximum_gap{};Cell cells[Operations]{};Slow slow[EventCapacity]{};
};
struct Shared {std::atomic<unsigned>stop{0},ready{0},phase{0};Worker worker[2]{};};
static_assert(std::atomic<unsigned>::is_always_lock_free,"shared observation needs lock-free words");
static void worker(Shared *s,unsigned which){
 auto &w=s->worker[which];cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(which,&cpus);w.affinity_rc=sched_setaffinity(0,sizeof(cpus),&cpus);
 if(w.affinity_rc)_exit(21);w.cpu_before=sched_getcpu();auto expected=getpid();w.lifetime.begin=stamp();s->ready.fetch_add(1,std::memory_order_release);
 unsigned long long previous=0;unsigned previous_phase=0;
 auto retain=[&](unsigned kind,Pair pair,unsigned before,unsigned after){
  if(pair.end-pair.begin<=SlowThreshold)return;
  if(w.events<EventCapacity)w.slow[w.events++]={pair,kind,before,after};else ++w.dropped;
 };
 while(!s->stop.load(std::memory_order_acquire)){
  unsigned before=s->phase.load(std::memory_order_acquire);auto begin=stamp();
  long result=syscall(which?SYS_gettid:SYS_sched_yield);auto end=stamp();unsigned after=s->phase.load(std::memory_order_acquire);
  ++w.calls;w.errors+=which?(result!=expected):(result!=0);Pair pair{begin,end};
  if(pair.end-pair.begin>w.maximum_call.end-w.maximum_call.begin)w.maximum_call=pair;
  retain(1,pair,before,after);
  if(previous){Pair gap{previous,begin};if(gap.end-gap.begin>w.maximum_gap.end-w.maximum_gap.begin)w.maximum_gap=gap;retain(2,gap,previous_phase,before);}
  if(before&&before==after&&before<=Operations){auto &cell=w.cells[before-1];
   if(cell.labeled<PairSamples)cell.first[cell.labeled]=pair;++cell.labeled;cell.last=pair;
  }
  previous=end;previous_phase=after;
 }
 w.cpu_after=sched_getcpu();w.lifetime.end=stamp();_exit(w.errors?22:0);
}
int main(int argc,char **argv){
 if(argc!=3)return 2;bool sham=!strcmp(argv[1],"sham"),observed=!strcmp(argv[1],"observed"),reverse=!strcmp(argv[2],"reverse");
 if(!sham&&!observed&&strcmp(argv[1],"active"))return 2;if(!reverse&&strcmp(argv[2],"forward"))return 2;
 std::ofstream journal("/output/journal.csv");journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";
 std::ofstream patches("/output/entry-bytes.csv");patches<<"phase,module,function,version,trace_address,word0,word1,target,matched,dump_prefix\n";
 std::ofstream windows("/output/windows.csv");windows<<"operation,requested_copy,from,to,start_ns,end_ns,rc\n";
 std::ofstream lifecycle("/output/lifecycle.csv");lifecycle<<"worker,pid,wait_status\n";
 std::ofstream("/output/sample-attachments.csv")<<"function,version,slot,rc\n";
 Candidate c{};c.name="do_sched_yield";c.module="kernel/sched";
 auto input=llvm::MemoryBuffer::getFile("/site.json");if(!input)return 2;auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed)return 2;
 auto *entries=parsed->getAsObject()->getArray("entries");if(!entries||entries->size()!=1)return 2;auto ip=(*entries)[0].getAsObject()->getInteger("trace_address");if(!ip)return 2;c.ip=*ip;
 Loaded manager=load("/manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
 c.first=load("/component.o",c.name.c_str(),"/fields.tsv","/output/first");c.second=load("/component.o",c.name.c_str(),"/fields.tsv","/output/second");if(c.first.rc||c.second.rc)return 4;
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 5;
 int nid=btf__find_by_name_kind(native,c.name.c_str(),BTF_KIND_FUNC),id=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC),id2=btf__find_by_name_kind(bpf_object__btf(c.second.object),c.name.c_str(),BTF_KIND_FUNC);
 if(nid<=0||id<=0||id2!=id)return 5;c.first_target=target(c.first,id,"/output/first");c.second_target=target(c.second,id2,"/output/second");if(!c.first_target||!c.second_target||c.first_target==c.second_target)return 6;
 c.bindings[0].dump="first";c.bindings[1].dump="second";c.entry={unsigned(nid),unsigned(id),unsigned(c.first.fd),unsigned(c.second.fd)};
 rt_entry_request r{};r.count=1;r.entries[0]=c.entry;r.entries[0].compiled_function=0;
 if(request(manager,r,journal,"invalid-open")>=0||r.descriptor>=0)return 7;r.entries[0]=c.entry;if(request(manager,r,journal,"open"))return 7;
 r.operation=5;r.probe_address=c.ip;if(request(manager,r,journal,"native-before")||r.probe_result)return 8;c.before[0]=r.probe_first;c.before[1]=r.probe_second;
 RtObserver observer;if(observed){if(!observer.open("/sample-plan.json","/observer.o",true))return 9;observer.attach(c.first.fd,c.name,1);observer.attach(c.second.fd,c.name,2);}
 void *memory=mmap(nullptr,sizeof(Shared),PROT_READ|PROT_WRITE,MAP_ANONYMOUS|MAP_SHARED,-1,0);if(memory==MAP_FAILED)return 10;auto *shared=new(memory)Shared;
 pid_t children[2]={-1,-1};unsigned errors=0,active=0;
 for(unsigned i=0;i<2;++i){children[i]=fork();if(children[i]==0)worker(shared,i);if(children[i]<0){++errors;break;}}
 auto deadline=stamp()+5000000000ull;
 while(!errors&&shared->ready.load(std::memory_order_acquire)!=2){if(stamp()>deadline){++errors;break;}usleep(1000);}
 usleep(40000);
 for(unsigned op=0;op<Operations&&!errors;++op){
  unsigned requested=op%3==2?0:reverse?(op%3==0?2:1):(op%3==0?1:2);unsigned desired=sham?0:requested;std::string label="operation"+std::to_string(op);
  if(!code(manager,r,journal,patches,c,active,label+"-before")){++errors;break;}
  r.operation=1;r.from=active;r.to=desired;
  auto start=stamp();shared->phase.store(op+1,std::memory_order_release);int rc=request(manager,r,journal,label+"-switch");shared->phase.store(0,std::memory_order_release);auto end=stamp();
  windows<<op<<','<<requested<<','<<active<<','<<desired<<','<<start<<','<<end<<','<<rc<<'\n';windows.flush();
  if(rc){++errors;break;}active=desired;if(!code(manager,r,journal,patches,c,active,label+"-after"))++errors;
  usleep(30000);
 }
 usleep(40000);shared->stop.store(1,std::memory_order_release);
 for(unsigned i=0;i<2;++i)if(children[i]>0){int status=0;pid_t pid;do{pid=waitpid(children[i],&status,0);}while(pid<0&&errno==EINTR);lifecycle<<i<<','<<children[i]<<','<<status<<'\n';if(pid!=children[i]||!WIFEXITED(status)||WEXITSTATUS(status))++errors;}
 // No owned syscall worker remains before descriptor retirement.
 r.operation=4;if(request(manager,r,journal,"rollback"))++errors;if(!code(manager,r,journal,patches,c,0,"restored"))++errors;
 if(observed)observer.finish();r.operation=3;if(request(manager,r,journal,"release"))++errors;
 std::ofstream summaries("/output/workers.csv");summaries<<"worker,syscall,calls,errors,cpu_before,cpu_after,affinity_rc,start_ns,end_ns,events,dropped,threshold_ns,capacity,max_call_begin,max_call_end,max_gap_begin,max_gap_end\n";
 std::ofstream pairs("/output/pairs.csv");pairs<<"worker,operation,sample,phase_labeled_calls,begin_ns,end_ns\n";
 for(unsigned i=0;i<2;++i){auto &w=shared->worker[i];summaries<<i<<','<<(i?"gettid":"sched_yield")<<','<<w.calls<<','<<w.errors<<','<<w.cpu_before<<','<<w.cpu_after<<','<<w.affinity_rc<<','<<w.lifetime.begin<<','<<w.lifetime.end<<','<<w.events<<','<<w.dropped<<','<<SlowThreshold<<','<<EventCapacity<<','<<w.maximum_call.begin<<','<<w.maximum_call.end<<','<<w.maximum_gap.begin<<','<<w.maximum_gap.end<<'\n';
  for(unsigned op=0;op<Operations;++op){auto &cell=w.cells[op];for(unsigned j=0;j<std::min<unsigned long long>(cell.labeled,PairSamples);++j)pairs<<i<<','<<op<<','<<j<<','<<cell.labeled<<','<<cell.first[j].begin<<','<<cell.first[j].end<<'\n';if(cell.labeled)pairs<<i<<','<<op<<",last,"<<cell.labeled<<','<<cell.last.begin<<','<<cell.last.end<<'\n';}
  std::ofstream events("/output/events-worker"+std::to_string(i)+".csv");events<<"worker,index,kind,phase_before,phase_after,begin_ns,end_ns\n";for(unsigned j=0;j<w.events;++j){auto &e=w.slow[j];events<<i<<','<<j<<','<<e.kind<<','<<e.phase_before<<','<<e.phase_after<<','<<e.time.begin<<','<<e.time.end<<'\n';}
 }
 btf__free(native);close(c.first);close(c.second);close(manager);munmap(shared,sizeof(Shared));std::ofstream("/output/summary.csv")<<"errors,operations,observed,sham,ordinary_call_cost_measured,new_distinct_names\n"<<errors<<",6,"<<observed<<','<<sham<<",0,0\n";return errors?11:0;
}
