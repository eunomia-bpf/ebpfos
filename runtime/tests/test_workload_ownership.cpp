// SPDX-License-Identifier: GPL-2.0-only
#include <llvm/Support/JSON.h>
#include <llvm/Support/FormatVariadic.h>
#include <algorithm>
#include <fstream>
#include <string>
#include <vector>
#include <fcntl.h>
#include <sys/wait.h>
#include "../../experiments/rt-live/workload_processes.h"
#include "../link/host/workload.h"
#include <cassert>
static void touch(const std::string &path){std::ofstream(path)<<"done\n";}
int main(int argc,char **argv){
 if(argc>2&&std::string(argv[1])=="background"){
  std::string root=argv[2];pid_t descendant=fork();assert(descendant>=0);
  if(!descendant){setsid();while(access((root+"/release").c_str(),F_OK))usleep(1000);touch(root+"/background-descendant");_exit(0);}
  auto ready=std::getenv("RT_WORKLOAD_READY_FD");assert(ready);int64_t pid=getpid();assert(write(atoi(ready),&pid,sizeof(pid))==sizeof(pid));
  int receive=-1,ack=-1,producer=-1;assert(sscanf(std::getenv("RT_WORKLOAD_VIEW_CHANNEL"),"%d,%d,%d",&receive,&ack,&producer)==3);
  int view=-2;assert(!rt_view_receive(receive,producer,&view)&&view==-1);rt_view_ack reply{0,1};assert(!rt_view_write(ack,&reply,sizeof(reply)));
  while(access((root+"/release").c_str(),F_OK))usleep(1000);return 0;
 }
 if(argc>2&&std::string(argv[1])=="foreground"){
  int kept=atoi(argv[3]),unrelated=atoi(argv[4]);assert(fcntl(kept,F_GETFD)>=0);assert(fcntl(unrelated,F_GETFD)==-1&&errno==EBADF);
  pid_t descendant=fork();assert(descendant>=0);if(!descendant){usleep(50000);touch(std::string(argv[2])+"/foreground-descendant");_exit(0);}return 0;
 }
 if(argc>1&&std::string(argv[1])=="failure")return 7;
 assert(argc==2);std::string root=argv[1];RtLinkWorkload background;std::vector<int> native{-1};
 auto spawn=llvm::json::Object{{"argv",llvm::json::Array{argv[0],"background",root}},{"ready",true},{"view_channel",true},{"inherit_views",llvm::json::Array{0}},{"stdout",root+"/background.out"}};
 auto started=background.start(spawn,root,true,&native);assert(started.getInteger("errno")==0);auto pid=started.getInteger("pid");assert(pid);
 auto busy=background.start(spawn,root,true,&native);assert(busy.getInteger("errno")==-EBUSY);
 int kept=open("/dev/zero",O_RDONLY|O_CLOEXEC),unrelated=open("/dev/null",O_RDONLY);assert(kept>=0&&unrelated>=0);
 std::vector<int> views{kept};
 auto command=llvm::json::Object{{"argv",llvm::json::Array{argv[0],"foreground",root,std::to_string(kept),std::to_string(unrelated)}},{"inherit_views",llvm::json::Array{0}},{"stdout",root+"/foreground.out"}};
 auto done=background.start(command,root,false,&views);assert(done.getInteger("errno")==0&&done.getBoolean("children_drained")==true&&done.getInteger("supervisor_pid"));
 assert(!access((root+"/foreground-descendant").c_str(),F_OK));assert(access((root+"/background-descendant").c_str(),F_OK));
 auto failed=background.start(llvm::json::Object{{"argv",llvm::json::Array{argv[0],"failure"}},{"stdout",root+"/failure.out"}},root,false);
 assert(failed.getInteger("errno")==-ECHILD&&failed.getBoolean("children_drained")==true);
 auto status=background.status();assert(status.getInteger("pid")==pid&&status.getBoolean("running")==true);
 assert(background.offer_view(-1).getBoolean("acknowledged")==true);touch(root+"/release");
 auto joined=background.join();assert(joined.getInteger("errno")==0&&joined.getBoolean("children_drained")==true);assert(!access((root+"/background-descendant").c_str(),F_OK));
 close(kept);close(unrelated);assert(!background.finish());
 llvm::outs()<<"isolated foreground drain, failure, explicit descriptors, background channel and detached descendant: passed\n";
}
