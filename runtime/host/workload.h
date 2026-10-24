/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_LINK_WORKLOAD_H
#define RT_LINK_WORKLOAD_H
#include <poll.h>
#include <time.h>
#include <dirent.h>
#include <algorithm>
#include <llvm/Support/FormatVariadic.h>
#include "../include/view_channel.h"
// Each subreaper owns one process tree. A synchronous command alongside a
// background tree gets its own supervisor, so its drain cannot reap that tree.
// Task views remain inherited kernel references, independent of these helpers.
class RtLinkWorkload {
 pid_t child=0;std::string output,directory,expected;bool compare_output=false;
 int view_channel=-1,view_ack=-1;unsigned offered_views=0;
 std::vector<int> offer_pins;
 llvm::json::Object isolated_exec(const llvm::json::Object &command,const std::string &where,const std::vector<int> *views){
  auto failure=[](int error){return llvm::json::Object{{"op","exec"},{"errno",error},{"children_drained",false}};};
  int reply[2];if(pipe2(reply,O_CLOEXEC))return failure(-errno);
  pid_t supervisor=fork();
  if(!supervisor){
   ::close(reply[0]);
   // Do not duplicate the background channel, program leases, or controller
   // transports into this owner. Explicitly exported views are the exception.
   DIR *fds=opendir("/proc/self/fd");if(!fds)_exit(126);
   while(auto *entry=readdir(fds)){
    char *end=nullptr;long fd=strtol(entry->d_name,&end,10);
    if(!end||*end||fd<=2||fd==dirfd(fds)||fd==reply[1])continue;
    if(views&&std::find(views->begin(),views->end(),fd)!=views->end())continue;
    ::close(fd);
   }
   closedir(fds);
   RtLinkWorkload owned;auto result=owned.start(command,where,false,views);
   if(!result.get("pid"))result["children_drained"]=true;
   auto bytes=llvm::formatv("{0}",llvm::json::Value(std::move(result))).str();
   size_t sent=0;while(sent<bytes.size()){
    ssize_t count=write(reply[1],bytes.data()+sent,bytes.size()-sent);
    if(count<0&&errno==EINTR)continue;
    if(count<=0)_exit(125);sent+=count;
   }
   ::close(reply[1]);_exit(0);
  }
  int error=errno;::close(reply[1]);
  if(supervisor<0){::close(reply[0]);return failure(-error);}
  std::string bytes;char buffer[4096];ssize_t count;
  while((count=read(reply[0],buffer,sizeof(buffer)))!=0){
   if(count<0){if(errno==EINTR)continue;break;}bytes.append(buffer,count);
  }
  error=count<0?errno:0;::close(reply[0]);int status=0;pid_t waited;
  do{waited=waitpid(supervisor,&status,0);}while(waited<0&&errno==EINTR);
  if(error)return failure(-error);
  if(waited!=supervisor||!WIFEXITED(status)||WEXITSTATUS(status))return failure(-ECHILD);
  auto parsed=llvm::json::parse(bytes);
  if(!parsed){llvm::consumeError(parsed.takeError());return failure(-EPROTO);}
  auto *object=parsed->getAsObject();if(!object)return failure(-EPROTO);
  auto result=std::move(*object);result["supervisor_pid"]=int64_t(supervisor);return result;
 }
 llvm::json::Object reap(const std::string &op,bool terminate=false){
  if(!child)return llvm::json::Object{{"op",op},{"errno",-ENOENT}};
  if(terminate)kill(-child,SIGKILL);
  int status=0;pid_t waited;do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);
  std::ofstream lifecycle(directory+"/workload-lifecycle.csv",std::ios::app);
  auto record=[&](const char *event,pid_t pid,int value,int error){lifecycle<<event<<','<<pid<<','<<value<<','<<error<<'\n';lifecycle.flush();};
  record("leader-reaped",child,status,waited==child?0:errno);
  // A failed leader is still normal completion: its descendants may finish work.
  auto drain=rt_workload_drain(child,terminate||waited!=child,record);
  unsigned released=0;
  if(drain.complete){released=offer_pins.size();for(int fd:offer_pins)::close(fd);offer_pins.clear();}
  bool ok=waited==child&&WIFEXITED(status)&&!WEXITSTATUS(status)&&drain.complete&&!drain.failed;
  auto result=llvm::json::Object{{"op",op},{"errno",ok?0:-ECHILD},{"pid",int64_t(child)},{"wait_status",status},{"children_drained",drain.complete},{"stdout",output}};
  result["released_offer_leases"]=int64_t(released);result["retained_offer_leases"]=int64_t(offer_pins.size());
  if(compare_output&&drain.complete){
   std::ifstream actual(output,std::ios::binary);
   std::string bytes((std::istreambuf_iterator<char>(actual)),{});
   bool read_ok=actual.is_open()&&!actual.bad(),equal=read_ok&&bytes==expected;
   result["differential"]=llvm::json::Object{{"checked",read_ok},{"equal",equal},{"expected_bytes",int64_t(expected.size())},{"actual_bytes",int64_t(bytes.size())}};
   result["workload_errno"]=ok?0:-ECHILD;
   if(ok&&!equal){result["errno"]=read_ok?-EBADMSG:-EIO;result["reason"]="stdout_differential";}
  }
  if(view_channel>=0){::close(view_channel);view_channel=-1;}
  if(view_ack>=0){::close(view_ack);view_ack=-1;}
  child=0;return result;
 }
public:
 llvm::json::Object offer_view(int descriptor){
  auto result=llvm::json::Object{{"op","offer_view"},{"errno",0},{"pid",int64_t(child)},{"delivered",false},{"acknowledged",false},{"retained_offer_leases",int64_t(offer_pins.size())}};
  if(!child||view_channel<0){result["errno"]=-ENOTCONN;return result;}
  // The pipe carries an fd number, not a file reference. A receiver may read
  // it after timeout, rollback and fd reuse. Keep a private CLOEXEC lease from
  // before publication through acknowledgement, or through complete task drain.
  int pin=descriptor<0?-1:fcntl(descriptor,F_DUPFD_CLOEXEC,0);
  if(descriptor>=0&&pin<0){result["errno"]=-errno;return result;}
  if(pin>=0)offer_pins.push_back(pin);
  int error=rt_view_send(view_channel,pin);
  if(!error){
   result["delivered"]=true;pollfd wait{view_ack,POLLIN,0};int ready;
   do{ready=poll(&wait,1,10000);}while(ready<0&&errno==EINTR);
   struct rt_view_ack ack{};ssize_t count=-1;
   if(ready>0)do{count=read(view_ack,&ack,sizeof(ack));}while(count<0&&errno==EINTR);
   if(ready<=0)error=ready==0?-ETIMEDOUT:-errno;
   else if(count!=sizeof(ack)||ack.error>0||(!ack.error&&ack.index!=offered_views))error=-EPROTO;
   else if(ack.error)error=ack.error;
   else{result["acknowledged"]=true;result["view_index"]=int64_t(offered_views++);}
  }
  // A lost reply leaves worker ownership uncertain. Close this channel so a
  // later handoff cannot be mistaken for the missing acknowledgement.
  if(error){::close(view_channel);::close(view_ack);view_channel=view_ack=-1;}
  else if(pin>=0){::close(pin);offer_pins.pop_back();}
  result["retained_offer_leases"]=int64_t(offer_pins.size());
  result["errno"]=error;return result;
 }
 bool active()const{return child!=0;}
 llvm::json::Object join(){return reap("join");}
 llvm::json::Object status(){
  if(!child)return llvm::json::Object{{"op","job_status"},{"errno",-ENOENT}};
  siginfo_t info{};int rc;do{rc=waitid(P_PID,child,&info,WEXITED|WNOHANG|WNOWAIT);}while(rc<0&&errno==EINTR);
  timespec now{};clock_gettime(CLOCK_MONOTONIC_RAW,&now);
  return llvm::json::Object{{"op","job_status"},{"errno",rc?-errno:0},{"pid",int64_t(child)},{"running",!rc&&!info.si_pid},{"checked_ns",int64_t(now.tv_sec)*1000000000+now.tv_nsec},{"retained_offer_leases",int64_t(offer_pins.size())}};
 }
 llvm::json::Object start(const llvm::json::Object &command,const std::string &where,bool background,const std::vector<int> *views=nullptr){
  std::string op=background?"spawn":"exec";
  auto failure=[&](int error){return llvm::json::Object{{"op",op},{"errno",error}};};
  if(active())return background?failure(-EBUSY):isolated_exec(command,where,views);
  if(!offer_pins.empty())return failure(-EOWNERDEAD);
  if(command.get("inherit_views")&&!views)return failure(-EINVAL);
  if(command.get("view_channel")&&(!command.getBoolean("view_channel")||!views||!background))return failure(-EINVAL);
  bool channel=command.getBoolean("view_channel").value_or(false);
  compare_output=false;expected.clear();
  if(command.get("expected_stdout")){
   auto reference=command.getString("expected_stdout");
   if(background||!reference)return failure(-EINVAL);
   std::ifstream oracle(reference->str(),std::ios::binary);
   if(!oracle.is_open())return failure(-errno);
   expected.assign(std::istreambuf_iterator<char>(oracle),{});
   if(oracle.bad())return failure(-EIO);
   compare_output=true;
  }
  auto *input=command.getArray("argv");if(!input||input->empty())return failure(-EINVAL);
  if(command.get("ready")&&!command.getBoolean("ready"))return failure(-EINVAL);
  bool ready=command.getBoolean("ready").value_or(false);
  std::vector<std::string> arguments;for(auto &v:*input){auto s=v.getAsString();if(!s)return failure(-EINVAL);arguments.push_back(s->str());}
  output=command.getString("stdout").value_or("/output/workload.stdout").str();directory=where;
  int destination=open(output.c_str(),O_CREAT|O_TRUNC|O_WRONLY|O_CLOEXEC,0600);if(destination<0)return failure(-errno);
  int rc=rt_workload_subreaper();if(rc){::close(destination);return failure(rc);}
  int pipefd[2]={-1,-1};if(ready&&pipe2(pipefd,O_CLOEXEC)){rc=-errno;::close(destination);return failure(rc);}
  int offers[2]={-1,-1},acks[2]={-1,-1},producer=-1;
  auto close_channel=[&]{for(int fd:{offers[0],offers[1],acks[0],acks[1],producer})if(fd>=0)::close(fd);};
  if(channel&&(pipe2(offers,O_CLOEXEC)||pipe2(acks,O_CLOEXEC)||(producer=syscall(SYS_pidfd_open,getpid(),0))<0)){
   rc=-errno;close_channel();::close(destination);if(ready){::close(pipefd[0]);::close(pipefd[1]);}return failure(rc);
  }
  child=fork();if(!child){
   setpgid(0,0);if(dup2(destination,1)<0)_exit(126);::close(destination);
   if(ready){::close(pipefd[0]);if(fcntl(pipefd[1],F_SETFD,0))_exit(126);
    auto fd=std::to_string(pipefd[1]);if(setenv("RT_WORKLOAD_READY_FD",fd.c_str(),1))_exit(126);
   }else unsetenv("RT_WORKLOAD_READY_FD");
   if(views){
    std::string descriptors;
    for(int fd:*views){
     if(fd>=0){int flags=fcntl(fd,F_GETFD);if(flags<0||fcntl(fd,F_SETFD,flags&~FD_CLOEXEC))_exit(126);}
     if(!descriptors.empty())descriptors+=',';descriptors+=std::to_string(fd);
    }
    if(setenv("RT_WORKLOAD_VIEW_FDS",descriptors.c_str(),1))_exit(126);
   }else unsetenv("RT_WORKLOAD_VIEW_FDS");
   if(channel){
    ::close(offers[1]);::close(acks[0]);
    for(int fd:{offers[0],acks[1],producer})if(fcntl(fd,F_SETFD,0))_exit(126);
    auto fd=std::to_string(offers[0])+","+std::to_string(acks[1])+","+std::to_string(producer);
    if(setenv("RT_WORKLOAD_VIEW_CHANNEL",fd.c_str(),1))_exit(126);
   }else unsetenv("RT_WORKLOAD_VIEW_CHANNEL");
   std::vector<char*> argv;for(auto &s:arguments)argv.push_back(s.data());argv.push_back(nullptr);execvp(argv[0],argv.data());_exit(127);
  }
  rc=errno;::close(destination);
  if(child<0){child=0;if(ready){::close(pipefd[0]);::close(pipefd[1]);}close_channel();return failure(-rc);}
  if(channel){::close(offers[0]);::close(acks[1]);::close(producer);view_channel=offers[1];view_ack=acks[0];offered_views=views->size();}
  setpgid(child,child);
  if(ready){
   ::close(pipefd[1]);pollfd descriptor{pipefd[0],POLLIN,0};int polled;do{polled=poll(&descriptor,1,10000);}while(polled<0&&errno==EINTR);
   int64_t ack=0;ssize_t count=-1;if(polled>0)do{count=read(pipefd[0],&ack,sizeof(ack));}while(count<0&&errno==EINTR);
   ::close(pipefd[0]);if(polled<=0||count!=sizeof(ack)||ack!=child){
    auto cleanup=reap(op,true);cleanup["errno"]=polled==0?-ETIMEDOUT:-EPROTO;cleanup["reason"]="workload_not_ready";return cleanup;
   }
  }
  if(!background)return reap(op);
  return llvm::json::Object{{"op",op},{"errno",0},{"pid",int64_t(child)},{"ready",ready},{"view_channel",channel},{"children_drained",false},{"stdout",output}};
 }
 int finish(){if(!active())return offer_pins.empty()?0:-EOWNERDEAD;auto result=join();return result.getInteger("errno").value_or(-EIO);}
};
// Keep the synchronous global and existing clients on the same implementation.
static llvm::json::Object rt_link_exec(const llvm::json::Object &command,const std::string &directory){
 RtLinkWorkload workload;return workload.start(command,directory,false);
}
#endif
