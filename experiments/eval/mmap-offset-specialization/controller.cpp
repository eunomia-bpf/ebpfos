// SPDX-License-Identifier: GPL-2.0-only
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
#include <sched.h>
struct TrialShared {std::atomic<unsigned> ready[2]{{0},{0}},done[2]{{0},{0}},go{0},failed{0};};
static uint64_t ns(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))_exit(70);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static int sql_job(const std::string &path){
 std::string database="/tmp/sqlite-"+std::to_string(getpid())+".db";
 pid_t p=fork();if(!p){int fd=open(path.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,1)<0||dup2(fd,2)<0)_exit(71);::close(fd);execl("/ld-linux-x86-64.so.2","ld-linux-x86-64.so.2","--library-path","/","/applications","memory",database.c_str(),nullptr);_exit(72);}
 int status=0;if(p<0||waitpid(p,&status,0)!=p)return -1;std::ofstream("/output/children.csv",std::ios::app)<<path<<','<<p<<'\n';unlink(database.c_str());return WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);
}
static int worker(unsigned group,bool compiled,bool reverse,TrialShared *s,rt_task_component_views &component){
 if(setpgid(0,0))return 20;cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(group,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))return 21;
 auto manager=compiled&&group==0?load("/task-manager.o",nullptr,nullptr,"/output/worker-manager"):Loaded{};if(compiled&&group==0&&manager.rc)return 22;
 std::ofstream requests("/output/requests-g"+std::to_string(group)+".csv"),calls("/output/calls-g"+std::to_string(group)+".csv"),checks("/output/checks-g"+std::to_string(group)+".csv"),jobs("/output/jobs-g"+std::to_string(group)+".csv");
 requests<<"group,pid,phase,version,elapsed_ns,result\n";calls<<"group,pid,phase,version,repeat,units,elapsed_ns,checksum\n";checks<<"group,pid,phase,version,input,result,errno,expected,expected_errno,pass\n";jobs<<"group,pid,phase,version,repeat,units,elapsed_ns,errors\n";
 int errors=0;std::string baseline="/output/baseline-g"+std::to_string(group);if(sql_job(baseline))return 23;auto expected=contents(baseline);if(expected.empty())return 24;s->ready[group].store(1);
 for(unsigned phase=0;phase<5;++phase){while(s->go.load()<phase+1)usleep(100);int version=group==0&&phase%2?int((phase-1)/2):-1;if(reverse&&version>=0)version=1-version;
  auto begin=ns();int rc=compiled&&group==0?rt_task_view_select(manager.object,version<0?-1:component.views.at(version)):0;auto end=ns();requests<<group<<','<<getpid()<<','<<phase<<','<<version<<','<<end-begin<<','<<rc<<'\n';requests.flush();if(rc)return 25;
  for(uint64_t input:{0ULL,1ULL,4095ULL,4096ULL,4097ULL,8192ULL}){
   bool valid=input%4096==0;errno=0;auto got=syscall(SYS_mmap,0,4096,3,MAP_PRIVATE|MAP_ANONYMOUS,-1,input);int actual_errno=errno;bool pass;
   if(valid){pass=got!=-1;if(pass){auto *bytes=reinterpret_cast<unsigned char*>(got);pass=bytes[0]==0&&bytes[4095]==0;bytes[0]=37;pass=pass&&bytes[0]==37&&munmap(reinterpret_cast<void*>(got),4096)==0;}}
   else pass=got==-1&&actual_errno==EINVAL;
   errors+=!pass;checks<<group<<','<<getpid()<<','<<phase<<','<<version<<','<<input<<','<<(got!=-1)<<','<<actual_errno<<','<<valid<<','<<(valid?0:EINVAL)<<','<<pass<<'\n';
  }checks.flush();
  for(unsigned repeat=0;repeat<5;++repeat){long sum=0;begin=ns();for(unsigned n=0;n<10000;++n){auto got=syscall(SYS_mmap,0,4096,3,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(got!=-1&&munmap(reinterpret_cast<void*>(got),4096)==0)++sum;}end=ns();calls<<group<<','<<getpid()<<','<<phase<<','<<version<<','<<repeat<<",10000,"<<end-begin<<','<<sum<<'\n';errors+=sum!=10000;calls.flush();}
  for(unsigned repeat=0;repeat<3;++repeat){int bad=0;begin=ns();for(unsigned n=0;n<5;++n){auto path="/output/sqlite-g"+std::to_string(group)+"-p"+std::to_string(phase)+"-r"+std::to_string(repeat)+"-n"+std::to_string(n);int rc=sql_job(path);bad+=rc!=0||contents(path)!=expected;}end=ns();errors+=bad;jobs<<group<<','<<getpid()<<','<<phase<<','<<version<<','<<repeat<<",5,"<<end-begin<<','<<bad<<'\n';jobs.flush();}
  s->done[group].store(phase+1);
 }
 close(manager);return errors;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=strcmp(argv[1],"native")!=0,counted=!strcmp(argv[1],"counted"),reverse=!strcmp(argv[1],"reverse");int errors=0;auto begin=ns();
 Loaded manager{};rt_task_component_views component;
 if(compiled){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;auto b=ns();int rc=component.open(manager,"/task-components.json",counted,true,0,LoadContext::syscall);auto e=ns();std::ofstream("/output/open.csv")<<"result,elapsed_ns\n"<<rc<<','<<e-b<<'\n';if(rc)return 4;}
 auto *s=new(mmap(nullptr,sizeof(TrialShared),3,MAP_SHARED|MAP_ANONYMOUS,-1,0))TrialShared{};pid_t children[2];for(unsigned g=0;g<2;++g){children[g]=fork();if(!children[g]){int rc=worker(g,compiled,reverse,s,component);if(rc)s->failed.store(rc);_exit(rc?10:0);}if(children[g]<0)return 5;}
 auto await=[&](auto predicate){for(unsigned n=0;!predicate();++n){if(s->failed.load()||n==3000000)return false;usleep(100);}return true;};if(!await([&]{return s->ready[0].load()&&s->ready[1].load();}))return 6;for(unsigned phase=0;phase<5;++phase){s->go.store(phase+1);if(!await([&]{return s->done[0].load()>phase&&s->done[1].load()>phase;}))return 7;}
 for(pid_t child:children){int status=0;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))++errors;}
 std::ofstream counts("/output/observed.csv");counts<<"pid,slot,calls\n";if(component.counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(component.counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long value=0;if(!bpf_map_lookup_elem(component.counts,&key,&value))counts<<key.pid<<','<<key.slot<<','<<value<<'\n';}}
 for(unsigned v=0;v<2;++v)component.detach(v);component.close_producers();std::ofstream released("/output/released.csv");released<<"version,function,program_id,live\n";for(auto &p:component.programs){int live=-1;for(unsigned n=0;n<5000;++n){live=component.alive(p);if(!live)break;usleep(1000);}released<<p.version<<','<<p.function<<','<<p.id<<','<<live<<'\n';errors+=live!=0;}
 close(manager);std::ofstream("/output/summary.csv")<<"errors,compiled,counted,reverse,graphs,round_wall_ns\n"<<errors<<','<<compiled<<','<<counted<<','<<reverse<<','<<component.programs.size()<<','<<ns()-begin<<'\n';return errors?1:0;
}
