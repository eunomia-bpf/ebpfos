// SPDX-License-Identifier: GPL-2.0-only
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
#include <sched.h>
#include <sys/stat.h>
#include <sys/vfs.h>
static uint64_t cold_graph_ns=0;
struct ApplicationShared {std::atomic<unsigned> ready[2]{{0},{0}},done[2]{{0},{0}},go{0},failed{0};};
static uint64_t ns(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(70);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static int execute(const std::string &script,const std::string &output){pid_t p=fork();if(!p){int fd=open(output.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,1)<0||dup2(fd,2)<0)_exit(71);::close(fd);execl("/bin/busybox","busybox","sh","-c",script.c_str(),nullptr);_exit(72);}int status=0;if(p<0||waitpid(p,&status,0)!=p)return -1;
#ifdef WK_APPLICATION_CHILD_LEDGER
 {std::ofstream ledger("/output/children.csv",std::ios::app);ledger<<output<<','<<p<<'\n';}
#endif
 return WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);}
static std::string script(unsigned kind,const std::string &dir){
 std::string app="/ld-linux-x86-64.so.2 --library-path / /applications ";
 if(kind==0)return app+"memory '"+dir+"/database'";
 if(kind==1)return app+"pipe";
 return "set -e; i=0; while [ \"$i\" -lt 100 ]; do /bin/busybox true; i=$((i+1)); done; echo exec-ok";
}
static int worker(unsigned group,bool compiled,bool reverse,ApplicationShared *s,rt_task_component_views &component,const std::string &target){
 if(setpgid(0,0))return 24;cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(group,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))return 20;
 auto manager=compiled&&group==0?load("/task-manager.o",nullptr,nullptr,"/output/worker-manager"):Loaded{};if(compiled&&group==0&&manager.rc)return 21;
 std::ofstream jobs("/output/jobs-g"+std::to_string(group)+".csv"),requests("/output/requests-g"+std::to_string(group)+".csv");
 jobs<<"group,pid,phase,version,kind,repeat,begin_ns,end_ns,elapsed_ns,result,output_equal\n";requests<<"group,pid,phase,version,begin_ns,end_ns,elapsed_ns,result\n";
 const char *labels[]={"memory","pipe","exec"};int errors=0;uint64_t qualification_begin=ns(),elapsed[5][3]{};unsigned target_kind=target=="memory"?0:target=="pipe"?1:2;s->ready[group].store(1);
 for(unsigned phase=0;phase<5;++phase){while(s->go.load()<phase+1)usleep(100);int version=group==0&&phase%2?int((phase-1)/2):-1;if(reverse&&version>=0)version=1-version;
  uint64_t begin=ns();int rc=compiled&&group==0?rt_task_view_select(manager.object,version<0?-1:component.views.at(version)):0;uint64_t end=ns();errors+=rc!=0;
  requests<<group<<','<<getpid()<<','<<phase<<','<<version<<','<<begin<<','<<end<<','<<end-begin<<','<<rc<<'\n';requests.flush();if(rc)return 22;
  for(unsigned repeat=0;repeat<3;++repeat)for(unsigned k=0;k<3;++k){unsigned kind=(k+group)%3;std::string stem="g"+std::to_string(group)+"-p"+std::to_string(phase)+"-k"+std::to_string(kind)+"-r"+std::to_string(repeat),dir="/tmp/"+stem,out="/output/"+stem+".log";if(mkdir(dir.c_str(),0700))return 23;
   begin=ns();rc=execute(script(kind,dir),out);end=ns();bool equal=contents(out)==std::string(labels[kind])+"-ok\n";jobs<<group<<','<<getpid()<<','<<phase<<','<<version<<','<<labels[kind]<<','<<repeat<<','<<begin<<','<<end<<','<<end-begin<<','<<rc<<','<<equal<<'\n';jobs.flush();errors+=rc!=0||!equal;if(kind==target_kind)elapsed[phase][repeat]=end-begin;
   if(execute("rm -rf '"+dir+"'","/output/cleanup-"+stem))return 25;
  }
  for(unsigned repeat=0;repeat<3;++repeat){std::string stem="cost-g"+std::to_string(group)+"-p"+std::to_string(phase)+"-r"+std::to_string(repeat),out="/output/"+stem+".log";rc=execute("/ld-linux-x86-64.so.2 --library-path / /applications cost "+target,out);if(rc)++errors;}
  s->done[group].store(phase+1);
 }
 if(compiled&&group==0){
  unsigned proposed=reverse?1:3,original=reverse?3:1;bool faster=!errors;uint64_t saving=UINT64_MAX;
  for(unsigned repeat=0;repeat<3;++repeat){auto reference=std::min({elapsed[proposed-1][repeat],elapsed[proposed+1][repeat],elapsed[original][repeat]});auto candidate=elapsed[proposed][repeat];faster&=candidate*100<reference*95;saving=std::min(saving,reference>candidate?reference-candidate:0);}
  uint64_t decision=ns(),qualification=decision-qualification_begin+cold_graph_ns;bool fits=(__uint128_t)saving*100>qualification;bool keep=faster&&fits;
  auto begin=ns();int rc=rt_task_view_select(manager.object,keep?component.views[1]:-1);auto end=ns();errors+=rc!=0;
  std::ofstream("/output/decision.csv")<<"pid,faster_all_native_and_original_brackets,minimum_saving_ns,remaining_jobs,guest_qualification_ns,setup_fits,keep,selection_ns,result,policy\n"<<getpid()<<','<<faster<<','<<saving<<",100,"<<qualification<<','<<fits<<','<<keep<<','<<end-begin<<','<<rc<<",all3_repeats_5percent_and_guest_cost\n";
  std::string dir="/tmp/decision-confirmation";if(mkdir(dir.c_str(),0700))return 28;begin=ns();rc=execute(script(target_kind,dir),"/output/decision-confirmation.log");end=ns();bool equal=contents("/output/decision-confirmation.log")==std::string(labels[target_kind])+"-ok\n";errors+=rc!=0||!equal;
  std::ofstream("/output/confirmation.csv")<<"version,elapsed_ns,result,output_equal\n"<<(keep?1:-1)<<','<<end-begin<<','<<rc<<','<<equal<<'\n';
  begin=ns();rc=rt_task_view_select(manager.object,-1);end=ns();errors+=rc!=0;std::ofstream("/output/final-restore.csv")<<"result,elapsed_ns\n"<<rc<<','<<end-begin<<'\n';
 }
 close(manager);return errors;
}
int main(int argc,char **argv){
 if(argc!=5)return 2;bool compiled=strcmp(argv[1],"native")!=0,counted=!strcmp(argv[1],"counted"),reverse=!strcmp(argv[2],"reverse");std::string target=argv[3],root=argv[4];int errors=0;
 if(mkdir("/tmp",0700)&&errno!=EEXIST)return 26;struct statfs fs{};if(statfs("/tmp",&fs))return 27;std::ofstream("/output/filesystem.csv")<<"magic\n"<<fs.f_type<<'\n';
 auto study_begin=ns();Loaded manager{};rt_task_component_views component;
 if(compiled){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;auto before=ns();int rc=component.open(manager,"/task-components.json",counted,true,0,root=="__x64_sys_mmap"?LoadContext::syscall:LoadContext::native_entry);auto after=ns();cold_graph_ns=after-before;std::ofstream("/output/open.csv")<<"result,begin_ns,end_ns,elapsed_ns\n"<<rc<<','<<before<<','<<after<<','<<after-before<<'\n';if(rc)return 4;}
 auto *s=new(mmap(nullptr,sizeof(ApplicationShared),3,MAP_SHARED|MAP_ANONYMOUS,-1,0))ApplicationShared{};pid_t children[2];for(unsigned g=0;g<2;++g){children[g]=fork();if(!children[g]){int rc=worker(g,compiled,reverse,s,component,target);if(rc)s->failed.store(rc);_exit(rc?10:0);}if(children[g]<0)return 5;}
 auto await=[&](auto predicate){for(unsigned n=0;!predicate();++n){if(s->failed.load()||n==3000000)return false;usleep(100);}return true;};if(!await([&]{return s->ready[0].load()&&s->ready[1].load();}))return 6;for(unsigned phase=0;phase<5;++phase){s->go.store(phase+1);if(!await([&]{return s->done[0].load()>phase&&s->done[1].load()>phase;}))return 7;}
 for(pid_t child:children){int status=0;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))++errors;}
 std::ofstream counts("/output/observed.csv");counts<<"pid,slot,calls\n";if(component.counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(component.counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long value=0;if(!bpf_map_lookup_elem(component.counts,&key,&value))counts<<key.pid<<','<<key.slot<<','<<value<<'\n';}}
#ifdef WK_APPLICATION_CHILD_LEDGER
 std::ofstream input_counts("/output/policy-inputs.csv");input_counts<<"version,pid,slot,calls,read_errors,eligible_hints,changed_hints\n";
 for(auto &p:component.programs)if(p.observer){int map=bpf_object__find_map_fd_by_name(p.observer,"inputs");if(map<0)return 29;struct Key{unsigned pid,slot;}key{},next{};struct Counts{unsigned long long calls,read_errors,eligible,changed;}value{};bool first=true;while(!bpf_map_get_next_key(map,first?nullptr:&key,&next)){key=next;first=false;if(!bpf_map_lookup_elem(map,&key,&value))input_counts<<p.version<<','<<key.pid<<','<<key.slot<<','<<value.calls<<','<<value.read_errors<<','<<value.eligible<<','<<value.changed<<'\n';}}
#endif
 for(unsigned v=0;v<2;++v)component.detach(v);component.close_producers();std::ofstream released("/output/released.csv");released<<"version,function,program_id,live\n";for(auto &p:component.programs){int live=-1;for(unsigned n=0;n<5000;++n){live=component.alive(p);if(!live)break;usleep(1000);}released<<p.version<<','<<p.function<<','<<p.id<<','<<live<<'\n';errors+=live!=0;}
 close(manager);auto end=ns();std::ofstream("/output/summary.csv")<<"errors,compiled,counted,reverse,graphs,round_wall_ns\n"<<errors<<','<<compiled<<','<<counted<<','<<reverse<<','<<component.programs.size()<<','<<end-study_begin<<'\n';return errors?1:0;
}
