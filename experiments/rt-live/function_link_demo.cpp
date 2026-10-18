// SPDX-License-Identifier: GPL-2.0-only
// Scoped real-entry client of the public named-link interface. No private linker.
#include <llvm/Support/JSON.h>
#include <llvm/Support/FormatVariadic.h>
#include <llvm/Support/raw_ostream.h>
#include <fstream>
#include <string>
#include <vector>
#include <set>
#include <cstdio>
#include <cstdlib>
#include <cerrno>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include <signal.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sched.h>
static std::ofstream checks,responses,frames;static int errors=0;
static void check(const std::string &phase,const std::string &kind,long value,long expected){
 checks<<phase<<','<<kind<<','<<value<<','<<expected<<','<<(value==expected)<<'\n';checks.flush();errors+=value!=expected;
}
struct Session {
 pid_t pid=-1;FILE *input=nullptr,*output=nullptr;std::string name;
 void start(const char *label,bool observed=false){
  name=label;std::string directory="/output/"+name;mkdir(directory.c_str(),0700);int in[2],out[2];if(pipe2(in,O_CLOEXEC)||pipe2(out,O_CLOEXEC))exit(10);
  pid=fork();if(!pid){dup2(in[0],0);dup2(out[1],1);for(int fd:{in[0],in[1],out[0],out[1]})close(fd);
   if(observed){setenv("RT_LINK_COUNT_PLAN","/count-plan.json",1);setenv("RT_LINK_COUNT_OBJECT","/count-observer.o",1);}else{unsetenv("RT_LINK_COUNT_PLAN");unsetenv("RT_LINK_COUNT_OBJECT");}
   execl("/function-link","function-link","/catalog.json","/manager.o","commands","-",directory.c_str(),nullptr);_exit(127);}
  close(in[0]);close(out[1]);input=fdopen(in[1],"w");output=fdopen(out[0],"r");
 }
 llvm::json::Object send(const std::string &line){
  fputs((line+"\n").c_str(),input);fflush(input);char *buffer=nullptr;size_t size=0;ssize_t n=getline(&buffer,&size,output);
  if(n<=0)exit(11);responses<<name<<'\t'<<line<<'\t'<<buffer;responses.flush();auto parsed=llvm::json::parse(buffer);free(buffer);if(!parsed||!parsed->getAsObject())exit(12);return std::move(*parsed->getAsObject());
 }
 void finish(){fclose(input);fclose(output);int status=-1;check(name,"session-reaped",waitpid(pid,&status,0)==pid&&WIFEXITED(status)?WEXITSTATUS(status):-1,0);}
};
static void state(const std::string &phase,llvm::json::Object &r,int error,std::set<std::string> expected){
 check(phase,"command-result",r.getInteger("errno").value_or(-999),error);check(phase,"recovery-result",r.getInteger("recovery_errno").value_or(-999),0);
 check(phase,"recovery-pending",r.getBoolean("recovery_pending").value_or(true),0);
 std::set<std::string> active;auto *a=r.getArray("active");if(!a)exit(13);for(auto &v:*a)if(auto s=v.getAsString())active.insert(s->str());check(phase,"active-set",active==expected,1);
}
static void caught(int){}
static void workload(const std::string &phase){
 for(int policy:{SCHED_OTHER,SCHED_FIFO,SCHED_RR}){
  check(phase,"max-"+std::to_string(policy),syscall(SYS_sched_get_priority_max,policy),policy==SCHED_OTHER?0:99);
  check(phase,"min-"+std::to_string(policy),syscall(SYS_sched_get_priority_min,policy),policy==SCHED_OTHER?0:1);
 }
 errno=0;check(phase,"max-invalid",syscall(SYS_sched_get_priority_max,-1)==-1&&errno==EINVAL,1);
 errno=0;check(phase,"min-invalid",syscall(SYS_sched_get_priority_min,-1)==-1&&errno==EINVAL,1);
 auto *p=(unsigned char*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);check(phase,"mapping",p!=MAP_FAILED,1);
 if(p!=MAP_FAILED){p[0]=42;check(phase,"mapping-byte",p[0],42);check(phase,"unmap",syscall(SYS_munmap,p,4096),0);}
 errno=0;check(phase,"unmap-unaligned",syscall(SYS_munmap,(void*)1,4096)==-1&&errno==EINVAL,1);
 errno=0;check(phase,"restart-no-operation",syscall(SYS_restart_syscall)==-1&&errno==EINTR,1);
 int channel[2];if(pipe2(channel,O_CLOEXEC))exit(14);pid_t child=fork();
 if(!child){char ready='R';write(channel[1],&ready,1);errno=0;long result=syscall(SYS_pause);long data[2]={result,errno};write(channel[1],data,sizeof(data));_exit(0);}
 char ready=0;check(phase,"pause-ready",read(channel[0],&ready,1)==1&&ready=='R',1);
 bool blocked=false;std::string call,stack;
 for(unsigned n=0;n<100000&&!blocked;++n){std::ifstream f("/proc/"+std::to_string(child)+"/syscall");std::getline(f,call);blocked=call.rfind(std::to_string(SYS_pause)+" ",0)==0;if(!blocked)usleep(100);}
 {std::ifstream f("/proc/"+std::to_string(child)+"/stack");stack.assign(std::istreambuf_iterator<char>(f),{});}
 check(phase,"pause-blocked-entry",blocked,1);check(phase,"pause-wake",kill(child,SIGUSR1),0);
 long data[2]={-999,-999};check(phase,"pause-reply",read(channel[0],data,sizeof(data)),sizeof(data));check(phase,"pause-interrupted",data[0]==-1&&data[1]==EINTR,1);
 int status=0;check(phase,"pause-child",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0,1);
 frames<<phase<<','<<child<<','<<blocked<<','<<(stack.find("bpf_prog_")!=std::string::npos)<<'\n';frames.flush();for(int fd:channel)close(fd);
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native"),observed=!strcmp(argv[1],"compiled");
 checks.open("/output/checks.csv");checks<<"phase,kind,result,expected,pass\n";responses.open("/output/responses.tsv");frames.open("/output/pause-frames.csv");frames<<"phase,pid,blocked,bpf_frame\n";
 struct sigaction action{};action.sa_handler=caught;sigemptyset(&action.sa_mask);if(sigaction(SIGUSR1,&action,nullptr))return 3;
 const std::string a="__x64_sys_sched_get_priority_max",b="__x64_sys_sched_get_priority_min";
 Session server;auto command=[&](const std::string &phase,const std::string &line,int rc,std::set<std::string> expected){if(native)return;auto r=server.send(line);state(phase,r,rc,expected);};
 if(!native)server.start("server",observed);workload("initial");
 command("link-pair","{\"op\":\"link\",\"functions\":[\""+a+"\",\""+b+"\",\"rt_missing_function\",\"__x64_sys_read\",\"__x64_sys_getuid\",\"randomize_page\",\""+a+"\"]}",0,{a,b});workload("linked-pair");
 command("unlink-one","{\"op\":\"unlink\",\"functions\":[\""+b+"\"]}",0,{a});workload("one-native");
 command("rollback-unlink","{\"op\":\"rollback\"}",0,{a,b});workload("pair-restored");
 command("unlink-pair","{\"op\":\"unlink\",\"functions\":[\""+a+"\",\""+b+"\"]}",0,{});workload("pair-native");
 command("rollback-pair","{\"op\":\"rollback\"}",0,{a,b});workload("pair-relinked");
 command("unlink-for-conflict","{\"op\":\"unlink\",\"functions\":[\""+a+"\",\""+b+"\"]}",0,{});
 command("link-conflict-owner","{\"op\":\"link\",\"functions\":[\""+a+"\"]}",0,{a});
 if(!native){Session contender;contender.start("contender");auto r=contender.send("{\"op\":\"link\",\"functions\":[\""+b+"\",\""+a+"\"]}");state("contention-prefix-rollback",r,-EINVAL,{});contender.finish();}
 command("owner-preserved","{\"op\":\"status\"}",0,{a});workload("after-contention");
 command("rollback-owner","{\"op\":\"rollback\"}",0,{});workload("owner-native");
 std::set<std::string> all={a,b,"__x64_sys_pause","__x64_sys_restart_syscall","__x64_sys_munmap"};
 command("all","{\"op\":\"link_all\"}",0,all);workload("all-linked");
 int busy=system("/bin/busybox sh -ec 'echo shared-link-workload; id -u; id -g; uname -s' > /output/busybox-file.txt");check("busybox","exit",busy,0);
 command("rollback-all","{\"op\":\"rollback\"}",0,{});workload("final-native");if(!native)server.finish();
 std::ofstream("/output/summary.csv")<<"errors,native,observed\n"<<errors<<','<<native<<','<<observed<<'\n';return errors?1:0;
}
