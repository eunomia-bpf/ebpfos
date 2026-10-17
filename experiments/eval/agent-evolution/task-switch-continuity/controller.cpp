// SPDX-License-Identifier: GPL-2.0-only
#define WK_AGENT_CONTROLLER_LIBRARY
#include "../task-agent/controller.cpp"
#undef WK_AGENT_CONTROLLER_LIBRARY
#include <atomic>
#include <new>
#include <sys/stat.h>
struct PulseState {std::atomic<unsigned>stop{0};uint64_t samples=0,errors=0;int pid=0,before=0,after=0;};
static int pulse_worker(int backing,PulseState*state,int ready,unsigned period_ns){
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(1,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))return 41;
 state->pid=getpid();state->before=maps();std::ofstream pulses("/output/pulses.csv");pulses<<"sequence,pid,cpu,begin_ns,end_ns,duration_ns,errors\n";
 char token='R';if(write(ready,&token,1)!=1)return 42;::close(ready);
 while(!state->stop.load(std::memory_order_acquire)){
  auto begin=stamp();int bad=0;const unsigned long address=0x5000000000UL;auto result=eval_native_mmap(address,4096,3,MAP_SHARED,backing,28672UL);
  if(result==-1)++bad;else{auto*p=(unsigned char*)result;if((unsigned long)result!=address||p[0]!=17)++bad;p[0]=41;if(p[0]!=41)++bad;p[0]=17;if(munmap(p,4096))++bad;}
  auto end=stamp();pulses<<state->samples<<','<<getpid()<<','<<sched_getcpu()<<','<<begin<<','<<end<<','<<end-begin<<','<<bad<<'\n';++state->samples;state->errors+=bad;if(bad)break;
  // This is the observer's cadence, not a source-work cap or a pause bound.
  while(period_ns&&stamp()-begin<period_ns)std::atomic_signal_fence(std::memory_order_seq_cst);
  if(state->samples%32==0)sched_yield();
 }
 pulses.flush();state->after=maps();return state->errors?43:0;
}
static int continuity(bool reverse,unsigned period_ns=20000,bool separate_backing=false){
 alarm(120);int errors=0;std::ofstream checks("/output/checks.csv"),requests("/output/requests.csv"),samples("/output/samples.csv"),admissions("/output/admissions.csv"),releases("/output/releases.csv");
 checks<<"check,actual,expected,passed\n";requests<<"copy,round,phase,version,rc,begin_ns,end_ns,wall_ns\n";samples<<"copy,round,phase,client,version,pid,units,completed,mmap_calls,munmap_calls,retries,errors,maps_before,maps_after,duration_ns\n";admissions<<"copy,version,load_rc,compiled_id,native_id,target,program_id,view_fd\n";releases<<"program_id,released\n";
 auto check=[&](const char*label,long actual,long expected){checks<<label<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 auto interval=[&](int copy,int round,const char*phase,int version,int rc,uint64_t begin,uint64_t end){requests<<copy<<','<<round<<','<<phase<<','<<version<<','<<rc<<','<<begin<<','<<end<<','<<end-begin<<'\n';requests.flush();};
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);check("controller CPU0",sched_setaffinity(0,sizeof(affinity),&affinity),0);
 int backing=syscall(SYS_memfd_create,"task-continuity",0);if(backing<0||ftruncate(backing,32768))return 2;auto*seed=(unsigned char*)mmap(nullptr,32768,3,MAP_SHARED,backing,0);if(seed==MAP_FAILED)return 3;for(unsigned i=0;i<32768;i+=4096)seed[i]=17;check("seed unmap",munmap(seed,32768),0);
 int worker_backing=backing;if(separate_backing){worker_backing=syscall(SYS_memfd_create,"worker-continuity",0);if(worker_backing<0||ftruncate(worker_backing,32768))return 15;auto*worker_seed=(unsigned char*)mmap(nullptr,32768,3,MAP_SHARED,worker_backing,0);if(worker_seed==MAP_FAILED)return 16;for(unsigned i=0;i<32768;i+=4096)worker_seed[i]=17;check("worker seed unmap",munmap(worker_seed,32768),0);}
 struct stat parent_stat{},worker_stat{};check("parent backing stat",fstat(backing,&parent_stat),0);check("worker backing stat",fstat(worker_backing,&worker_stat),0);check("actual backing identity",parent_stat.st_dev==worker_stat.st_dev&&parent_stat.st_ino==worker_stat.st_ino,!separate_backing);
 auto*shared=mmap(nullptr,sizeof(PulseState),3,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(shared==MAP_FAILED)return 4;auto*state=new(shared)PulseState;int ready[2];if(pipe(ready))return 5;auto worker=fork();
 if(!worker){::close(ready[0]);if(separate_backing)::close(backing);int rc=pulse_worker(worker_backing,state,ready[1],period_ns);_exit(rc);}if(separate_backing)::close(worker_backing);
 check("worker fork",worker>1,1);::close(ready[1]);char token=0;check("worker ready",read(ready[0],&token,1),1);check("worker ready token",token,'R');::close(ready[0]);
 if(errors)return 6;auto baseline_begin=stamp();usleep(200000);interval(-1,-1,"baseline-before",-1,0,baseline_begin,stamp());
 auto cold_begin=stamp();auto manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 7;auto*native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 8;int nid=btf__find_by_name_kind(native,"__x64_sys_mmap",BTF_KIND_FUNC);btf__free(native);if(nid<=0)return 9;
 std::array<std::array<int,2>,3>views;std::vector<unsigned>ids;
 for(int copy=0;copy<3;++copy)for(int version=0;version<2;++version){auto prefix="/output/copy"+std::to_string(copy)+"-version"+std::to_string(version);auto file="/v"+std::to_string(version)+".o";auto p=load(file.c_str(),"__x64_sys_mmap","/fields.tsv",prefix);check("real body admits",p.rc,0);if(p.rc)return 10;int cid=btf__find_by_name_kind(bpf_object__btf(p.object),"__x64_sys_mmap",BTF_KIND_FUNC);if(cid<=0)return 11;auto address=target(p,cid,prefix);bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(p.fd,&info,&size))return 12;ids.push_back(info.id);
  rt_task_request request{};request.operation=1;request.count=1;request.generation=600+2*copy+version;request.sources[0]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};int view=rt_task_view_request(manager.object,&request);views[copy][version]=view;admissions<<copy<<','<<version<<','<<p.rc<<','<<cid<<','<<nid<<','<<address<<','<<info.id<<','<<view<<'\n';admissions.flush();close(p);if(view<0)return 13;
 }interval(-1,-1,"cold-cohort-load",-1,0,cold_begin,stamp());
 for(int position=0;position<3&&!errors;++position){int copy=reverse?2-position:position;for(int round=0;round<2;++round)for(int form=0;form<4;++form){int version=form==1?1:form==3?-1:0;const char*phase=form==0?"original":form==1?"proposal":form==2?"original-restored":"native-restored";auto begin=stamp();int rc=rt_task_view_select(manager.object,version<0?-1:views[copy][version]);auto end=stamp();interval(copy,round,phase,version,rc,begin,end);check("select real task view",rc,0);
   for(char mode:{'L','N'}){auto s=work(backing,mode,64);unsigned retries=mode=='L'&&version!=1?64:0;check("selected PID",s.pid,getpid());check("complete selected work",s.completed,64);check("selected data/address",s.errors,0);check("selected VMA restored",s.after,s.before);check("selected retries",s.retries,retries);check("selected mmap calls",s.mmap_calls,64+retries);check("selected munmap calls",s.munmap_calls,64+retries);samples<<copy<<','<<round<<','<<phase<<','<<mode<<','<<version<<','<<s.pid<<','<<s.units<<','<<s.completed<<','<<s.mmap_calls<<','<<s.munmap_calls<<','<<s.retries<<','<<s.errors<<','<<s.before<<','<<s.after<<','<<s.ns<<'\n';samples.flush();}
  }}
 check("final native selection",rt_task_view_select(manager.object,-1),0);auto retire_begin=stamp();for(auto&pair:views)for(int view:pair)::close(view);close(manager);for(unsigned id:ids){bool gone=false;for(unsigned n=0;n<200;++n){int fd=bpf_prog_get_fd_by_id(id);if(fd<0){gone=errno==ENOENT;break;}::close(fd);usleep(1000);}releases<<id<<','<<gone<<'\n';check("graph released",gone,1);}interval(-1,-1,"graph-retirement",-1,0,retire_begin,stamp());
 baseline_begin=stamp();usleep(200000);interval(-1,-1,"baseline-after",-1,0,baseline_begin,stamp());state->stop.store(1,std::memory_order_release);int status=0;check("wait worker",waitpid(worker,&status,0),worker);check("worker exit",status,0);check("worker PID",state->pid,worker);check("worker errors",state->errors,0);check("worker VMA restored",state->after,state->before);check("worker samples",state->samples>1000,1);
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"reverse\":"<<reverse<<",\"selected_pid\":"<<getpid()<<",\"worker_pid\":"<<worker<<",\"worker_samples\":"<<state->samples<<",\"worker_maps_before\":"<<state->before<<",\"worker_maps_after\":"<<state->after<<",\"worker_errors\":"<<state->errors<<",\"requested_period_ns\":"<<period_ns<<",\"separate_backing\":"<<separate_backing<<",\"parent_backing_dev\":"<<parent_stat.st_dev<<",\"parent_backing_ino\":"<<parent_stat.st_ino<<",\"worker_backing_dev\":"<<worker_stat.st_dev<<",\"worker_backing_ino\":"<<worker_stat.st_ino<<",\"clock\":\"CLOCK_MONOTONIC\"}";::close(backing);munmap(shared,sizeof(PulseState));return errors?14:0;
}
int main(int argc,char**argv){if((argc!=2&&argc!=4)||(strcmp(argv[1],"forward")&&strcmp(argv[1],"reverse"))||(argc==4&&((strcmp(argv[2],"shared")&&strcmp(argv[2],"separate"))||(strcmp(argv[3],"paced")&&strcmp(argv[3],"unpaced")))))return 2;return continuity(!strcmp(argv[1],"reverse"),argc==4&&!strcmp(argv[3],"unpaced")?0:20000,argc==4&&!strcmp(argv[2],"separate"));}
