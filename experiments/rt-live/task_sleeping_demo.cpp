// SPDX-License-Identifier: GPL-2.0-only
// Real selected syscall frames,task-only leases and independent rollback.
#define main rt_ondemand_unused_main
#include "ondemand_switch.cpp"
#undef main
#include "task_components.h"
#include <atomic>
#include <sstream>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <time.h>
static void signal_handler(int){}
struct Shared{std::atomic<unsigned> ready[2]{{0},{0}},go{0},restored[2]{{0},{0}},finish{0};};
struct Context{unsigned group;int *views;Shared *shared;bool native,oracle;int backing;};
static int check_work(Context &c,unsigned phase,std::ofstream &out){
 int errors=0;auto check=[&](const char *kind,long got,long expected){bool pass=got==expected;out<<getpid()<<','<<c.group<<','<<phase<<','<<kind<<','<<got<<','<<expected<<','<<pass<<'\n';errors+=!pass;};
 check("priority-max",syscall(SYS_sched_get_priority_max,1),99);check("priority-min",syscall(SYS_sched_get_priority_min,1),1);
 for(auto number:{SYS_getuid,SYS_geteuid,SYS_getgid,SYS_getegid})check(("identity-"+std::to_string(number)).c_str(),syscall(number),0);
 errno=0;long restarted=syscall(SYS_restart_syscall);check("restart-default",restarted==-1&&errno==EINTR,1);
 timespec before{},after{};clock_gettime(CLOCK_REALTIME_COARSE,&before);long value=-1;long now=syscall(SYS_time,&value);clock_gettime(CLOCK_REALTIME_COARSE,&after);check("time-store",value,now);check("time-bounds",now>=before.tv_sec&&now<=after.tv_sec,1);
 errno=0;now=syscall(SYS_time,(void*)1);check("time-invalid",now==-1&&errno==EFAULT,1);
 auto *alias=(char*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,c.backing,0);check("mmap",alias!=MAP_FAILED,1);
 if(alias!=MAP_FAILED){alias[c.group]='A'+c.group;check("alias-write",alias[c.group],'A'+c.group);check("munmap",munmap(alias,4096),0);}
 out.flush();return errors;
}
static int child(Context c,rt_task_component_views &component,Loaded &parent){
 setpgid(0,0);for(unsigned v=0;v<component.views.size();++v)component.detach(v);if(component.counts>=0){::close(component.counts);component.counts=-1;}close(parent);
 auto manager=c.oracle?Loaded{}:load("/task-manager.o",nullptr,nullptr,"/output/manager-g"+std::to_string(c.group));if(!c.oracle&&manager.rc)return 20;
 struct sigaction action{};action.sa_handler=signal_handler;sigemptyset(&action.sa_mask);if(sigaction(SIGUSR1,&action,nullptr))return 21;
 std::ofstream out("/output/group"+std::to_string(c.group)+".checks.csv");out<<"pid,group,phase,kind,result,expected,pass\n";
 int errors=0;int rc=c.oracle?0:rt_task_view_select(manager.object,c.native?-1:c.views[c.group]);errors+=rc!=0;
 for(int fd:component.views)if(fd>=0)::close(fd);component.views.clear();c.shared->ready[c.group].store(1);while(!c.shared->go.load())usleep(100);
 errors+=check_work(c,0,out);
 pid_t busy=fork();if(!busy){close(manager);std::string file="/output/group"+std::to_string(c.group)+".busybox.log";int fd=open(file.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,1)<0)_exit(30);::close(fd);execl("/bin/busybox","busybox","sh","-c","set -e; d=/tmp/sleep-view-$$; mkdir -p \"$d\"; i=0; while [ \"$i\" -lt 8 ]; do printf 'shared-view %s\\n' \"$i\" > \"$d/a\"; cp \"$d/a\" \"$d/b\"; cmp \"$d/a\" \"$d/b\"; cat \"$d/b\"; rm \"$d/b\"; i=$((i+1)); done; rm \"$d/a\"; rmdir \"$d\"; echo busybox-ok",nullptr);_exit(31);}
 int status=0;bool bb=busy>0&&waitpid(busy,&status,0)==busy&&WIFEXITED(status)&&!WEXITSTATUS(status);errors+=!bb;
 errno=0;long paused=syscall(SYS_pause);int error=errno;bool ok=paused==-1&&error==EINTR;out<<getpid()<<','<<c.group<<",1,pause-interrupted,"<<error<<','<<EINTR<<','<<ok<<'\n';errors+=!ok;
 errors+=check_work(c,1,out);rc=c.oracle?0:rt_task_view_select(manager.object,-1);out<<getpid()<<','<<c.group<<",1,restore,"<<rc<<",0,"<<(rc==0)<<'\n';out.flush();errors+=rc!=0;
 c.shared->restored[c.group].store(1);while(!c.shared->finish.load())usleep(100);close(manager);return errors;
}
static std::string contents(const std::string &path){std::ifstream in(path);return std::string(std::istreambuf_iterator<char>(in),{});}
static bool sleeping(pid_t pid,std::string &stat,std::string &call,std::string &stack){
 auto base="/proc/"+std::to_string(pid);for(unsigned n=0;n<10000;++n){stat=contents(base+"/stat");call=contents(base+"/syscall");auto at=stat.rfind(')');std::istringstream input(call);long nr=-1;
  if(at!=std::string::npos&&stat.size()>at+2&&stat[at+2]=='S'&&(input>>nr)&&nr==SYS_pause){stack=contents(base+"/stack");return true;}usleep(1000);
 }return false;
}
#ifndef RT_TASK_SLEEPING_NO_MAIN
int main(int argc,char **argv){
 if(argc!=3)return 2;bool oracle=!strcmp(argv[1],"original"),native=strcmp(argv[1],"compiled")!=0,killed=!strcmp(argv[2],"kill");int errors=0;
 Loaded manager{};rt_task_component_views component;if(!oracle){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;int rc=component.open(manager,"/task-components.json",true,true,0,LoadContext::syscall);if(rc){std::ofstream("/output/open-error")<<rc;return 4;}}
 auto *shared=new(mmap(nullptr,sizeof(Shared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0))Shared{};
 int backing=syscall(SYS_memfd_create,"shared-effects",0);if(backing<0||ftruncate(backing,4096))return 5;
 auto *alias0=(char*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0),*alias1=(char*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);if(alias0==MAP_FAILED||alias1==MAP_FAILED)return 6;
 int views[2]={oracle?-1:component.views[0],oracle?-1:component.views[1]};pid_t pids[2];for(unsigned g=0;g<2;++g){pids[g]=fork();if(!pids[g])_exit(child({g,views,shared,native,oracle,backing},component,manager)?10:0);if(pids[g]<0)return 7;}
 auto await=[&](auto predicate){for(unsigned n=0;!predicate();++n){if(n==100000)return false;usleep(100);}return true;};if(!await([&]{return shared->ready[0].load()&&shared->ready[1].load();}))return 8;
 component.close_producers();shared->go.store(1);std::ofstream witnesses("/output/sleeping.csv");witnesses<<"group,pid,sleeping_pause,bpf_stack\n";
 for(unsigned g=0;g<2;++g){std::string stat,call,stack;bool ok=sleeping(pids[g],stat,call,stack);std::string base="/output/group"+std::to_string(g);std::ofstream(base+".stat")<<stat;std::ofstream(base+".syscall")<<call;std::ofstream(base+".stack")<<stack;witnesses<<g<<','<<pids[g]<<','<<ok<<','<<(stack.find("bpf_prog_")!=std::string::npos)<<'\n';errors+=!ok;}
 // Snapshot entry observations before detaching all observer-owned references.
 std::ofstream counts("/output/observed.csv");counts<<"pid,slot,calls\n";if(component.counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(component.counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long value=0;if(!bpf_map_lookup_elem(component.counts,&key,&value))counts<<key.pid<<','<<key.slot<<','<<value<<'\n';}}counts.flush();for(unsigned v=0;v<2;++v)component.detach(v);
 std::ofstream leases("/output/leases.csv");leases<<"stage,version,function,program_id,expected_live,live,pass\n";
 auto check=[&](const char *stage,bool first,bool second){for(auto &p:component.programs){bool wanted=!native&&(p.version?second:first);int live=-1;for(unsigned n=0;n<5000;++n){live=component.alive(p);if(live==int(wanted))break;usleep(1000);}bool ok=live==int(wanted);errors+=!ok;leases<<stage<<','<<p.version<<','<<p.function<<','<<p.id<<','<<wanted<<','<<live<<','<<ok<<'\n';}leases.flush();};
 check("both-sleeping-no-producers-or-observers",true,true);errors+=alias0[0]!='A'||alias0[1]!='B'||alias1[0]!='A'||alias1[1]!='B';
 if(kill(pids[0],SIGUSR1)||!await([&]{return shared->restored[0].load();}))return 9;
 check("first-restored-peer-sleeping",false,true);{std::string stat,call,stack;bool ok=sleeping(pids[1],stat,call,stack);std::ofstream("/output/peer-still-sleeping")<<ok;errors+=!ok;}
 int status1=0;if(killed){if(kill(pids[1],SIGKILL))return 10;siginfo_t info{};if(waitid(P_PID,pids[1],&info,WEXITED|WNOWAIT)||info.si_code!=CLD_KILLED||info.si_status!=SIGKILL)return 11;check("peer-killed-before-reap",false,true);
  if(waitpid(pids[1],&status1,0)!=pids[1]||!WIFSIGNALED(status1)||WTERMSIG(status1)!=SIGKILL)return 12;check("peer-reaped",false,false);
 }else{if(kill(pids[1],SIGUSR1)||!await([&]{return shared->restored[1].load();}))return 13;check("both-restored-tasks-live",false,false);}
 std::ofstream("/output/aliases.bin").write(alias0,2);errors+=alias0[0]!='A'||alias0[1]!='B'||alias1[0]!='A'||alias1[1]!='B';shared->finish.store(1);
 for(unsigned g=0;g<2;++g){if(killed&&g==1)continue;int status=0;if(waitpid(pids[g],&status,0)!=pids[g]||!WIFEXITED(status)||WEXITSTATUS(status))++errors;}
 close(manager);munmap(alias0,4096);munmap(alias1,4096);::close(backing);munmap(shared,sizeof(Shared));std::ofstream("/output/summary.csv")<<"errors,groups,exports,versions,mode\n"<<errors<<",2,"<<(component.programs.size()/2)<<",2,"<<(killed?"kill":"signal")<<'\n';return errors?1:0;
}
#endif
