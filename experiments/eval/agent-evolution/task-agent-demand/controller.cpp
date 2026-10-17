// SPDX-License-Identifier: GPL-2.0-only
#define WK_AGENT_CONTROLLER_LIBRARY
#include "../task-agent/controller.cpp"
#undef WK_AGENT_CONTROLLER_LIBRARY
#include "../task-agent-shared-mm/shared_control.h"
#include "../../../rt-live/task_components.h"
#include <termios.h>
#include "../../../rt-live/component_artifact.h"

static int regime(bool reverse,bool short_circuit=false,bool matched_episodes=false,bool observed=false,bool binary=false,bool demand=false,unsigned legacy_units=1048576){
 alarm(360);int errors=0;
 std::ofstream checks("/output/checks.csv"),samples("/output/samples.csv"),windows("/output/windows.csv"),requests("/output/requests.csv"),admissions("/output/admissions.csv"),trials("/output/trials.csv"),decisions("/output/decisions.csv"),releases("/output/releases.csv");
 checks<<"check,actual,expected,passed\n";
 samples<<"copy,phase,client,version,actor,pid,units,completed,mmap_calls,munmap_calls,retries,errors,maps_before,maps_after,duration_ns\n";
 windows<<"copy,phase,client,version,units,begin_ns,end_ns,wall_ns\n";
 requests<<"copy,phase,version,rc,begin_ns,end_ns,wall_ns\n";
 admissions<<"copy,version,load_rc,compiled_id,native_id,target,program_id,view_fd,function\n";
 trials<<"copy,client,round,original_before_ns,proposal_ns,original_after_ns,original_before_calls,proposal_calls,original_after_calls,timing_pass,fewer_calls,passing\n";
 decisions<<"position,copy,client,was_kept,timing_pass,fewer_calls,minimum_saving_per4096_ns,remaining_units,qualification_begin_ns,decision_ns,cold_charge_ns,qualification_ns,cost_fits,keep\n";
 releases<<"program_id,released\n";
 std::ofstream episodes;
 if(matched_episodes){episodes.open("/output/episodes.csv");episodes<<"position,copy,phase,begin_ns,end_ns,wall_ns,cold_charge_ns\n";}
 auto check=[&](const char*label,long actual,long expected){checks<<label<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';if(actual!=expected)++errors;};
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);check("pin CPU0",sched_setaffinity(0,sizeof(affinity),&affinity),0);
 int backing=syscall(SYS_memfd_create,"agent-shared-mm",0);if(backing<0||ftruncate(backing,32768))return 9;auto*seed=(unsigned char*)mmap(nullptr,32768,3,MAP_SHARED,backing,0);if(seed==MAP_FAILED)return 10;for(unsigned i=0;i<32768;i+=4096)seed[i]=17;check("seed unmap",munmap(seed,32768),0);
 auto cold_begin=stamp();
 std::ofstream profile("/output/profile.csv");profile<<"pid,client,units,completed,retries,mmap_calls,munmap_calls,errors,maps_before,maps_after,duration_ns\n";
 for(char mode:{'L','N'}){auto x=work(backing,mode,4096);unsigned retry=mode=='L'?4096:0;
  check("profile same process",x.pid,getpid());check("profile complete",x.completed,4096);check("profile retries",x.retries,retry);check("profile mmap calls",x.mmap_calls,4096+retry);check("profile munmap calls",x.munmap_calls,4096+retry);check("profile data",x.errors,0);check("profile VMA restored",x.after,x.before);
  profile<<x.pid<<','<<mode<<','<<x.units<<','<<x.completed<<','<<x.retries<<','<<x.mmap_calls<<','<<x.munmap_calls<<','<<x.errors<<','<<x.before<<','<<x.after<<','<<x.ns<<'\n';
 }profile.close();if(errors)return 14;
 int tty=open("/dev/ttyS0",O_RDWR|O_NOCTTY);if(tty<0)return 15;termios attr{};if(tcgetattr(tty,&attr))return 16;cfmakeraw(&attr);if(tcsetattr(tty,TCSANOW,&attr))return 17;
 check("no preloaded proposal",access("/v1.o",F_OK),-1);
 auto proposal_wait_begin=stamp();
 std::string event="WK_POLICY_PROFILE {\"pid\":"+std::to_string(getpid())+",\"legacy_units\":4096,\"legacy_retries\":4096,\"legacy_calls\":8192,\"aligned_units\":4096,\"aligned_retries\":0,\"aligned_calls\":4096}\n";
 if(write(tty,event.data(),event.size())!=(ssize_t)event.size())return 18;
 unsigned long length=0;int arrived=open("/output/arrived-v1.o",O_WRONLY|O_CREAT|O_TRUNC,0600);if(arrived<0)return 21;
 int received=rt_receive_artifact(tty,arrived,binary,length);check("receive proposal",received,0);if(received)return 22;
 ::close(arrived);if(symlink("/output/arrived-v1.o","/v1.o"))return 25;::close(tty);
 std::ofstream("/output/transport.csv")<<"encoding,bytes\n"<<(binary?"binary":"hex")<<','<<length<<'\n';
 auto proposal_wait_end=stamp();auto manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 2;
 rt_task_component_views component;
 std::array<std::array<int,2>,3>views;for(auto &pair:views)pair={-1,-1};std::vector<unsigned>ids;
 std::ofstream admission_windows("/output/admission-windows.csv");admission_windows<<"copy,first_version,view_count,graphs_before,graphs_after,ready_views_before,ready_views_after,begin_ns,end_ns,wall_ns\n";
 auto load_views=[&](int copy,unsigned first,unsigned count){
  auto begin=stamp();auto before=component.programs.size();unsigned ready_before=0;for(int fd:component.views)ready_before+=fd>=0;
  int loaded=demand?component.open_range(manager,"/versions.json",first,count,observed,false,0):component.open(manager,"/versions.json",observed,false,0);
  check("requested real components admit",loaded,0);if(loaded){checks.flush();_exit(26);}
  for(unsigned i=before;i<component.programs.size();++i){auto &p=component.programs[i];unsigned c=p.version/2,v=p.version%2;int view=component.views[p.version];views[c][v]=view;ids.push_back(p.id);
   admissions<<c<<','<<v<<",0,"<<p.compiled_id<<','<<p.native_id<<','<<p.entry<<','<<p.id<<','<<view<<','<<p.function<<'\n';
  }admissions.flush();unsigned ready_after=0;for(int fd:component.views)ready_after+=fd>=0;
  check("only requested graph bodies loaded",component.programs.size()-before,2*count);check("only requested views loaded",ready_after-ready_before,count);
  auto end=stamp();admission_windows<<copy<<','<<first<<','<<count<<','<<before<<','<<component.programs.size()<<','<<ready_before<<','<<ready_after<<','<<begin<<','<<end<<','<<end-begin<<'\n';admission_windows.flush();
  if(observed){
   check("duplicate views refuse",component.open_range(manager,"/versions.json",first,count,true,false,0),-EEXIST);
   check("outside manifest refuses",component.open_range(manager,"/versions.json",6,1,true,false,0),-EINVAL);
   check("refusal preserves graph count",component.programs.size(),before+2*count);
  }
 };
 if(!demand)load_views(-1,0,6);
 auto cold_end=stamp();
 int commands[2],reports[2];if(pipe(commands)||pipe(reports))return 11;
 check("selected process group",setpgid(0,0),0);
 void*stack=mmap(nullptr,1<<20,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);if(stack==MAP_FAILED)return 13;
 SharedControl shared{backing,commands[0],reports[1],0,0};
 pid_t control=clone(shared_control,(char*)stack+(1<<20),CLONE_VM|SIGCHLD,&shared);
 for(unsigned i=0;i<10000&&!__atomic_load_n(&shared.marker,__ATOMIC_ACQUIRE);++i)usleep(1000);
 check("private address shared across CLONE_VM",__atomic_load_n(&shared.marker,__ATOMIC_ACQUIRE),control);
 check("native process group established",shared.group_rc,0);
 check("separate native process group",getpgid(control),control);
 std::ofstream sharing("/output/sharing.csv");sharing<<"selected_pid,selected_pgid,control_pid,control_pgid,private_marker,clone_vm,worker_uses_libc\n"<<getpid()<<','<<getpgrp()<<','<<control<<','<<getpgid(control)<<','<<shared.marker<<",1,0\n";sharing.close();
 check("held native process",control>1,1);::close(commands[0]);::close(reports[1]);
 auto select=[&](int copy,int version,const std::string&phase){auto begin=stamp();int rc=rt_task_view_select(manager.object,version<0?-1:views[copy][version]);auto end=stamp();requests<<copy<<','<<phase<<','<<version<<','<<rc<<','<<begin<<','<<end<<','<<end-begin<<'\n';requests.flush();check("select verified view",rc,0);};
 auto window=[&](int copy,const std::string&phase,char mode,int version,unsigned units){auto begin=stamp();auto chosen=work(backing,mode,units);Command command{mode,64};check("send held control",write(commands[1],&command,sizeof(command)),sizeof(command));Work native_work{};check("read held control",read(reports[0],&native_work,sizeof(native_work)),sizeof(native_work));
  std::array<Work,2>both{chosen,native_work};for(int actor=0;actor<2;++actor){auto&s=both[actor];unsigned count=actor?64:units,retry=mode=='L'&&(actor||version!=1)?count:0;check("same live PID",s.pid,actor?control:getpid());check("complete units",s.completed,count);check("data and address",s.errors,0);check("VMA restored",s.after,s.before);check("actual retries",s.retries,retry);check("actual mmap calls",s.mmap_calls,count+retry);check("actual munmap calls",s.munmap_calls,count+retry);check("clock advances",s.ns>0,1);
   samples<<copy<<','<<phase<<','<<mode<<','<<(actor?-1:version)<<','<<actor<<','<<s.pid<<','<<s.units<<','<<s.completed<<','<<s.mmap_calls<<','<<s.munmap_calls<<','<<s.retries<<','<<s.errors<<','<<s.before<<','<<s.after<<','<<s.ns<<'\n';
  }samples.flush();auto end=stamp();windows<<copy<<','<<phase<<','<<mode<<','<<version<<','<<units<<','<<begin<<','<<end<<','<<end-begin<<'\n';windows.flush();checks.flush();return chosen;
 };
 auto qualify=[&](int position,int copy,char mode,bool was_kept,unsigned remaining){
  auto begin=stamp();if(demand&&mode=='L')load_views(copy,2*copy,2);bool timing=true,fewer=true;uint64_t saving=UINT64_MAX;
  for(int round=0;round<3;++round){auto prefix=std::string(mode=='L'?"initial":"monitor")+std::to_string(round);select(copy,0,prefix+"-before");auto before=window(copy,prefix+"-before",mode,0,4096);select(copy,1,prefix+"-proposal");auto proposal=window(copy,prefix+"-proposal",mode,1,4096);select(copy,0,prefix+"-after");auto after=window(copy,prefix+"-after",mode,0,4096);
   auto minimum=std::min(before.ns,after.ns);bool fast=proposal.ns*100<minimum*95,less=proposal.mmap_calls<before.mmap_calls&&proposal.mmap_calls<after.mmap_calls;timing=timing&&fast;fewer=fewer&&less;saving=std::min(saving,minimum>proposal.ns?minimum-proposal.ns:0);
   trials<<copy<<','<<mode<<','<<round<<','<<before.ns<<','<<proposal.ns<<','<<after.ns<<','<<before.mmap_calls<<','<<proposal.mmap_calls<<','<<after.mmap_calls<<','<<fast<<','<<less<<','<<(fast&&less)<<'\n';trials.flush();
   // Qualification requires a conjunction, so no later trial can repair a
   // failed term. This stops measurement, never the component's useful work.
   if(short_circuit&&(!fast||!less))break;
  }
  auto decision_time=stamp();uint64_t cold=(position==0&&mode=='L')?cold_end-cold_begin:0,qualification=decision_time-begin+cold;bool fits=agent_cost_fits(qualification,saving,4096,remaining),keep=!errors&&timing&&fewer&&fits;
  decisions<<position<<','<<copy<<','<<mode<<','<<was_kept<<','<<timing<<','<<fewer<<','<<saving<<','<<remaining<<','<<begin<<','<<decision_time<<','<<cold<<','<<qualification<<','<<fits<<','<<keep<<'\n';decisions.flush();select(copy,keep?1:0,mode=='L'?(keep?"initial-keep":"initial-rollback"):(keep?"monitor-keep":"monitor-rollback"));return keep;
 };
 for(int position=0;position<3&&!errors&&!observed;++position){int copy=reverse?2-position:position;
  auto native_episode=[&](const char*side){auto begin=stamp();window(copy,std::string("native-legacy-")+side,'L',-1,legacy_units);window(copy,std::string("native-aligned-")+side,'N',-1,65536);window(copy,std::string("native-aligned-second-")+side,'N',-1,65536);window(copy,std::string("native-raw-")+side,'L',-1,64);auto end=stamp();episodes<<position<<','<<copy<<",native-"<<side<<','<<begin<<','<<end<<','<<end-begin<<",0\n";episodes.flush();};
  select(copy,-1,"native-before");
  if(matched_episodes)native_episode("before");else{window(copy,"native-legacy-before",'L',-1,legacy_units);window(copy,"native-aligned-before",'N',-1,65536);}
  auto episode_begin=stamp();
  bool first=qualify(position,copy,'L',false,legacy_units);window(copy,"deployed-legacy",'L',first?1:0,legacy_units);
  // Workload input changes while the previously chosen view remains selected.
  // The agent decision below sees only new measurements; it has no mode test.
  window(copy,"shifted-existing-view",'N',first?1:0,65536);
  bool next=qualify(position,copy,'N',first,65536);window(copy,"after-monitor",'N',next?1:0,65536);window(copy,"rollback-raw-probe",'L',next?1:0,64);
  select(copy,-1,"restore-native");
  if(matched_episodes){auto end=stamp();episodes<<position<<','<<copy<<",agent,"<<episode_begin<<','<<end<<','<<end-episode_begin<<','<<(position==0?cold_end-cold_begin:0)<<'\n';episodes.flush();native_episode("after");}
  else{window(copy,"native-legacy-after",'L',-1,legacy_units);window(copy,"native-aligned-after",'N',-1,65536);}
 }
 if(observed)for(int copy=0;copy<3;++copy){if(demand){select(copy,-1,"observed-native-before-load");load_views(copy,2*copy,2);}for(int version=0;version<2;++version){select(copy,version,"observed-entry");window(copy,"observed-legacy",'L',version,64);window(copy,"observed-aligned",'N',version,64);}}
 check("final native selection",rt_task_view_select(manager.object,-1),0);Command stop{'X',0};write(commands[1],&stop,sizeof(stop));int status=0;check("wait held process",waitpid(control,&status,0),control);check("held process exit",status,0);::close(commands[1]);::close(reports[0]);::close(backing);check("shared stack released",munmap(stack,1<<20),0);
 auto retirement_begin=stamp();std::ofstream observed_calls("/output/observed.csv");observed_calls<<"pid,slot,calls\n";
 if(component.counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(component.counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long n=0;if(!bpf_map_lookup_elem(component.counts,&key,&n))observed_calls<<key.pid<<','<<key.slot<<','<<n<<'\n';}}
 for(unsigned v=0;v<component.views.size();++v)component.detach(v);
 component.close_producers();close(manager);for(unsigned id:ids){bool gone=false;for(unsigned n=0;n<200;++n){int fd=bpf_prog_get_fd_by_id(id);if(fd<0){gone=errno==ENOENT;break;}::close(fd);usleep(1000);}releases<<id<<','<<gone<<'\n';check("graph released",gone,1);}auto retirement_end=stamp();
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"reverse\":"<<reverse<<",\"short_circuit\":"<<short_circuit<<",\"exports_per_view\":2,\"observed\":"<<observed<<",\"matched_episodes\":"<<matched_episodes<<",\"selected_pid\":"<<getpid()<<",\"control_pid\":"<<control<<",\"cold_begin_ns\":"<<cold_begin<<",\"cold_end_ns\":"<<cold_end<<",\"legacy_units\":"<<legacy_units<<",\"demand_admission\":"<<demand<<",\"binary_delivery\":"<<binary<<",\"live_proposal\":true,\"proposal_wait_begin_ns\":"<<proposal_wait_begin<<",\"proposal_wait_end_ns\":"<<proposal_wait_end<<",\"retirement_begin_ns\":"<<retirement_begin<<",\"retirement_end_ns\":"<<retirement_end<<",\"clock\":\"CLOCK_MONOTONIC\"}";return errors?12:0;
}
int main(int argc,char**argv){if((argc!=3&&argc!=4)||(strcmp(argv[1],"forward")&&strcmp(argv[1],"reverse")&&strcmp(argv[1],"observed"))||(strcmp(argv[2],"eager")&&strcmp(argv[2],"demand")))return 2;unsigned units=1048576;if(argc==4){char*end=nullptr;errno=0;auto parsed=strtoul(argv[3],&end,10);if(errno||!*argv[3]||*end||!parsed||parsed>4194304)return 2;units=parsed;}return regime(!strcmp(argv[1],"reverse"),true,true,!strcmp(argv[1],"observed"),true,!strcmp(argv[2],"demand"),units);}
