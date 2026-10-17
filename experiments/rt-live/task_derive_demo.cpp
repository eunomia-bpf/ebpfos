// SPDX-License-Identifier: GPL-2.0-only
// Cold sparse composition while a peer sleeps in an existing compiled frame.
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
#include "task_view_derive.h"
#include <dirent.h>
#include <sched.h>
#include <sys/resource.h>
struct DeriveShared{std::atomic<unsigned> ready[2]{{0},{0}},go{0},stage[2]{{0},{0}},finish{0};std::atomic<int> derived{-1};};
static int descriptor_count(){DIR *d=opendir("/proc/self/fd");if(!d)return -1;int n=0,own=dirfd(d);while(auto *e=readdir(d)){char *end;long fd=strtol(e->d_name,&end,10);if(!*end&&fd!=own)++n;}closedir(d);return n;}
static int busybox_work(unsigned g,unsigned phase,Loaded &manager){
 pid_t p=fork();if(!p){close(manager);std::string n="/output/group"+std::to_string(g)+"-phase"+std::to_string(phase)+".busybox.log";int fd=open(n.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,1)<0)_exit(40);::close(fd);execl("/bin/busybox","busybox","sh","-c","set -e; d=/tmp/derive-$$; mkdir -p \"$d\"; i=0; while [ \"$i\" -lt 8 ]; do printf 'shared-view %s\\n' \"$i\" > \"$d/a\"; cp \"$d/a\" \"$d/b\"; cmp \"$d/a\" \"$d/b\"; cat \"$d/b\"; rm \"$d/b\"; i=$((i+1)); done; rm \"$d/a\"; rmdir \"$d\"; echo busybox-ok",nullptr);_exit(41);}int status=0;return p>0&&waitpid(p,&status,0)==p&&WIFEXITED(status)&&!WEXITSTATUS(status)?0:1;
}
static int derive_child(unsigned g,int socket,int backing,DeriveShared *s,bool compiled,rt_task_component_views &component,Loaded &parent){
 setpgid(0,0); // CLONE_FILES: the parent exclusively owns producer/probe descriptors.
 auto manager=compiled?load("/task-manager.o",nullptr,nullptr,"/output/manager-g"+std::to_string(g)):Loaded{};if(compiled&&manager.rc)return 20;
 struct sigaction action{};action.sa_handler=signal_handler;sigemptyset(&action.sa_mask);if(sigaction(SIGUSR1,&action,nullptr))return 21;
 int errors=0;int rc=compiled?rt_task_view_select(manager.object,component.views[g]):0;errors+=rc!=0;s->ready[g].store(1);while(!s->go.load())usleep(100);
 Context context{g,nullptr,nullptr,!compiled,!compiled,backing};std::ofstream out("/output/group"+std::to_string(g)+".checks.csv");out<<"pid,group,phase,kind,result,expected,pass\n";errors+=check_work(context,0,out);errors+=busybox_work(g,0,manager);
 errno=0;long paused=syscall(SYS_pause);int error=errno;bool ok=paused==-1&&error==EINTR;out<<getpid()<<','<<g<<",1,pause-interrupted,"<<error<<','<<EINTR<<','<<ok<<'\n';errors+=!ok;
 if(!g){char word=0;rc=read(socket,&word,1)==1&&word=='D'?0:-EPROTO;int fd=s->derived.load();errors+=rc!=0||((fd>=0)!=compiled);if(compiled&&fd>=0)rc=rt_task_view_select(manager.object,fd);out<<getpid()<<','<<g<<",1,select-derived,"<<rc<<",0,"<<(rc==0)<<'\n';errors+=rc!=0;}
 errors+=check_work(context,1,out);errors+=busybox_work(g,1,manager);out.flush();
 if(!g){s->stage[g].store(2);char word=0;if(read(socket,&word,1)!=1||word!='R')return 22;}
 rc=compiled?rt_task_view_select(manager.object,-1):0;out<<getpid()<<','<<g<<",2,restore,"<<rc<<",0,"<<(rc==0)<<'\n';out.flush();errors+=rc!=0;s->stage[g].store(3);while(!s->finish.load())usleep(100);close(manager);return errors;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");int errors=0;Loaded manager{};rt_task_component_views component;
 if(compiled){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;int rc=component.open_range(manager,"/task-components.json",0,2,true,true,0,LoadContext::syscall);if(rc){std::ofstream("/output/open-error")<<rc;return 4;}}
 auto *s=new(mmap(nullptr,sizeof(DeriveShared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0))DeriveShared{};
 int backing=syscall(SYS_memfd_create,"derive-aliases",0);if(backing<0||ftruncate(backing,4096))return 5;auto *a=(char*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0),*b=(char*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);if(a==MAP_FAILED||b==MAP_FAILED)return 6;
 int sockets[2][2];for(auto &pair:sockets)if(pipe2(pair,O_CLOEXEC))return 7;
 pid_t pids[2];for(unsigned g=0;g<2;++g){pids[g]=syscall(SYS_clone,CLONE_FILES|SIGCHLD,0,0,0,0);if(!pids[g]){_exit(derive_child(g,sockets[g][0],backing,s,compiled,component,manager)?10:0);}if(pids[g]<0)return 8;}
 auto await=[&](auto predicate){for(unsigned n=0;!predicate();++n){if(n==100000)return false;usleep(100);}return true;};if(!await([&]{return s->ready[0].load()&&s->ready[1].load();}))return 9;
 component.close_producers();s->go.store(1);std::ofstream sleeping_out("/output/sleeping.csv");sleeping_out<<"stage,group,pid,sleeping_pause,bpf_stack\n";
 auto witness=[&](const char *stage,unsigned g){std::string stat,call,stack;bool ok=sleeping(pids[g],stat,call,stack);std::string stem="/output/"+std::string(stage)+"-g"+std::to_string(g);std::ofstream(stem+".stat")<<stat;std::ofstream(stem+".syscall")<<call;std::ofstream(stem+".stack")<<stack;sleeping_out<<stage<<','<<g<<','<<pids[g]<<','<<ok<<','<<(stack.find("bpf_prog_")!=std::string::npos)<<'\n';sleeping_out.flush();errors+=!ok;};
 witness("initial",0);witness("initial",1);
 std::ofstream counts("/output/observed.csv");counts<<"stage,pid,slot,calls\n";auto snapshot=[&](const char *stage){if(component.counts<0)return;struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(component.counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long value=0;if(!bpf_map_lookup_elem(component.counts,&key,&value))counts<<stage<<','<<key.pid<<','<<key.slot<<','<<value<<'\n';}counts.flush();};
 snapshot("before-compose");for(unsigned v=0;v<2;++v)component.detach(v);
 std::ofstream leases("/output/leases.csv");leases<<"stage,version,slot,function,program_id,expected_live,live,pass\n";
 auto check=[&](const char *stage,unsigned phase){for(auto &p:component.programs){bool wanted=compiled&&(phase<2||(phase==2&&!(p.version==0&&p.slot%RT_TASK_EXPORTS==0))||(phase==3&&(p.version==0&&p.slot%RT_TASK_EXPORTS!=0||p.version==1&&p.slot%RT_TASK_EXPORTS==0||p.version==2)));int live=-1;for(unsigned n=0;n<5000;++n){live=component.alive(p);if(live==int(wanted))break;usleep(1000);}bool ok=live==int(wanted);leases<<stage<<','<<p.version<<','<<p.slot<<','<<p.function<<','<<p.id<<','<<wanted<<','<<live<<','<<ok<<'\n';errors+=!ok;}leases.flush();};
 check("base-task-only",0);
 int derived=-1;
 if(compiled){int rc=component.open_range(manager,"/task-components.json",2,1,true,true,0,LoadContext::syscall);if(rc){std::ofstream("/output/new-open-error")<<rc;return 10;}
  std::vector<rt_task_graph_export> base,updates;for(auto &p:component.programs){rt_task_graph_export row{p.id,p.native_id,p.compiled_id};if(p.version==0)base.push_back(row);if(p.version==2||p.version==1&&p.slot%RT_TASK_EXPORTS==0)updates.push_back(row);}if(base.size()!=10||updates.size()!=2)return 11;
  std::ofstream controls("/output/derive-controls.csv");controls<<"case,result,expected,fd_before,fd_after,pass\n";
  auto control=[&](const char *name,const std::vector<rt_task_graph_export> &delta,int expected){int before=descriptor_count();int result=rt_task_view_derive(manager.object,base,delta,900);if(result>=0)::close(result);int after=descriptor_count();bool ok=result==expected&&before==after;controls<<name<<','<<result<<','<<expected<<','<<before<<','<<after<<','<<ok<<'\n';controls.flush();errors+=!ok;};
  auto bad=updates;bad.back().compiled_function=0;control("invalid-final-export",bad,-EPROTOTYPE);bad=updates;bad.push_back(updates.front());control("duplicate-update",bad,-ENOTUNIQ);bad=updates;bad.back().program_id=~0u;control("missing-final-program",bad,-ENOENT);
  rlimit limit{};if(getrlimit(RLIMIT_NOFILE,&limit))return 12;auto restricted=limit;restricted.rlim_cur=descriptor_count()+16;if(setrlimit(RLIMIT_NOFILE,&restricted))return 13;std::vector<int> fillers;int fd;while((fd=dup(1))>=0)fillers.push_back(fd);if(errno!=EMFILE||fillers.size()<3)return 14;for(unsigned i=0;i<3;++i){::close(fillers.back());fillers.pop_back();}control("partial-acquisition-EMFILE",updates,-EMFILE);for(int value:fillers)::close(value);if(setrlimit(RLIMIT_NOFILE,&limit))return 15;
  check("failed-derive-old-frames",1);witness("after-failed-derive",0);witness("after-failed-derive",1);
  derived=rt_task_view_derive(manager.object,base,updates,901);if(derived<0){std::ofstream("/output/derive-error")<<derived;return 16;}
  std::ofstream("/output/derived.fdinfo")<<contents("/proc/self/fdinfo/"+std::to_string(derived));component.close_producers();
 }
 s->derived.store(derived);char deliver='D';if(write(sockets[0][1],&deliver,1)!=1)return 17;check("published-derived-before-selection",1);
 if(kill(pids[0],SIGUSR1)||!await([&]{return s->stage[0].load()==2;}))return 18;
 if(derived>=0)::close(derived);snapshot("derived-ran");component.detach(2);check("derived-selected-peer-sleeping",2);witness("derived-selected",1);
 if(kill(pids[1],SIGUSR1)||!await([&]{return s->stage[1].load()==3;}))return 19;check("peer-restored-derived-only",3);
 char restore='R';if(write(sockets[0][1],&restore,1)!=1||!await([&]{return s->stage[0].load()==3;}))return 20;check("both-restored-tasks-live",4);
 bool aliases=a[0]=='A'&&a[1]=='B'&&b[0]=='A'&&b[1]=='B';errors+=!aliases;std::ofstream("/output/aliases.bin").write(a,2);s->finish.store(1);
 for(unsigned g=0;g<2;++g){int status=0;if(waitpid(pids[g],&status,0)!=pids[g]||!WIFEXITED(status)||WEXITSTATUS(status))++errors;::close(sockets[g][0]);::close(sockets[g][1]);}
 close(manager);munmap(a,4096);munmap(b,4096);::close(backing);munmap(s,sizeof(DeriveShared));std::ofstream("/output/summary.csv")<<"errors,groups,base_exports,derived_exports,loaded_graphs\n"<<errors<<",2,10,11,"<<component.programs.size()<<'\n';return errors?1:0;
}
