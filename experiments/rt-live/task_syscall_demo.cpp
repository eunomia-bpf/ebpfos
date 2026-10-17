// SPDX-License-Identifier: GPL-2.0-only
// Scoped sleepable task-entry regression. No timing samples are collected.
#define main rt_ondemand_unused_main
#include "ondemand_switch.cpp"
#undef main
#include "task_views_client.h"
#include <sys/mman.h>
#include <sys/syscall.h>
#include <time.h>
#include <sched.h>
#include <atomic>

static int control(Loaded &manager,rt_task_request &r){return rt_task_view_request(manager.object,&r);}
static int select_view(Loaded &manager,int fd){return rt_task_view_select(manager.object,fd);}
struct Shared {std::atomic<unsigned> ready{0},go{0},arrived[2]{{0},{0}},selected[2]{{0},{0}},release[2]{{0},{0}},restored[2]{{0},{0}};unsigned results[2][8];};
static unsigned long long now(){timespec t{};clock_gettime(CLOCK_MONOTONIC_RAW,&t);return t.tv_sec*1000000000ull+t.tv_nsec;}
static int exercise(unsigned group,unsigned phase,Shared *shared,bool sample,std::ofstream &checks,std::ofstream &times){
 int errors=0;
 for(int policy=-1;policy<=9;++policy){
  errno=0;long maximum=syscall(SYS_sched_get_priority_max,policy);int maxerr=errno;errno=0;long minimum=syscall(SYS_sched_get_priority_min,policy);int minerr=errno;
  int expected_max=(policy==SCHED_FIFO||policy==SCHED_RR)?99:(policy==SCHED_OTHER||policy==SCHED_BATCH||policy==SCHED_IDLE||policy==SCHED_DEADLINE||policy==7)?0:-1;
  int expected_min=(policy==SCHED_FIFO||policy==SCHED_RR)?1:expected_max;
  bool pass=maximum==expected_max&&minimum==expected_min&&maxerr==(expected_max<0?EINVAL:0)&&minerr==(expected_min<0?EINVAL:0);errors+=!pass;
  checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<",policy,"<<policy<<','<<maximum<<','<<minimum<<','<<maxerr<<','<<minerr<<','<<pass<<",,\n";
 }
 for(unsigned n=0;n<16;++n){
  auto *p=(unsigned*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  bool pass=p!=MAP_FAILED;
  if(pass){p[0]=group*1000+n;pass=p[0]==group*1000+n;pass&=!munmap(p,4096);}
  errors+=!pass;checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<",mmap,"<<n<<",0,0,0,0,"<<pass<<",,\n";
 }
 // Interleaved processes share this same real MAP_SHARED backing object.
 shared->results[group][phase]=group*100+phase+1;
 for(unsigned n=0;n<8;++n){
  timespec before{},after{};clock_gettime(CLOCK_REALTIME_COARSE,&before);
  long written=-1;errno=0;long result=syscall(SYS_time,&written);int error=errno;
  clock_gettime(CLOCK_REALTIME_COARSE,&after);
  bool pass=!error&&result==written&&result>=before.tv_sec&&result<=after.tv_sec;
  errors+=!pass;checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<",time,"<<n<<','<<result<<','<<written<<','<<error<<",0,"<<pass<<','<<before.tv_sec<<','<<after.tv_sec<<'\n';
  errno=0;result=syscall(SYS_time,(void*)1);error=errno;pass=result==-1&&error==EFAULT;
  errors+=!pass;checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<",time-invalid,"<<n<<','<<result<<",0,"<<error<<",0,"<<pass<<",,\n";
 }
 checks.flush();times.flush();return errors;
}
static int group_run(unsigned group,const int *views,Shared *shared,bool native,bool observe,bool oracle=false,bool task_only=false){
 setpgid(0,0);std::string prefix="/output/group"+std::to_string(group);
 std::ofstream checks(prefix+".checks.csv"),times(prefix+".cost.csv"),journal(prefix+".journal.csv");
 checks<<"pid,pgid,group,phase,kind,input,result0,result1,errno0,errno1,pass,oracle_before,oracle_after\n";times<<"pid,group,phase,function,sample,total_ns,calls,pass\n";journal<<"pid,group,phase,operation,descriptor,result\n";
 Loaded manager{};if(!oracle){manager=load("/task-manager.o",nullptr,nullptr,prefix+".manager");if(manager.rc)return 20;}
 int errors=0;
 if(task_only){
  int rc=oracle?0:select_view(manager,native?-1:views[group]);
  journal<<getpid()<<','<<group<<",-1,select-task-only,"<<views[group]<<','<<rc<<'\n';errors+=rc!=0;
  for(unsigned i=0;i<2;++i)if(views[i]>=0)::close(views[i]);
 }
 ++shared->ready;while(!shared->go.load())usleep(100);
 for(unsigned phase=0;phase<4;++phase){
  int fd=phase==0||native?-1:phase==1?views[group]:phase==2?(group?views[1]:-1):views[1-group];
  int rc=oracle||task_only?0:select_view(manager,fd);journal<<getpid()<<','<<group<<','<<phase<<(oracle?",oracle-native,":task_only?",retained-task-view,":",select,")<<(task_only?-1:fd)<<','<<rc<<'\n';errors+=rc!=0;
  shared->selected[group].store(phase+1);while(shared->selected[1-group].load()<phase+1)usleep(100);
  if(!oracle){
  // Actual rejected selection must leave this task's previous binding intact.
  rc=select_view(manager,999999);journal<<getpid()<<','<<group<<','<<phase<<",bad-fd,999999,"<<rc<<'\n';errors+=rc!=-EBADF;
  rc=select_view(manager,0);journal<<getpid()<<','<<group<<','<<phase<<",wrong-file,0,"<<rc<<'\n';errors+=rc!=-EINVAL;
  }
  errors+=exercise(group,phase,shared,!observe,checks,times);
  pid_t child=fork();if(child==0){for(unsigned i=0;i<2;++i)::close(views[i]);int e=exercise(group,phase,shared,false,checks,times);if(e)_exit(31);close(manager);std::string g=std::to_string(group),p=std::to_string(phase);execl("/demo","/demo","exec",g.c_str(),p.c_str(),nullptr);_exit(32);}int status=0;if(child<0||waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))++errors;
  pid_t busybox=fork();
  if(!busybox){
   for(unsigned i=0;i<2;++i)::close(views[i]);close(manager);
   std::string output=prefix+".busybox-"+std::to_string(phase)+".log";
   int fd=open(output.c_str(),O_WRONLY|O_CREAT|O_TRUNC,0600);if(fd<0||dup2(fd,STDOUT_FILENO)<0)_exit(40);::close(fd);
   execl("/bin/busybox","busybox","sh","-c",
    "set -e; d=/tmp/task-view-$$; mkdir -p \"$d\"; i=0; while [ \"$i\" -lt 8 ]; do printf 'shared-view %s\\n' \"$i\" > \"$d/a\"; cp \"$d/a\" \"$d/b\"; cmp \"$d/a\" \"$d/b\"; cat \"$d/b\"; rm \"$d/b\"; i=$((i+1)); done; rm \"$d/a\"; rmdir \"$d\"; echo busybox-ok",nullptr);_exit(41);
  }
  int bbstatus=0;bool bbok=busybox>0&&waitpid(busybox,&bbstatus,0)==busybox&&WIFEXITED(bbstatus)&&!WEXITSTATUS(bbstatus);
  journal<<busybox<<','<<group<<','<<phase<<",busybox-exec,-1,"<<(bbok?0:bbstatus)<<'\n';errors+=!bbok;
  shared->arrived[group].store(phase+1);while(shared->arrived[1-group].load()<phase+1)usleep(100);
 }
 if(task_only)while(!shared->release[group].load())usleep(100);
 int rc=oracle?0:select_view(manager,-1);journal<<getpid()<<','<<group<<",4,restore,-1,"<<rc<<'\n';errors+=rc!=0;
 journal.flush();
 if(task_only){shared->restored[group].store(1);while(shared->release[group].load()!=2)usleep(100);}
 close(manager);return errors;
}
static int run_groups(const int *views,bool native,bool observed,bool oracle=false){
 int errors=0;
 auto *shared=new(mmap(nullptr,sizeof(Shared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0))Shared{};
 pid_t groups[2];for(unsigned g=0;g<2;++g){groups[g]=fork();if(!groups[g])_exit(group_run(g,views,shared,native,observed,oracle)?11:0);if(groups[g]<0)return 12;}
 for(unsigned attempts=0;shared->ready.load()!=2;++attempts){if(attempts>=100000){for(auto pid:groups)kill(pid,SIGKILL);return 13;}usleep(100);}shared->go.store(1);
 for(auto pid:groups){int status=0;if(waitpid(pid,&status,0)!=pid||!WIFEXITED(status)||WEXITSTATUS(status))++errors;}
 for(unsigned g=0;g<2;++g)for(unsigned phase=0;phase<4;++phase)errors+=shared->results[g][phase]!=(g*100+phase+1);
 return errors;
}
// Observer-free task leases: no producer or view descriptor remains while
// the groups execute, and each graph must retire before its task exits.
static int run_task_leases(int *views,bool native,bool oracle,const std::vector<unsigned> &ids){
 int errors=0;
 auto *shared=new(mmap(nullptr,sizeof(Shared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0))Shared{};
 pid_t groups[2];
 for(unsigned g=0;g<2;++g){groups[g]=fork();if(!groups[g])_exit(group_run(g,views,shared,native,false,oracle,true)?11:0);if(groups[g]<0)return 12;}
 auto await=[&](auto ready){for(unsigned n=0;!ready();++n){if(n==100000)return false;usleep(100);}return true;};
 if(!await([&]{return shared->ready.load()==2;})){for(auto pid:groups)kill(pid,SIGKILL);return 13;}
 for(unsigned i=0;i<2;++i){if(views[i]>=0)::close(views[i]);views[i]=-1;}
 std::ofstream leases("/output/task-leases.csv");leases<<"stage,version,program_id,expected_live,live,pass\n";
 auto check=[&](const char *stage,bool first,bool second){
  for(unsigned i=0;i<ids.size();++i){bool wanted=(i<4?first:second)&&!native;bool live=false,known=false;
   for(unsigned n=0;n<1000;++n){int fd=bpf_prog_get_fd_by_id(ids[i]);if(fd>=0){::close(fd);live=true;known=true;}else{live=false;known=errno==ENOENT;}
    if(known&&live==wanted)break;usleep(1000);
   }
   bool pass=known&&live==wanted;errors+=!pass;leases<<stage<<','<<(i/4)<<','<<ids[i]<<','<<wanted<<','<<live<<','<<pass<<'\n';
  }leases.flush();
 };
 check("task-only",true,true);shared->go.store(1);
 if(!await([&]{return shared->arrived[0].load()==4&&shared->arrived[1].load()==4;})){for(auto pid:groups)kill(pid,SIGKILL);return 14;}
 check("after-fork-exec-busybox",true,true);
 shared->release[0].store(1);if(!await([&]{return shared->restored[0].load()==1;})){for(auto pid:groups)kill(pid,SIGKILL);return 15;}
 check("first-restored-peer-live",false,true);
 shared->release[1].store(1);if(!await([&]{return shared->restored[1].load()==1;})){for(auto pid:groups)kill(pid,SIGKILL);return 16;}
 check("both-restored-tasks-live",false,false);
 shared->release[0].store(2);shared->release[1].store(2);
 for(auto pid:groups){int status=0;if(waitpid(pid,&status,0)!=pid||!WIFEXITED(status)||WEXITSTATUS(status))++errors;}
 for(unsigned g=0;g<2;++g)for(unsigned phase=0;phase<4;++phase)errors+=shared->results[g][phase]!=(g*100+phase+1);
 munmap(shared,sizeof(Shared));return errors;
}
int main(int argc,char **argv){
 if(argc==4&&!strcmp(argv[1],"exec")){Shared shared{};std::string prefix="/output/exec-"+std::to_string(getpid());std::ofstream checks(prefix+".checks.csv"),times(prefix+".cost.csv");checks<<"pid,pgid,group,phase,kind,input,result0,result1,errno0,errno1,pass,oracle_before,oracle_after\n";times<<"pid,group,phase,function,sample,total_ns,calls,pass\n";return exercise(atoi(argv[2]),atoi(argv[3]),&shared,false,checks,times)?1:0;}
 if(argc==3&&!strcmp(argv[1],"original")){int views[2]={-1,-1};int errors=!strcmp(argv[2],"leases")?run_task_leases(views,true,true,{}):run_groups(views,true,false,true);std::ofstream("/output/summary.csv")<<"errors,groups,exports,versions,observed\n"<<errors<<",2,0,0,0\n";return errors?1:0;}
 if(argc!=3)return 2;bool native=!strcmp(argv[1],"native"),observed=!strcmp(argv[2],"observed");
 std::ofstream admission("/output/admission.csv");admission<<"version,function,load_rc,compiled_id,native_id,target\n";
 std::ofstream journal("/output/publication.csv");journal<<"operation,version,result\n";
 Loaded manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
 const char *names[]={"__x64_sys_sched_get_priority_max","__x64_sys_sched_get_priority_min","__x64_sys_mmap","__x64_sys_time"};
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 4;
 std::vector<unsigned> program_ids;Loaded programs[2][4];std::vector<bpf_object*> observers;std::vector<bpf_link*> links;int counts=-1,views[2]={-1,-1},errors=0;
 for(unsigned v=0;v<2;++v){
  rt_task_request r{};r.operation=1;r.count=4;r.generation=v+1;
  for(unsigned f=0;f<4;++f){
   std::string prefix="/output/v"+std::to_string(v)+"-f"+std::to_string(f),object="/v"+std::to_string(v)+"-f"+std::to_string(f)+".o",table="/f"+std::to_string(f)+".fields";
   auto &p=programs[v][f];p=load(object.c_str(),names[f],table.c_str(),prefix,16<<20,LoadContext::syscall);
   int cid=p.rc?-1:btf__find_by_name_kind(bpf_object__btf(p.object),names[f],BTF_KIND_FUNC),nid=btf__find_by_name_kind(types,names[f],BTF_KIND_FUNC);
   auto address=cid>0?target(p,cid,prefix):0;admission<<v<<','<<names[f]<<','<<p.rc<<','<<cid<<','<<nid<<','<<address<<'\n';admission.flush();if(p.rc||cid<=0||nid<=0||!address)return 5;
   bpf_prog_info info{};unsigned info_size=sizeof(info);if(bpf_obj_get_info_by_fd(p.fd,&info,&info_size))return 14;program_ids.push_back(info.id);
   r.sources[f]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};
   if(observed){
    auto *o=bpf_object__open_file("/observer.o",nullptr);if(libbpf_get_error(o))return 6;
    if(counts>=0&&bpf_map__reuse_fd(bpf_object__find_map_by_name(o,"calls"),counts))return 7;
    unsigned slot=v*4+f;bpf_map *m;bpf_object__for_each_map(m,o){size_t n=0;auto *x=bpf_map__initial_value(m,&n);if(x&&bpf_map__is_internal(m)&&n==sizeof(slot))bpf_map__set_initial_value(m,&slot,n);}
    auto *b=bpf_object__next_program(o,nullptr);int rc=bpf_program__set_attach_target(b,p.fd,names[f]);if(!rc)rc=bpf_object__load(o);if(rc)return 8;
    auto *link=bpf_program__attach(b);if(libbpf_get_error(link))return 9;observers.push_back(o);links.push_back(link);if(counts<0)counts=dup(bpf_map__fd(bpf_object__find_map_by_name(o,"calls")));
   }
  }
  auto saved=r.sources[2];r.sources[2].compiled_function=0;int rc=control(manager,r);journal<<"incomplete,"<<v<<','<<rc<<'\n';errors+=rc>=0;r.sources[2]=saved;
  auto second=r.sources[1];r.sources[1]=r.sources[0];rc=control(manager,r);journal<<"duplicate,"<<v<<','<<rc<<'\n';errors+=rc!=-ENOTUNIQ;r.sources[1]=second;
  views[v]=control(manager,r);journal<<"open,"<<v<<','<<views[v]<<'\n';journal.flush();if(views[v]<0)return 10;
  std::ifstream fdinfo("/proc/self/fdinfo/"+std::to_string(views[v]));std::ofstream("/output/view"+std::to_string(v)+".fdinfo")<<fdinfo.rdbuf();
 }
 // Drop producer program descriptors before the process groups enter. Views
 // alone retain all graphs; tasks retain a selected view independently of fd.
 for(auto &version:programs)for(auto &p:version)close(p);
 errors+=!strcmp(argv[2],"leases")?run_task_leases(views,native,false,program_ids):run_groups(views,native,observed);
 for(auto *link:links)bpf_link__destroy(link);
 std::ofstream calls("/output/observed.csv");calls<<"pid,slot,calls\n";
 if(counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long n=0;if(!bpf_map_lookup_elem(counts,&key,&n))calls<<key.pid<<','<<key.slot<<','<<n<<'\n';}::close(counts);}
 for(auto *o:observers)bpf_object__close(o);for(auto fd:views)::close(fd);close(manager);btf__free(types);
 std::ofstream released("/output/released.csv");released<<"program_id,released\n";
 for(unsigned id:program_ids){bool gone=false;for(unsigned attempt=0;attempt<200;++attempt){int fd=bpf_prog_get_fd_by_id(id);if(fd<0){gone=errno==ENOENT;break;}::close(fd);usleep(1000);}released<<id<<','<<gone<<'\n';errors+=!gone;}
 std::ofstream("/output/summary.csv")<<"errors,groups,exports,versions,observed\n"<<errors<<",2,4,2,"<<observed<<'\n';return errors?1:0;
}
