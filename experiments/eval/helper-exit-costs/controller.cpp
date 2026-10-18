// SPDX-License-Identifier: GPL-2.0-only
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
#include <sched.h>
#include <sys/socket.h>
static uint64_t stamp(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))_exit(90);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static std::string clock_name(){std::ifstream f("/sys/devices/system/clocksource/clocksource0/current_clocksource");std::string s;f>>s;return s;}

// An exec helper retains cold loader state. Pipes rendezvous and Linux
// pidfd_getfd transfers real immutable-view and manager descriptors.
struct BootstrapReceipt { unsigned ids[4];int descriptors[5]; };
static int bootstrap_helper(int ready,int release,bool counted){
 Loaded manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 41;
 rt_task_component_views component;int rc=component.open(manager,"/task-components.json",counted,true,0,LoadContext::syscall);if(rc)return 42;
 if(component.programs.size()!=4||component.views.size()!=2)return 43;
 BootstrapReceipt receipt{};for(unsigned i=0;i<4;++i)receipt.ids[i]=component.programs[i].id;
 receipt.descriptors[0]=bpf_object__find_map_fd_by_name(manager.object,"task_requests");
 receipt.descriptors[1]=bpf_program__fd(bpf_object__find_program_by_name(manager.object,"task_control"));
 receipt.descriptors[2]=component.views[0];receipt.descriptors[3]=component.views[1];receipt.descriptors[4]=component.counts;
 if(write(ready,&receipt,sizeof(receipt))!=sizeof(receipt))return 44;::close(ready);
 char done=0;if(read(release,&done,1)!=1||done!='R')return 45;::close(release);
 component.detach_observers();component.close_producers();close(manager);return 0;
}
static int receive_bootstrap(int ready,pid_t helper,bool counted,rt_task_component_views &component,int &map,int &program,std::vector<unsigned> &ids){
 BootstrapReceipt receipt{};if(read(ready,&receipt,sizeof(receipt))!=sizeof(receipt))return -EPROTO;::close(ready);
 int pidfd=syscall(SYS_pidfd_open,helper,0);if(pidfd<0)return -errno;
 int descriptors[5];unsigned count=counted?5:4;
 for(unsigned i=0;i<count;++i){descriptors[i]=syscall(SYS_pidfd_getfd,pidfd,receipt.descriptors[i],0);if(descriptors[i]<0){int error=-errno;for(unsigned j=0;j<i;++j)::close(descriptors[j]);::close(pidfd);return error;}}
 ::close(pidfd);map=descriptors[0];program=descriptors[1];component.views={descriptors[2],descriptors[3]};if(counted)component.counts=descriptors[4];
 for(unsigned i=0;i<4;++i){ids.push_back(receipt.ids[i]);component.programs.push_back({i/2,(i/2)*RT_TASK_EXPORTS+i%2,receipt.ids[i],i%2?"__x64_sys_exit_group":"__x64_sys_exit"});}
 return 0;
}
int main(int argc,char **argv){
 if(argc==5&&std::string(argv[1])=="--loader")return bootstrap_helper(atoi(argv[2]),atoi(argv[3]),atoi(argv[4]));
 if(argc!=2)return 2;std::string arm=argv[1];bool helper=arm.rfind("helper-",0)==0;if(helper)arm=arm.substr(7);bool native=arm=="native",counted=arm=="counted",reverse=arm=="reverse";
 if(!native&&!counted&&arm!="forward"&&!reverse)return 2;
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 3;
 auto round_begin=stamp();std::string first_clock=clock_name();int errors=0;Loaded manager{};rt_task_component_views component;std::vector<unsigned> ids;
 std::ofstream jobs("/output/jobs.csv"),batches("/output/batches.csv"),requests("/output/requests.csv"),calls("/output/calls.csv");
 jobs<<"phase,version,family,repeat,job,pid,status,expected,bytes,pass,exit_to_wait_ns\n";
 batches<<"phase,version,family,repeat,units,elapsed_ns,errors,cpu\n";
 requests<<"phase,from,to,elapsed_ns,result,scope\n";
 calls<<"version,function,slot,calls\n";
 int control_map=-1,control_program=-1,channel=-1;pid_t helper_pid=-1;
 if(helper&&!native){
  int ready[2],release[2];if(pipe(ready)||pipe(release))return 30;helper_pid=fork();
  if(helper_pid==0){::close(ready[0]);::close(release[1]);std::string to=std::to_string(ready[1]),from=std::to_string(release[0]);execl("/controller","controller","--loader",to.c_str(),from.c_str(),counted?"1":"0",(char*)nullptr);_exit(31);}
  ::close(ready[1]);::close(release[0]);if(helper_pid<0)return 32;channel=release[1];
  int rc=receive_bootstrap(ready[0],helper_pid,counted,component,control_map,control_program,ids);if(rc){std::ofstream("/output/transfer-error")<<rc;return 33;}
 }else if(!native){
  manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 4;
  int rc=component.open(manager,"/task-components.json",counted,true,0,LoadContext::syscall);if(rc){std::ofstream("/output/open-error")<<rc;return 5;}
  for(const auto &p:component.programs)ids.push_back(p.id);
 }
 std::ofstream("/output/parent-status.txt")<<contents("/proc/self/status");
 std::ofstream("/output/parent-maps.txt")<<contents("/proc/self/maps");
 std::ofstream("/output/qualification.csv")<<"elapsed_ns\n"<<stamp()-round_begin<<'\n';
 std::vector<unsigned char> data(262144);for(unsigned i=0;i<data.size();++i)data[i]=(i*29+17)&255;
 int payload=open("/tmp/payload",O_WRONLY|O_CREAT|O_TRUNC,0600);if(payload<0)return 6;
 for(size_t at=0;at<data.size();){ssize_t n=write(payload,data.data()+at,data.size()-at);if(n<=0)return 7;at+=n;}if(::close(payload))return 8;
 auto *child_mark=(uint64_t*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(child_mark==MAP_FAILED)return 9;
 std::string expected=contents("/expected-sha256");while(!expected.empty()&&(expected.back()=='\n'||expected.back()=='\r'))expected.pop_back();expected+="  /tmp/payload\n";
 unsigned active=0;
 auto select=[&](unsigned phase,unsigned wanted){unsigned target=native?0:wanted;auto begin=stamp();int rc=native?0:(helper?rt_task_view_select_fds(control_map,control_program,target?component.views.at(target-1):-1):rt_task_view_select(manager.object,target?component.views.at(target-1):-1));auto end=stamp();requests<<phase<<','<<active<<','<<target<<','<<end-begin<<','<<rc<<','<<(native?"native sham clock wall":"self task-view select API wall")<<'\n';requests.flush();if(rc)return false;active=target;return true;};
 auto job=[&](unsigned phase,unsigned family,unsigned repeat,unsigned number,bool record){
  int out[2];if(pipe2(out,O_CLOEXEC))return false;__atomic_store_n(child_mark,0,__ATOMIC_RELEASE);pid_t pid=fork();
  if(pid==0){::close(out[0]);if(family==2){if(dup2(out[1],STDOUT_FILENO)<0)_exit(91);::close(out[1]);execl("/bin/busybox","busybox","sha256sum","/tmp/payload",(char*)nullptr);_exit(92);}
   ::close(out[1]);__atomic_store_n(child_mark,stamp(),__ATOMIC_RELEASE);syscall(family?SYS_exit_group:SYS_exit,37);_exit(93);
  }
  ::close(out[1]);if(pid<0){::close(out[0]);return false;}int status=-1;pid_t waited;do{waited=waitpid(pid,&status,0);}while(waited<0&&errno==EINTR);auto ended=stamp();std::string output;char buf[256];ssize_t n;
  while((n=read(out[0],buf,sizeof(buf)))>0)output.append(buf,n);bool io_ok=n==0;::close(out[0]);auto started=__atomic_load_n(child_mark,__ATOMIC_ACQUIRE);unsigned want=family==2?0:37;
  bool pass=waited==pid&&WIFEXITED(status)&&unsigned(WEXITSTATUS(status))==want&&io_ok&&(family==2?output==expected:output.empty())&&(family==2?started==0:started&&started<=ended);
  if(record)jobs<<phase<<','<<active<<','<<family<<','<<repeat<<','<<number<<','<<pid<<','<<(WIFEXITED(status)?WEXITSTATUS(status):-1)<<','<<want<<','<<output.size()<<','<<pass<<','<<(started?ended-started:0)<<'\n';return pass;
 };
 unsigned samples=counted?2:13;unsigned order[]={0,reverse?2u:1u,0,reverse?1u:2u,0};
 for(unsigned phase=0;phase<5;++phase){if(!select(phase,order[phase]))return 10;
  for(unsigned family=0;family<3;++family){for(unsigned n=0;n<2;++n)if(!job(phase,family,0,n,false))return 11;
   unsigned units=counted?(family==2?2:4):(family==2?8:32);
   for(unsigned repeat=0;repeat<samples;++repeat){unsigned bad=0;auto begin=stamp();for(unsigned n=0;n<units;++n)bad+=!job(phase,family,repeat,n,true);auto end=stamp();errors+=bad;batches<<phase<<','<<active<<','<<family<<','<<repeat<<','<<units<<','<<end-begin<<','<<bad<<','<<sched_getcpu()<<'\n';batches.flush();jobs.flush();}
  }
 }
 if(!select(5,0))return 12;
 if(counted){for(const auto &p:component.programs){unsigned long long total=0;struct Key{unsigned pid,slot;}key{},next{};bool first=true;
   while(!bpf_map_get_next_key(component.counts,first?nullptr:&key,&next)){key=next;first=false;if(key.slot==p.slot){unsigned long long value=0;if(bpf_map_lookup_elem(component.counts,&key,&value))return 13;total+=value;}}
   calls<<p.version<<','<<p.function<<','<<p.slot<<','<<total<<'\n';unsigned want=p.function=="__x64_sys_exit"?10:16;errors+=total!=want;
  }
 }
 calls.flush();if(!native){component.detach_observers();if(component.counts>=0){::close(component.counts);component.counts=-1;}component.close_producers();if(helper){::close(control_map);::close(control_program);char done='R';if(write(channel,&done,1)!=1)return 34;::close(channel);int status=-1;if(waitpid(helper_pid,&status,0)!=helper_pid||!WIFEXITED(status)||WEXITSTATUS(status))return 35;std::ofstream("/output/helper-release.csv")<<"exited,status\n1,0\n";}else close(manager);}
 std::ofstream released("/output/released.csv");released<<"program_id,live\n";
 for(auto id:ids){int live=-1;for(unsigned n=0;n<5000;++n){int fd=bpf_prog_get_fd_by_id(id);if(fd>=0){::close(fd);live=1;}else live=errno==ENOENT?0:-errno;if(!live)break;usleep(1000);}released<<id<<','<<live<<'\n';errors+=live!=0;}
 munmap(child_mark,4096);std::string last_clock=clock_name();errors+=first_clock.empty()||first_clock!=last_clock;
 std::ofstream("/output/summary.csv")<<"arm,errors,counted,reverse,samples,round_ns,timing_source,clock_before,clock_after,cpu\n"<<arm<<','<<errors<<','<<counted<<','<<reverse<<','<<samples<<','<<stamp()-round_begin<<",CLOCK_MONOTONIC_RAW,"<<first_clock<<','<<last_clock<<','<<sched_getcpu()<<'\n';return errors?1:0;
}
