// SPDX-License-Identifier: GPL-2.0-only
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
#include <sched.h>
#include <atomic>
#include <thread>
#include <sys/stat.h>
static uint64_t stamp(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))_exit(90);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}

// Test machinery only: continuously run checked fstat work on each other CPU.
// Every successive CLOCK_MONOTONIC_RAW sample contributes to its histogram;
// retain all intervals >=2us, so pauses spanning an entire switch are visible.
struct PeerGap { uint64_t begin,end; };
struct PeerWork {
 unsigned cpu=0; uint64_t begin=0,end=0,operations=0,errors=0,maximum=0;
 uint64_t histogram[64]{}; std::vector<PeerGap> gaps; std::thread thread;
};
struct PeerGroup {
 std::atomic<bool> stop{false};std::atomic<unsigned> ready{0};PeerWork work[3];
 bool start(){
  for(unsigned i=0;i<3;++i){auto &w=work[i];w.cpu=i+1;w.gaps.reserve(65536);
   w.thread=std::thread([&,i](){auto &p=work[i];cpu_set_t set;CPU_ZERO(&set);CPU_SET(p.cpu,&set);
    if(sched_setaffinity(0,sizeof(set),&set)){++p.errors;++ready;return;}
    std::string name="/tmp/switch-peer-"+std::to_string(p.cpu);int fd=open(name.c_str(),O_CREAT|O_TRUNC|O_RDWR,0600);
    if(fd<0||write(fd,"PEERDATA",8)!=8){++p.errors;++ready;return;}
    p.begin=stamp();uint64_t previous=p.begin;++ready;
    while(!stop.load(std::memory_order_relaxed)){
     struct stat state{};int rc=fstat(fd,&state);auto now=stamp();auto gap=now-previous;
     p.errors+=rc!=0||state.st_size!=8||unsigned(sched_getcpu())!=p.cpu;++p.operations;
     ++p.histogram[gap?63-__builtin_clzll(gap):0];p.maximum=std::max(p.maximum,gap);
     if(gap>=2000)p.gaps.push_back({previous,now});previous=now;
    }p.end=previous;if(::close(fd))++p.errors;
   });
  }
  while(ready.load()!=3)usleep(1000);return true;
 }
 void finish(){stop.store(true);for(auto &p:work)if(p.thread.joinable())p.thread.join();}
 void output(){
  std::ofstream summary("/output/peers.csv"),gaps("/output/peer-gaps.csv"),histogram("/output/peer-histogram.csv");
  summary<<"cpu,begin_ns,end_ns,operations,errors,max_interval_ns,retained_gaps,threshold_ns\n";
  gaps<<"cpu,begin_ns,end_ns,interval_ns\n";histogram<<"cpu,log2_lower_ns,count\n";
  for(auto &p:work){summary<<p.cpu<<','<<p.begin<<','<<p.end<<','<<p.operations<<','<<p.errors<<','<<p.maximum<<','<<p.gaps.size()<<",2000\n";
   for(auto &g:p.gaps)gaps<<p.cpu<<','<<g.begin<<','<<g.end<<','<<g.end-g.begin<<'\n';
   for(unsigned b=0;b<64;++b)histogram<<p.cpu<<','<<b<<','<<p.histogram[b]<<'\n';
  }
 }
 ~PeerGroup(){finish();}
};

int main(int argc,char **argv){
 if(argc!=3)return 2;std::string route=argv[1],arm=argv[2];bool native=route=="native",task=route=="task",counted=arm=="counted",reverse=arm=="reverse";
 if(!native&&!task&&route!="direct")return 2;cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))return 3;
 unsigned samples=counted?2:31,units=counted?64:8192,warm=counted?16:1024;int errors=0;auto begin=stamp();
 std::ofstream calls("/output/calls.csv"),checks("/output/checks.csv"),requests("/output/requests.csv"),journal("/output/journal.csv"),patches("/output/entry-bytes.csv"),observations("/output/window-counts.csv");
 calls<<"route,phase,version,family,flags,repeat,units,elapsed_ns,errors\n";checks<<"phase,version,kind,result,expected,pass\n";requests<<"phase,from,to,elapsed_ns,result,scope,begin_ns,end_ns,slot_begin_ns,slot_end_ns\n";journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";patches<<"phase,module,function,version,trace_address,word0,word1,target,matched,dump_prefix\n";observations<<"phase,version,family,flags,repeat,units,original_calls,copy_calls\n";
 auto check=[&](unsigned phase,unsigned version,const std::string &kind,long got,long expected){bool pass=got==expected;checks<<phase<<','<<version<<','<<kind<<','<<got<<','<<expected<<','<<pass<<'\n';errors+=!pass;};
 Candidate c{};c.name="__x64_sys_dup3";c.module="fs";Loaded manager{};rt_entry_request request_data{};rt_task_component_views views;RtObserver observer;btf *types=nullptr;unsigned active=0;std::vector<unsigned> ids;
 if(!native){
  manager=load(task?"/task-manager.o":"/manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 4;
  if(task){int rc=views.open(manager,"/task-components.json",counted,false,0,LoadContext::syscall);if(rc)return 5;for(auto &p:views.programs)ids.push_back(p.id);}
  else{
   c.first=load("/component.o",c.name.c_str(),"/fields.tsv","/output/original");c.second=load("/component.o",c.name.c_str(),"/fields.tsv","/output/copy");if(c.first.rc||c.second.rc)return 6;
   types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 7;int nid=btf__find_by_name_kind(types,c.name.c_str(),BTF_KIND_FUNC),cid=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC);if(nid<=0||cid<=0||btf__find_by_name_kind(bpf_object__btf(c.second.object),c.name.c_str(),BTF_KIND_FUNC)!=cid)return 8;
   auto file=llvm::MemoryBuffer::getFile("/site.json");if(!file)return 9;auto parsed=llvm::json::parse((*file)->getBuffer());auto *entries=parsed?parsed->getAsObject()->getArray("entries"):nullptr;if(!entries||entries->size()!=1)return 9;auto address=(*entries)[0].getAsObject()->getInteger("trace_address");if(!address)return 9;c.ip=*address;
   c.first_target=target(c.first,cid,"/output/original");c.second_target=target(c.second,cid,"/output/copy");if(!c.first_target||!c.second_target)return 10;c.entry={unsigned(nid),unsigned(cid),unsigned(c.first.fd),unsigned(c.second.fd)};request_data.count=1;request_data.entries[0]=c.entry;c.bindings[0].dump="original";c.bindings[1].dump="copy";
   for(auto *p:{&c.first,&c.second}){bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(p->fd,&info,&size))return 11;ids.push_back(info.id);}
   request_data.entries[0].compiled_function=0;if(request(manager,request_data,journal,"invalid-cold-open")>=0||request_data.descriptor>=0)return 12;request_data.entries[0]=c.entry;if(request(manager,request_data,journal,"open"))return 13;
   request_data.operation=5;request_data.probe_address=c.ip;if(request(manager,request_data,journal,"native-before")||request_data.probe_result)return 14;c.before[0]=request_data.probe_first;c.before[1]=request_data.probe_second;
   if(counted){std::ofstream("/output/sample-attachments.csv")<<"function,version,slot,rc\n";if(!observer.open("/sample-plan.json","/global-observer.o",true))return 15;observer.attach(c.first.fd,c.name,1);observer.attach(c.second.fd,c.name,2);}
  }
 }
 auto prepared=stamp();std::ofstream("/output/qualification.csv")<<"elapsed_ns\n"<<prepared-begin<<'\n';
 int regular=open("/tmp/dup3-file",O_CREAT|O_TRUNC|O_RDWR,0600),pipe_fds[2];if(regular<0||pipe(pipe_fds))return 16;const char bytes[]="same-file-bytes";if(write(regular,bytes,sizeof(bytes))!=sizeof(bytes))return 17;auto fixed_fd=[](int fd,int wanted){int result=fcntl(fd,F_DUPFD_CLOEXEC,wanted);if(result!=wanted){if(result>=0)::close(result);return -1;}::close(fd);return result;};regular=fixed_fd(regular,200);pipe_fds[0]=fixed_fd(pipe_fds[0],201);pipe_fds[1]=fixed_fd(pipe_fds[1],202);if(regular<0||pipe_fds[0]<0||pipe_fds[1]<0)return 18;int destination=fcntl(regular,F_DUPFD_CLOEXEC,203);if(destination!=203)return 18;
 PeerGroup peers;if(!peers.start())return 30;uint64_t slot_begin=0;
 auto snapshot=[&](unsigned version,unsigned long long &value){value=0;if(!counted)return true;if(!task)return observer.count_snapshot(version,value);struct Key{unsigned pid,slot;}key{unsigned(getpid()),(version-1)*16};unsigned long long actual=0;int rc=bpf_map_lookup_elem(views.counts,&key,&actual);if(rc&&errno!=ENOENT)return false;value=rc?0:actual;return true;};
 auto select=[&](unsigned phase,unsigned desired){if(native)desired=0;if(!native&&!task&&!code(manager,request_data,journal,patches,c,active,"before-"+std::to_string(phase)))return false;int rc=0;slot_begin=stamp();while(stamp()<slot_begin+100000000)usleep(1000);auto start=stamp();if(task)rc=rt_task_view_select(manager.object,desired?views.views.at(desired-1):-1);else if(!native){request_data.operation=1;request_data.from=active;request_data.to=desired;rc=request(manager,request_data,journal,"select-"+std::to_string(phase));}auto end=stamp();requests<<phase<<','<<active<<','<<desired<<','<<end-start<<','<<rc<<','<<(task?"self task-view select API wall":native?"native sham clock wall":"global select API plus journal wall")<<','<<start<<','<<end<<','<<slot_begin<<','<<slot_begin+500000000<<'\n';requests.flush();if(rc)return false;active=desired;return native||task||code(manager,request_data,journal,patches,c,active,"after-"+std::to_string(phase));};
 unsigned order[]={0,reverse?2u:1u,0,reverse?1u:2u,0};
 unsigned phases=counted?5:20;for(unsigned phase=0;phase<phases;++phase){if(!select(phase,order[phase%5]))return 19;
  for(unsigned family=0;family<2;++family){int source=family?pipe_fds[0]:regular;std::string label=family?"pipe":"file";
   for(int flags:{0,O_CLOEXEC}){auto got=syscall(SYS_dup3,source,destination,flags);check(phase,active,label+"-valid-"+std::to_string(flags),got,destination);check(phase,active,label+"-flag-"+std::to_string(flags),fcntl(destination,F_GETFD)&FD_CLOEXEC,flags?FD_CLOEXEC:0);}
   for(auto item:{std::tuple<int,int,int,int>{source,source,0,EINVAL},{source,destination,O_NONBLOCK,EINVAL},{-1,destination,0,EBADF},{source,-1,0,EBADF}}){errno=0;auto got=syscall(SYS_dup3,std::get<0>(item),std::get<1>(item),std::get<2>(item));check(phase,active,label+"-refusal",got==-1?errno:0,std::get<3>(item));}
   if(syscall(SYS_dup3,source,destination,0)!=destination)return 20;
   if(family){char value=0;if(write(pipe_fds[1],"Q",1)!=1||read(destination,&value,1)!=1)return 21;check(phase,active,"shared-pipe-byte",value,'Q');}
   else{char value=0;if(lseek(regular,3,SEEK_SET)!=3||read(destination,&value,1)!=1)return 22;check(phase,active,"shared-file-byte",value,bytes[3]);check(phase,active,"shared-file-offset",lseek(regular,0,SEEK_CUR),4);}
   for(int flags:{0,O_CLOEXEC}){
    for(unsigned n=0;n<warm;++n)if(syscall(SYS_dup3,source,destination,flags)!=destination)return 23;
    for(unsigned repeat=0;repeat<samples;++repeat){unsigned long long before[2]{},after[2]{};if(counted&&(!snapshot(1,before[0])||!snapshot(2,before[1])))return 24;
     unsigned bad=0;auto start=stamp();for(unsigned n=0;n<units;++n)bad+=syscall(SYS_dup3,source,destination,flags)!=destination;auto end=stamp();errors+=bad;
     calls<<route<<','<<phase<<','<<active<<','<<label<<','<<flags<<','<<repeat<<','<<units<<','<<end-start<<','<<bad<<'\n';calls.flush();
     if(counted){if(!snapshot(1,after[0])||!snapshot(2,after[1])||after[0]<before[0]||after[1]<before[1])return 25;observations<<phase<<','<<active<<','<<label<<','<<flags<<','<<repeat<<','<<units<<','<<after[0]-before[0]<<','<<after[1]-before[1]<<'\n';observations.flush();}
    }
   }
  }checks.flush();while(stamp()<slot_begin+500000000)usleep(1000);
 }
 if(!select(phases,0))return 26;while(stamp()<slot_begin+500000000)usleep(1000);peers.finish();peers.output();for(auto &p:peers.work)errors+=p.errors;
 if(!native){if(task){for(unsigned v=0;v<views.views.size();++v)views.detach(v);views.close_producers();}else{request_data.operation=4;if(request(manager,request_data,journal,"rollback"))++errors;if(!code(manager,request_data,journal,patches,c,0,"restored"))++errors;if(counted)observer.finish();request_data.operation=3;if(request(manager,request_data,journal,"release"))++errors;btf__free(types);close(c.first);close(c.second);}close(manager);}
 // Cost-only protocol: this image deliberately retains published global graphs.
 // Record registry liveness after native restoration; do not claim reclamation.
 std::ofstream release("/output/retained.csv");release<<"program_id,live\n";for(auto id:ids){int fd=bpf_prog_get_fd_by_id(id);int live=fd>=0?1:errno==ENOENT?0:-errno;if(fd>=0)::close(fd);release<<id<<','<<live<<'\n';errors+=live<0;}
 for(auto fd:{regular,pipe_fds[0],pipe_fds[1],destination})if(::close(fd))++errors;
 std::ofstream("/output/summary.csv")<<"route,arm,errors,counted,reverse,samples,units,warm,root_instances,round_ns,clock\n"<<route<<','<<arm<<','<<errors<<','<<counted<<','<<reverse<<','<<samples<<','<<units<<','<<warm<<','<<ids.size()<<','<<stamp()-begin<<",CLOCK_MONOTONIC_RAW\n";return errors?1:0;
}
