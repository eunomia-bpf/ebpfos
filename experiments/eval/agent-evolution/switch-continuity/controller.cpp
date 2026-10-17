// SPDX-License-Identifier: GPL-2.0-only
#define AGENT_CONTROLLER_MAIN existing_agent_main
#include "../controller.cpp"
#undef AGENT_CONTROLLER_MAIN
#include <array>
#include <sched.h>

struct Pulse {uint64_t begin,end;int cpu_before,cpu_after,rc,bad;};
struct Pulses {unsigned stop,ready,count,overflow;int pid,affinity,final_vmas,unmap_rc;Pulse rows[524288];};
static int pin_cpu(int cpu){cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu,&set);return sched_setaffinity(0,sizeof(set),&set);}
static void pulse_worker(Pulses *p,bool dense){
 p->pid=getpid();p->affinity=pin_cpu(1);auto a=arena();
 __atomic_store_n(&p->ready,1,__ATOMIC_RELEASE);
 while(!__atomic_load_n(&p->stop,__ATOMIC_ACQUIRE)){
  Pulse s{};s.cpu_before=sched_getcpu();s.begin=ticks();
  if(mprotect(a.p+a.page,a.page,PROT_READ)||mprotect(a.p+a.page,a.page,PROT_READ|PROT_WRITE))s.rc=errno;
  s.end=ticks();s.cpu_after=sched_getcpu();s.bad=a.p[0]!=17||a.p[a.page]!=29||a.p[2*a.page]!=43;
  unsigned i=p->count;if(i<std::size(p->rows)){p->rows[i]=s;p->count=i+1;}else ++p->overflow;
  if(dense){
   // A requested nanosleep did not provide sub-millisecond observations on
   // this image. This userspace clock wait samples a different load profile;
   // it changes neither a kernel work limit nor the component call path.
   while(ticks()<s.begin+20000){}
   if((p->count&31)==0)sched_yield();
  }else{timespec delay{0,200000};while(nanosleep(&delay,&delay)&&errno==EINTR){}}
 }
 p->final_vmas=mapping_count(a.p,a.page);p->unmap_rc=munmap(a.area,5*a.page);_exit(0);
}
static int experiment(bool dense){
 alarm(180);if(getpid()!=1)return 11;int errors=0;
 std::ofstream checks("/output/checks.csv"),journal("/output/journal.csv"),bytes("/output/entry-bytes.csv"),requests("/output/requests.csv"),loads("/output/loads.csv"),windows("/output/windows.csv");
 checks<<"check,actual,expected,passed\n";journal<<"step,transport_rc,result,state,descriptor,recovery\n";bytes<<"phase,module,function,version,address,word0,word1,target,matched,binding_dump\n";loads<<"copy,original_rc,proposed_rc\n";
 requests<<"copy,round,operation,from,to,rc,begin_ns,end_ns,wall_ns\n";windows<<"copy,round,operation,begin_ns,end_ns\n";
 auto check=[&](const char *label,int actual,int expected){checks<<label<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 check("controller pinned CPU0",pin_cpu(0),0);
 struct Pair {Candidate c;Loaded manager;rt_entry_request r{};};std::array<Pair,3> pairs;
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 2;int nid=btf__find_by_name_kind(native,"is_mergeable_anon_vma",BTF_KIND_FUNC);btf__free(native);if(nid<=0)return 3;
 auto source=llvm::MemoryBuffer::getFile("/sites.json");if(!source)return 4;auto parsed=llvm::json::parse((*source)->getBuffer());if(!parsed)return 4;auto ip=*parsed->getAsObject()->getArray("entries")->front().getAsObject()->getInteger("trace_address");
 for(int copy=0;copy<3;++copy){auto &p=pairs[copy];auto &c=p.c;c.name="is_mergeable_anon_vma";c.module="mm";c.ip=ip;std::string prefix="/output/copy"+std::to_string(copy);
  c.first=load("/inactive.o",c.name.c_str(),"/fields.tsv",prefix+"-original");c.second=load("/active.o",c.name.c_str(),"/fields.tsv",prefix+"-proposed");loads<<copy<<','<<c.first.rc<<','<<c.second.rc<<'\n';check("original admits",c.first.rc,0);check("proposal admits",c.second.rc,0);if(c.first.fd<0||c.second.fd<0)return 5;
  int a=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC),b=btf__find_by_name_kind(bpf_object__btf(c.second.object),c.name.c_str(),BTF_KIND_FUNC);check("same export ID",a,b);if(a<=0||errors)return 6;
  c.entry={unsigned(nid),unsigned(a),unsigned(c.first.fd),unsigned(c.second.fd)};c.first_target=target(c.first,a,prefix+"-original");c.second_target=target(c.second,b,prefix+"-proposed");
  p.manager=load("/manager.o",nullptr,nullptr,prefix+"-manager");if(p.manager.fd<0)return 7;p.r.count=1;p.r.entries[0]=c.entry;
  check("open",request(p.manager,p.r,journal,"open"),0);p.r.operation=5;p.r.probe_address=c.ip;check("read native",request(p.manager,p.r,journal,"read"),0);c.before[0]=p.r.probe_first;c.before[1]=p.r.probe_second;
 }
 auto *pulses=(Pulses*)mmap(nullptr,sizeof(Pulses),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(pulses==MAP_FAILED)return 8;memset(pulses,0,sizeof(*pulses));
 pid_t child=fork();if(!child)pulse_worker(pulses,dense);if(child<0)return 9;
 while(!__atomic_load_n(&pulses->ready,__ATOMIC_ACQUIRE))usleep(1000);
 check("unselected child PID",pulses->pid,child);check("child is not selected PID1",child>1,1);check("worker pinned CPU1",pulses->affinity,0);
 auto wait_window=[&](int copy,int round,const char *label,unsigned microseconds){auto begin=ticks();usleep(microseconds);auto end=ticks();windows<<copy<<','<<round<<','<<label<<','<<begin<<','<<end<<'\n';windows.flush();};
 auto effect=[&](unsigned version){auto a=arena();check("selected RO",mprotect(a.p+a.page,a.page,PROT_READ),0);check("selected RW",mprotect(a.p+a.page,a.page,PROT_READ|PROT_WRITE),0);check("selected version effect",mapping_count(a.p,a.page),version==2?3:1);check("selected content",a.p[0]==17&&a.p[a.page]==29&&a.p[2*a.page]==43,1);check("selected release",munmap(a.area,5*a.page),0);};
 for(int copy=0;copy<3;++copy)for(int round=0;round<2;++round){auto &p=pairs[copy];
  wait_window(copy,round,"native-baseline",100000);wait_window(copy,round,"sleep-control",200000);
  for(unsigned step=0;step<3;++step){unsigned to=step==2?0:step==0?(round?2:1):(round?1:2);const char *label=step==0?"cold-link":step==1?"hot-switch":"restore-native";
   wait_window(copy,round,"pre-request",100000);p.r.operation=to?1:4;p.r.from=p.r.state;p.r.to=to;
   auto begin=ticks();int rc=request(p.manager,p.r,journal,label);auto end=ticks();requests<<copy<<','<<round<<','<<label<<','<<p.r.from<<','<<to<<','<<rc<<','<<begin<<','<<end<<','<<end-begin<<'\n';requests.flush();check("publication succeeds",rc,0);
   check("actual entry bytes",code(p.manager,p.r,journal,bytes,p.c,to,label),1);if(rc)break;effect(to);
   wait_window(copy,round,"post-request",100000);
  }
 }
 __atomic_store_n(&pulses->stop,1,__ATOMIC_RELEASE);int status=0;check("worker wait",waitpid(child,&status,0),child);check("worker exit",status,0);check("worker original layout",pulses->final_vmas,1);check("worker unmap",pulses->unmap_rc,0);check("no dropped pulses",pulses->overflow,0);check("worker made progress",pulses->count>0,1);
 std::ofstream samples("/output/pulses.csv");samples<<"index,pid,begin_ns,end_ns,cpu_before,cpu_after,rc,content_errors\n";
 for(unsigned i=0;i<pulses->count;++i){auto &s=pulses->rows[i];samples<<i<<','<<child<<','<<s.begin<<','<<s.end<<','<<s.cpu_before<<','<<s.cpu_after<<','<<s.rc<<','<<s.bad<<'\n';if(s.rc||s.bad||s.cpu_before!=1||s.cpu_after!=1)++errors;}
 unsigned count=pulses->count;munmap(pulses,sizeof(*pulses));
 for(auto &p:pairs){p.r.operation=3;check("release",request(p.manager,p.r,journal,"release"),0);close(p.c.first);close(p.c.second);close(p.manager);}
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"clock\":\"CLOCK_MONOTONIC\",\"pulses\":"<<count<<",\"controller_cpu\":0,\"worker_cpu\":1,\"dense\":"<<dense<<"}";return errors?10:0;
}
int main(int argc,char **argv){bool dense=argc==2&&!strcmp(argv[1],"dense");if(argc>2||(argc==2&&!dense))return 2;int rc=experiment(dense);{std::ofstream result("/output/controller.rc");result<<rc<<'\n';}if(getpid()==1){int fd=open("/dev/console",O_WRONLY);if(fd>=0){dup2(fd,1);dup2(fd,2);::close(fd);}execl("/bin/busybox","busybox","sh","/export-results",(char*)nullptr);}return rc;}
