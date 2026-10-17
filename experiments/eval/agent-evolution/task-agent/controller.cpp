// SPDX-License-Identifier: GPL-2.0-only
#define main existing_rt_main
#include "../../../rt-live/ondemand_switch.cpp"
#undef main
#include "../../../rt-live/task_views_client.h"
#include "../../native_mmap_call.h"
#include "../agent_payback.h"
#include <array>
#include <sched.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <time.h>
extern "C" unsigned long segregated(unsigned long,unsigned long,unsigned long,unsigned long);
static uint64_t stamp(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(90);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static int maps(){FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;char line[1024];int n=0;while(fgets(line,sizeof(line),f))++n;bool bad=ferror(f);fclose(f);return bad?-1:n;}
struct Work {int pid,before,after,errors;unsigned units,completed,mmap_calls,munmap_calls,retries;uint64_t ns;};
struct Command {char mode;unsigned units;};
static Work work(int backing,char mode,unsigned units){
 Work s{};s.pid=getpid();s.units=units;s.before=maps();const unsigned long raw=0x4000012345UL,length=28672,expected=segregated(raw,length,3,MAP_SHARED);auto begin=stamp();
 for(unsigned i=0;i<units;++i){
  unsigned long argument=mode=='N'?segregated(raw,length,3,MAP_SHARED):raw;++s.mmap_calls;auto result=eval_native_mmap(argument,length,3,MAP_SHARED,backing,0);
  if(result==-1){++s.errors;break;}
  if((unsigned long)result%32768){++s.retries;++s.munmap_calls;if(munmap((void*)result,length)){++s.errors;break;}++s.mmap_calls;result=eval_native_mmap(segregated(raw,length,3,MAP_SHARED),length,3,MAP_SHARED,backing,0);if(result==-1){++s.errors;break;}}
  auto *p=(unsigned char*)result;if((unsigned long)result!=expected||p[0]!=17||p[length-4096]!=17)++s.errors;p[0]=29;if(p[0]!=29)++s.errors;p[0]=17;
  ++s.munmap_calls;if(munmap(p,length)){++s.errors;break;}++s.completed;
 }s.ns=stamp()-begin;s.after=maps();return s;
}
static int experiment(bool native_only,bool reverse,bool holdout,bool payback){
 auto experiment_begin=stamp();
 alarm(180);int errors=0;std::ofstream checks("/output/checks.csv"),samples("/output/samples.csv"),admissions("/output/admission.csv"),requests("/output/requests.csv"),decisions("/output/decisions.csv"),releases("/output/releases.csv"),holdouts("/output/holdouts.csv"),costs("/output/cost-decisions.csv");
 checks<<"check,actual,expected,passed\n";samples<<"copy,phase,version,client,trial,actor,pid,units,completed,mmap_calls,munmap_calls,retries,errors,maps_before,maps_after,duration_ns\n";
 admissions<<"copy,version,load_rc,compiled_id,native_id,target,program_id,view_fd\n";requests<<"copy,phase,version,descriptor,rc,begin_ns,end_ns,wall_ns\n";
 decisions<<"copy,objective,keep,baseline_median_ns,proposal_median_ns,baseline_mmap_per_unit,proposal_mmap_per_unit,timing_improves,fewer_mmap_calls,training_selected_ns,training_control_ns\n";releases<<"program_id,released\n";holdouts<<"copy,objective,round,before_ns,proposal_ns,after_ns,timing_improves,fewer_mmap_calls,passing\n";
 costs<<"copy,objective,qualification_begin_ns,decision_ns,cold_setup_ns,qualification_ns,minimum_saving_per32768_ns,remaining_units,timing_keep,cost_fits,final_keep\n";
 auto check=[&](const char *label,int actual,int expected){checks<<label<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);check("pin CPU0",sched_setaffinity(0,sizeof(affinity),&affinity),0);
 struct Pair {int views[2]={-1,-1};};std::array<Pair,3>pairs;Loaded manager{};std::vector<unsigned>ids;
 if(!native_only){
  manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 2;auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 3;int nid=btf__find_by_name_kind(native,"__x64_sys_mmap",BTF_KIND_FUNC);btf__free(native);if(nid<=0)return 4;
  for(int copy=0;copy<3;++copy)for(int version=0;version<2;++version){auto prefix="/output/copy"+std::to_string(copy)+"-version"+std::to_string(version),file="/v"+std::to_string(version)+".o";auto p=load(file.c_str(),"__x64_sys_mmap","/fields.tsv",prefix);check("fresh real body admits",p.rc,0);if(p.rc)return 5;
   int cid=btf__find_by_name_kind(bpf_object__btf(p.object),"__x64_sys_mmap",BTF_KIND_FUNC);if(cid<=0)return 6;auto address=target(p,cid,prefix);bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(p.fd,&info,&size))return 7;ids.push_back(info.id);
   rt_task_request request{};request.operation=1;request.count=1;request.generation=100+2*copy+version;request.sources[0]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};int view=rt_task_view_request(manager.object,&request);pairs[copy].views[version]=view;admissions<<copy<<','<<version<<','<<p.rc<<','<<cid<<','<<nid<<','<<address<<','<<info.id<<','<<view<<'\n';admissions.flush();close(p);if(view<0)return 8;
  }
 }
 int backing=syscall(SYS_memfd_create,"agent-alignment",0);if(backing<0||ftruncate(backing,32768))return 9;auto *seed=(unsigned char*)mmap(nullptr,32768,3,MAP_SHARED,backing,0);if(seed==MAP_FAILED)return 10;for(unsigned i=0;i<32768;i+=4096)seed[i]=17;check("seed unmap",munmap(seed,32768),0);
 int commands[2],reports[2];if(pipe(commands)||pipe(reports))return 11;pid_t control=fork();
 if(!control){::close(commands[1]);::close(reports[0]);for(auto &p:pairs)for(int view:p.views)if(view>=0)::close(view);close(manager);Command c{};while(read(commands[0],&c,sizeof(c))==sizeof(c)&&c.mode!='X'){auto s=work(backing,c.mode,c.units);if(write(reports[1],&s,sizeof(s))!=sizeof(s))_exit(40);}_exit(0);}
 check("held unselected process",control>1,1);::close(commands[0]);::close(reports[1]);
 auto select=[&](int copy,int version,const char *phase){if(native_only)return;int descriptor=version<0?-1:pairs[copy].views[version];auto begin=stamp();int rc=rt_task_view_select(manager.object,descriptor);auto end=stamp();requests<<copy<<','<<phase<<','<<version<<','<<descriptor<<','<<rc<<','<<begin<<','<<end<<','<<end-begin<<'\n';requests.flush();check("select verified task entry",rc,0);};
 auto sample=[&](int copy,const char *phase,int version,char mode,int trial,unsigned units){auto selected=work(backing,mode,units);Command command{mode,units};check("send control work",write(commands[1],&command,sizeof(command)),sizeof(command));Work unselected{};check("read control work",read(reports[0],&unselected,sizeof(unselected)),sizeof(unselected));
  std::array<Work,2>both{selected,unselected};for(int actor=0;actor<2;++actor){auto &s=both[actor];check("same held PID",s.pid,actor?control:getpid());check("all units complete",s.completed,units);check("content and alignment",s.errors,0);check("no extra retained mappings",s.after,s.before);check("clock advances",s.ns>0,1);
   unsigned expected_retries=mode=='L'&&(actor||version!=1)?units:0;check("actual alignment retries",s.retries,expected_retries);check("actual mmap calls",s.mmap_calls,units+expected_retries);check("actual munmap calls",s.munmap_calls,units+expected_retries);
   samples<<copy<<','<<phase<<','<<(actor?-1:version)<<','<<mode<<','<<trial<<','<<actor<<','<<s.pid<<','<<s.units<<','<<s.completed<<','<<s.mmap_calls<<','<<s.munmap_calls<<','<<s.retries<<','<<s.errors<<','<<s.before<<','<<s.after<<','<<s.ns<<'\n';
  }samples.flush();return both;
 };
 auto median=[](std::vector<uint64_t>v){std::sort(v.begin(),v.end());return v[v.size()/2];};
 auto cold_setup_end=stamp();
 if(native_only){for(char mode:{'L','N'})for(int trial=0;trial<5;++trial)sample(0,"native-profile",-1,mode,trial,2048);}
 else for(int copy=0;copy<3&&!errors;++copy){
  auto qualification_begin=stamp();
  std::vector<uint64_t>legacy_base,proposal,optimized_native;uint64_t selected_training=0,control_training=0;unsigned legacy_calls=0,proposal_calls=0,optimized_calls=0;
  auto order=(bool(copy%2)^reverse)?std::array<int,2>{1,0}:std::array<int,2>{0,1};
  for(int version:order){select(copy,version,"training");for(int trial=0;trial<5;++trial)for(char mode:{'L','N'}){auto s=sample(copy,"training",version,mode,trial,2048);selected_training+=s[0].ns;control_training+=s[1].ns;if(!version&&mode=='L'){legacy_base.push_back(s[0].ns);legacy_calls=s[0].mmap_calls/s[0].units;}if(version&&mode=='L'){proposal.push_back(s[0].ns);proposal_calls=s[0].mmap_calls/s[0].units;}if(!version&&mode=='N'){optimized_native.push_back(s[1].ns);optimized_calls=s[1].mmap_calls/s[1].units;}}}
  auto candidate=median(proposal),baseline=median(legacy_base),strong=median(optimized_native);
  for(int objective=0;objective<2;++objective){auto reference=objective?strong:baseline;unsigned baseline_calls=objective?optimized_calls:legacy_calls;bool faster=candidate*100<reference*95,fewer=proposal_calls<baseline_calls,keep=!errors&&faster&&fewer;
   decisions<<copy<<','<<(objective?"optimized-native-client":"unchanged-legacy-client")<<','<<keep<<','<<reference<<','<<candidate<<','<<baseline_calls<<','<<proposal_calls<<','<<faster<<','<<fewer<<','<<selected_training<<','<<control_training<<'\n';decisions.flush();
   uint64_t minimum_saving=UINT64_MAX;
   if(holdout){
    bool passes=true;char client=objective?'N':'L';
    // Each deployment trial is bracketed by unchanged code on the same task.
    // Every bracket must clear both original windows; no other PID is the reference.
    for(int round=0;round<3;++round){
     select(copy,0,"holdout-before");auto before=sample(copy,"holdout-before",0,client,round,32768);
     select(copy,1,"holdout-proposal");auto proposed=sample(copy,"holdout-proposal",1,client,round,32768);
     select(copy,0,"holdout-after");auto after=sample(copy,"holdout-after",0,client,round,32768);
     auto original_min=std::min(before[0].ns,after[0].ns);minimum_saving=std::min(minimum_saving,original_min>proposed[0].ns?original_min-proposed[0].ns:0);
     bool faster=proposed[0].ns*100<std::min(before[0].ns,after[0].ns)*95;
     bool fewer=proposed[0].mmap_calls<before[0].mmap_calls&&proposed[0].mmap_calls<after[0].mmap_calls;
     bool pass=!errors&&faster&&fewer;passes=passes&&pass;
     holdouts<<copy<<','<<(objective?"optimized-native-client":"unchanged-legacy-client")<<','<<round<<','<<before[0].ns<<','<<proposed[0].ns<<','<<after[0].ns<<','<<faster<<','<<fewer<<','<<pass<<'\n';holdouts.flush();
    }
    keep=keep&&passes;
   }
   if(payback){
    auto decision_time=stamp();uint64_t cold_setup=copy?0:cold_setup_end-experiment_begin;
    uint64_t qualification=decision_time-qualification_begin+cold_setup;
    bool fits=agent_cost_fits(qualification,minimum_saving,32768,65536),timing_keep=keep;
    keep=keep&&fits;
    costs<<copy<<','<<(objective?"optimized-native-client":"unchanged-legacy-client")<<','<<qualification_begin<<','<<decision_time<<','<<cold_setup<<','<<qualification<<','<<minimum_saving<<",65536,"<<timing_keep<<','<<fits<<','<<keep<<'\n';costs.flush();
   }
   select(copy,keep?1:0,holdout?(keep?"holdout-keep":"holdout-rollback"):(keep?"keep":"rollback"));sample(copy,holdout?(keep?"holdout-kept-evaluation":"holdout-rollback-evaluation"):(keep?"kept-evaluation":"rollback-evaluation"),keep?1:0,objective?'N':'L',0,holdout?65536:262144);
  }
  // The optimized-client rejection restores original code. A raw-hint probe
  // demonstrates the original retry behavior on that same selected process.
  sample(copy,"rollback-legacy-probe",0,'L',0,64);select(copy,-1,"restore-native");
 }
 if(!native_only)check("native before process release",rt_task_view_select(manager.object,-1),0);Command stop{'X',0};write(commands[1],&stop,sizeof(stop));int status=0;check("wait held control",waitpid(control,&status,0),control);check("control exit",status,0);::close(commands[1]);::close(reports[0]);::close(backing);
 for(auto &p:pairs)for(int view:p.views)if(view>=0)::close(view);close(manager);
 for(unsigned id:ids){bool gone=false;for(unsigned n=0;n<200;++n){int fd=bpf_prog_get_fd_by_id(id);if(fd<0){gone=errno==ENOENT;break;}::close(fd);usleep(1000);}releases<<id<<','<<gone<<'\n';check("graph released",gone,1);}
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"native_only\":"<<native_only<<",\"reverse\":"<<reverse<<",\"holdout\":"<<holdout<<",\"payback\":"<<payback<<",\"selected_pid\":"<<getpid()<<",\"control_pid\":"<<control<<",\"clock\":\"CLOCK_MONOTONIC\"}";return errors?12:0;
}
#ifndef WK_AGENT_CONTROLLER_LIBRARY
int main(int argc,char **argv){if(argc!=2)return 2;bool payback=!strcmp(argv[1],"payback-forward");bool holdout=payback||!strcmp(argv[1],"holdout-forward")||!strcmp(argv[1],"holdout-reverse");if(!holdout&&strcmp(argv[1],"native")&&strcmp(argv[1],"forward")&&strcmp(argv[1],"reverse"))return 2;return experiment(!strcmp(argv[1],"native"),!strcmp(argv[1],"reverse")||!strcmp(argv[1],"holdout-reverse"),holdout,payback);}
#endif
