// SPDX-License-Identifier: GPL-2.0-only
#define WK_AGENT_CONTROLLER_LIBRARY
#include "../task-agent/controller.cpp"
#undef WK_AGENT_CONTROLLER_LIBRARY
struct Calibration {uint64_t saving,units,refresh,cold;};
static int reuse_experiment(bool reverse){
 alarm(180);int errors=0;
 std::ofstream checks("/output/checks.csv"),samples("/output/samples.csv"),windows("/output/windows.csv"),requests("/output/requests.csv"),admissions("/output/admissions.csv"),episodes("/output/episodes.csv"),releases("/output/releases.csv");
 checks<<"check,actual,expected,passed\n";samples<<"case,copy,phase,actor,pid,version,units,completed,mmap_calls,munmap_calls,retries,errors,maps_before,maps_after,duration_ns\n";
 windows<<"case,copy,phase,version,units,begin_ns,end_ns,wall_ns\n";requests<<"case,copy,phase,version,rc,begin_ns,end_ns,wall_ns\n";
 admissions<<"copy,version,load_rc,compiled_id,native_id,target,program_id,view_fd\n";
 episodes<<"case,copy,units,prefilter_attempt,prior_saving_ns,prior_units,prior_cost_ns,local_keep,qualification_ns,minimum_local_saving_ns,local_units,episode_begin_ns,episode_end_ns,episode_wall_ns,before_wall_ns,after_wall_ns,cohort_load_begin_ns,cohort_load_end_ns\n";
 releases<<"program_id,released\n";
 auto check=[&](const char *name,long actual,long expected){checks<<name<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);check("pin CPU0",sched_setaffinity(0,sizeof(affinity),&affinity),0);
 Calibration prior{};std::ifstream calibration("/calibration.txt");calibration>>prior.saving>>prior.units>>prior.refresh>>prior.cold;if(!calibration||!prior.saving||!prior.units)return 2;
 Loaded manager{};std::array<std::array<int,2>,3> views;for(auto &v:views)v={-1,-1};std::vector<unsigned>ids;uint64_t load_begin=0,load_end=0;
 int backing=syscall(SYS_memfd_create,"reuse-alignment",0);if(backing<0||ftruncate(backing,32768))return 3;auto *seed=(unsigned char*)mmap(nullptr,32768,3,MAP_SHARED,backing,0);if(seed==MAP_FAILED)return 4;for(unsigned i=0;i<32768;i+=4096)seed[i]=17;check("seed unmap",munmap(seed,32768),0);
 int commands[2],reports[2];if(pipe(commands)||pipe(reports))return 5;pid_t control=fork();
 if(!control){::close(commands[1]);::close(reports[0]);Command c{};while(read(commands[0],&c,sizeof(c))==sizeof(c)&&c.mode!='X'){auto s=work(backing,c.mode,c.units);if(write(reports[1],&s,sizeof(s))!=sizeof(s))_exit(40);}_exit(0);}
 check("held unselected process",control>1,1);::close(commands[0]);::close(reports[1]);
 auto select=[&](const char *name,int copy,int version,const char *phase){if(!manager.object){check("unloaded selection is native",version,-1);return;}auto begin=stamp();int rc=rt_task_view_select(manager.object,version<0?-1:views[copy][version]);auto end=stamp();requests<<name<<','<<copy<<','<<phase<<','<<version<<','<<rc<<','<<begin<<','<<end<<','<<end-begin<<'\n';requests.flush();check("select checked task view",rc,0);};
 auto window=[&](const char *name,int copy,const char *phase,int version,unsigned units){auto begin=stamp();auto selected=work(backing,'L',units);Command command{'L',64};check("send held control",write(commands[1],&command,sizeof(command)),sizeof(command));Work native{};check("read held control",read(reports[0],&native,sizeof(native)),sizeof(native));
  std::array<Work,2>both{selected,native};for(int actor=0;actor<2;++actor){auto &s=both[actor];unsigned expected_units=actor?64:units;unsigned retry=(actor||version!=1)?expected_units:0;check("held PID",s.pid,actor?control:getpid());check("complete work",s.completed,expected_units);check("alignment and contents",s.errors,0);check("no retained mappings",s.after,s.before);check("actual retries",s.retries,retry);check("actual mmap calls",s.mmap_calls,expected_units+retry);check("actual munmap calls",s.munmap_calls,expected_units+retry);check("clock advances",s.ns>0,1);
   samples<<name<<','<<copy<<','<<phase<<','<<actor<<','<<s.pid<<','<<(actor?-1:version)<<','<<s.units<<','<<s.completed<<','<<s.mmap_calls<<','<<s.munmap_calls<<','<<s.retries<<','<<s.errors<<','<<s.before<<','<<s.after<<','<<s.ns<<'\n';
  }samples.flush();auto end=stamp();windows<<name<<','<<copy<<','<<phase<<','<<version<<','<<units<<','<<begin<<','<<end<<','<<end-begin<<'\n';windows.flush();return std::make_pair(selected,end-begin);
 };
 auto load_cohort=[&](){
  load_begin=stamp();manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return false;auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return false;int nid=btf__find_by_name_kind(native,"__x64_sys_mmap",BTF_KIND_FUNC);btf__free(native);if(nid<=0)return false;
  for(int copy=0;copy<3;++copy)for(int version=0;version<2;++version){auto prefix="/output/copy"+std::to_string(copy)+"-version"+std::to_string(version),file="/v"+std::to_string(version)+".o";auto p=load(file.c_str(),"__x64_sys_mmap","/fields.tsv",prefix);check("real body admits",p.rc,0);if(p.rc)return false;int cid=btf__find_by_name_kind(bpf_object__btf(p.object),"__x64_sys_mmap",BTF_KIND_FUNC);if(cid<=0)return false;auto address=target(p,cid,prefix);bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(p.fd,&info,&size))return false;ids.push_back(info.id);
   rt_task_request request{};request.operation=1;request.count=1;request.generation=200+2*copy+version;request.sources[0]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};int view=rt_task_view_request(manager.object,&request);views[copy][version]=view;admissions<<copy<<','<<version<<','<<p.rc<<','<<cid<<','<<nid<<','<<address<<','<<info.id<<','<<view<<'\n';admissions.flush();close(p);if(view<0)return false;
  }load_end=stamp();return true;
 };
 auto close_cohort=[&](){for(auto &pair:views)for(int &view:pair)if(view>=0){::close(view);view=-1;}close(manager);for(unsigned id:ids){bool gone=false;for(unsigned n=0;n<200;++n){int fd=bpf_prog_get_fd_by_id(id);if(fd<0){gone=errno==ENOENT;break;}::close(fd);usleep(1000);}releases<<id<<','<<gone<<'\n';check("graph released",gone,1);}};
 auto episode=[&](const char *name,int copy,unsigned units,bool final){
  select(name,copy,-1,"before-native");auto before=window(name,copy,"before-native",-1,units);auto begin=stamp();uint64_t estimated_cost=prior.refresh+(manager.object?0:prior.cold);bool attempt=agent_cost_fits(estimated_cost,prior.saving,prior.units,units),keep=false;uint64_t qualified=0,saving=0;
  if(attempt){
   if(!manager.object&&!load_cohort()){++errors;return;}
   select(name,copy,0,"local-before");auto original=window(name,copy,"local-before",0,4096);
   select(name,copy,1,"local-proposal");auto proposed=window(name,copy,"local-proposal",1,4096);
   select(name,copy,0,"local-after");auto after=window(name,copy,"local-after",0,4096);
   auto minimum=std::min(original.first.ns,after.first.ns);saving=minimum>proposed.first.ns?minimum-proposed.first.ns:0;qualified=stamp()-begin;
   keep=!errors&&proposed.first.ns*100<minimum*95&&proposed.first.mmap_calls<original.first.mmap_calls&&proposed.first.mmap_calls<after.first.mmap_calls&&agent_cost_fits(qualified,saving,4096,units);
   select(name,copy,keep?1:0,keep?"keep":"rollback");
  }else check("skipped local qualification",qualified,0);
  window(name,copy,"chosen-work",attempt?(keep?1:0):-1,units);select(name,copy,-1,"restore-native");if(final)close_cohort();auto end=stamp();auto after=window(name,copy,"after-native",-1,units);
  episodes<<name<<','<<copy<<','<<units<<','<<attempt<<','<<prior.saving<<','<<prior.units<<','<<estimated_cost<<','<<keep<<','<<qualified<<','<<saving<<",4096,"<<begin<<','<<end<<','<<end-begin<<','<<before.second<<','<<after.second<<','<<load_begin<<','<<load_end<<'\n';episodes.flush();
 };
 episode("cold-short",reverse?2:0,65536,false);check("no cold body loads for skipped short",ids.size(),0);
 for(int position=0;position<3&&!errors;++position){int copy=reverse?2-position:position;episode("long",copy,1048576,position==2);if(position<2)episode("warm-short",copy,65536,false);}
 if(manager.object)close_cohort();Command stop{'X',0};write(commands[1],&stop,sizeof(stop));int status=0;check("wait held process",waitpid(control,&status,0),control);check("held process exit",status,0);::close(commands[1]);::close(reports[0]);::close(backing);
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"reverse\":"<<reverse<<",\"selected_pid\":"<<getpid()<<",\"control_pid\":"<<control<<",\"clock\":\"CLOCK_MONOTONIC\"}";return errors?10:0;
}
int main(int argc,char **argv){if(argc>2)return 2;bool reverse=argc==2&&!strcmp(argv[1],"reverse");if(argc==2&&!reverse&&strcmp(argv[1],"forward"))return 2;return reuse_experiment(reverse);}
