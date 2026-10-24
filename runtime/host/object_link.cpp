// SPDX-License-Identifier: GPL-2.0-only
// Source-checked native object views through the shared workload owner.
#include <llvm/Support/JSON.h>
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <sys/wait.h>
#include <unistd.h>
#include <fcntl.h>
#include <cerrno>
#include <cstring>
#include <fstream>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <sstream>
#include <string>
#include <vector>
#include "../../experiments/rt-live/workload_processes.h"
#include "workload.h"
#include "source_compatibility.h"
#include "../include/object_views.h"

struct ObjectPolicy {
 bpf_object *object=nullptr;int program=-1,map=-1;unsigned publications=0;
 explicit ObjectPolicy(const char *path){
  object=bpf_object__open_file(path,nullptr);if(libbpf_get_error(object))throw std::runtime_error("open object manager");
  auto *p=bpf_object__find_program_by_name(object,"manage_objects");if(!p)throw std::runtime_error("missing object manager");
  bpf_program__set_flags(p,BPF_F_SLEEPABLE);
  if(bpf_object__load(object))throw std::runtime_error("load object manager");
  program=bpf_program__fd(p);map=bpf_object__find_map_fd_by_name(object,"object_requests");
 }
 int call(rt_object_request &request){
  unsigned key=0;if(bpf_map_update_elem(map,&key,&request,BPF_ANY))return -errno;
  LIBBPF_OPTS(bpf_test_run_opts,run);if(bpf_prog_test_run_opts(program,&run))return -errno;
  if(run.retval)return -EIO;if(bpf_map_lookup_elem(map,&key,&request))return -errno;
  if(!request.operation)++publications;
  return request.result;
 }
 int select(int fd){rt_object_request request{};request.operation=1;request.descriptor=fd;return call(request);}
 ~ObjectPolicy(){if(object)bpf_object__close(object);}
};
// RtLinkWorkload owns every descendant of its subreaper. Give each parallel
// job a separate process so one drain cannot consume another job's leader.
class ObjectJob {
 pid_t owner=0;int reply=-1,control=-1;
 static void send(int fd,llvm::json::Object result){
  auto data=llvm::formatv("{0}",llvm::json::Value(std::move(result))).str()+"\n";
  size_t offset=0;while(offset<data.size()){
   ssize_t n=write(fd,data.data()+offset,data.size()-offset);if(n<0&&errno==EINTR)continue;if(n<=0)_exit(125);offset+=n;
  }
 }
 llvm::json::Object receive(){
  std::string data;char c;
  while(true){ssize_t n=read(reply,&c,1);if(n<0&&errno==EINTR)continue;if(n!=1)throw std::runtime_error("workload owner reply lost");if(c=='\n')break;data+=c;}
  auto parsed=llvm::json::parse(data);if(!parsed){llvm::consumeError(parsed.takeError());throw std::runtime_error("invalid workload owner reply");}
  auto *value=parsed->getAsObject();if(!value)throw std::runtime_error("workload owner reply is not an object");return std::move(*value);
 }
 void reap(){
  int status;pid_t waited;do{waited=waitpid(owner,&status,0);}while(waited<0&&errno==EINTR);
  if(waited!=owner||!WIFEXITED(status)||WEXITSTATUS(status))throw std::runtime_error("workload owner failed");
  close(reply);close(control);owner=0;reply=control=-1;
 }
public:
 llvm::json::Object start(const llvm::json::Object &command,bool background){
  int requests[2],replies[2];if(pipe2(requests,O_CLOEXEC)||pipe2(replies,O_CLOEXEC))throw std::runtime_error("workload owner pipes");
  owner=fork();if(owner<0)throw std::runtime_error("workload owner fork");
  if(!owner){
   close(requests[1]);close(replies[0]);DIR *fds=opendir("/proc/self/fd");if(!fds)_exit(126);
   while(auto *entry=readdir(fds)){char *end=nullptr;long fd=strtol(entry->d_name,&end,10);if(!end||*end||fd<=2||fd==dirfd(fds)||fd==requests[0]||fd==replies[1])continue;close(fd);}closedir(fds);
   RtLinkWorkload job;auto result=job.start(command,"/output",background);bool active=background&&!result.getInteger("errno").value_or(-EIO);
   send(replies[1],std::move(result));
   if(active){char request;ssize_t n;do{n=read(requests[0],&request,1);}while(n<0&&errno==EINTR);send(replies[1],job.join());}
   _exit(0);
  }
  close(requests[0]);close(replies[1]);control=requests[1];reply=replies[0];
  auto result=receive();result["owner_pid"]=int64_t(owner);
  if(!background||result.getInteger("errno").value_or(-EIO))reap();
  return result;
 }
 llvm::json::Object join(){
  if(!owner)return llvm::json::Object{{"errno",-ENOENT}};
  char request='J';if(write(control,&request,1)!=1)throw std::runtime_error("workload owner request lost");
  auto result=receive();result["owner_pid"]=int64_t(owner);reap();return result;
 }
 int finish(){if(!owner)return 0;return join().getInteger("errno").value_or(-EIO);}
};
static std::string string(const llvm::json::Object &object,const char *name){
 auto value=object.getString(name);if(!value)throw std::runtime_error(std::string("missing ")+name);return value->str();
}
int main(int argc,char **argv){
 if(argc!=3&&argc!=4)return 2;
 const std::string mode=argc==4?argv[3]:"protected";
 if(mode!="protected"&&mode!="native-comparison")return 2;
 const bool native_comparison=mode=="native-comparison";
 try{
  ObjectPolicy policy(argv[1]);RtSourceCompatibility compatibility;
  auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);
  if(libbpf_get_error(types))throw std::runtime_error("native BTF unavailable");
  std::map<std::string,std::vector<unsigned>> ids;
  for(unsigned id=1;id<btf__type_cnt(types);++id){auto *type=btf__type_by_id(types,id);if(btf_kind(type)==BTF_KIND_FUNC)ids[btf__name_by_offset(types,type->name_off)].push_back(id);}
  auto function_id=[&](const std::string &name){if(ids[name].size()!=1)throw std::runtime_error("missing or ambiguous native function: "+name);return ids[name][0];};
  std::map<std::string,int> views;std::map<std::string,std::unique_ptr<ObjectJob>> jobs;
  // Hold all leases until the session's process trees have fully drained.
  std::vector<int> leases;
  struct Cleanup {
   std::map<std::string,std::unique_ptr<ObjectJob>> &jobs;std::vector<int> &leases;ObjectPolicy &policy;
   ~Cleanup(){policy.select(-1);for(auto &job:jobs)job.second->finish();for(int fd:leases)close(fd);}
  } cleanup{jobs,leases,policy};
  std::ifstream input(argv[2]);if(!input)throw std::runtime_error("open object session");
  std::ofstream output("/output/object-session.jsonl");std::string line;unsigned index=0;
  while(std::getline(input,line)){
   if(line.empty())continue;++index;
   auto parsed=llvm::json::parse(line);if(!parsed){llvm::consumeError(parsed.takeError());throw std::runtime_error("invalid session JSON");}
   auto *command=parsed->getAsObject();if(!command)throw std::runtime_error("session command is not an object");
   auto op=string(*command,"op");llvm::json::Object result{{"step",index},{"op",op},{"errno",0}};
   int error=0;
   if(op=="baseline"){
    auto name=string(*command,"function");compatibility.baseline({name,RtSourceCompatibility::read(string(*command,"effects"))});
   }else if(op=="prepare"){
    auto name=string(*command,"name");if(views.count(name))throw std::runtime_error("view name already resident");
    if(!native_comparison){
     // Verifying the manager proves nothing about the native bodies it would
     // install. Source equality also supplies neither memory safety nor
     // termination. Keep these candidates out of the protected binding path.
     error=-EOPNOTSUPP;
     result["reason"]="verified_object_admission_and_guard_fault_rollback_required";
     result["compared_versions"]=0;result["kernel_publications"]=0;
     result["resident_views"]=int64_t(views.size());result["descriptor"]=-1;result["name"]=name;
    }else{
    auto *bindings=command->getArray("bindings");if(!bindings||bindings->size()>RT_OBJECT_CAPACITY)throw std::runtime_error("invalid native batch size");
    std::vector<RtSourceCompatibility::Member> effects;rt_object_request request{};request.descriptor=-1;request.generation=index;
    for(auto &binding:*bindings){auto *member=binding.getAsObject();if(!member)throw std::runtime_error("invalid binding");
     auto native=string(*member,"function"),replacement=string(*member,"replacement");
     request.sources[request.count++]={function_id(native),function_id(replacement)};
     auto *extension=member->get("effects_extension");
     effects.push_back({native,RtSourceCompatibility::read(string(*member,"effects")),
         extension ? *extension : llvm::json::Value(nullptr)});
    }
    std::string reason;unsigned compared=0,before=policy.publications;
    error=compatibility.check(effects,reason,compared);
    if(!error){error=policy.call(request);if(!error){views[name]=request.descriptor;leases.push_back(request.descriptor);compatibility.published(std::move(effects));}}
    result["reason"]=reason;result["compared_versions"]=compared;result["kernel_publications"]=policy.publications-before;
    result["resident_views"]=int64_t(views.size());result["descriptor"]=request.descriptor;result["name"]=name;
    }
   }else if(op=="spawn"){
    auto id=string(*command,"id"),view=string(*command,"view");if(jobs.count(id)||!views.count(view))throw std::runtime_error("invalid workload or view name");
    error=policy.select(views[view]);
    if(!error){auto job=std::make_unique<ObjectJob>();result=job->start(*command,true);error=result.getInteger("errno").value_or(-EIO);jobs[id]=std::move(job);}
    int restored=policy.select(-1);if(!error)error=restored;
   }else if(op=="join"){
    auto id=string(*command,"id");if(!jobs.count(id))throw std::runtime_error("unknown workload");result=jobs[id]->join();error=result.getInteger("errno").value_or(-EIO);
   }else if(op=="exec"){
    ObjectJob job;result=job.start(*command,false);error=result.getInteger("errno").value_or(-EIO);
   }else throw std::runtime_error("unknown object session operation");
   result["step"]=index;result["errno"]=error;result["mode"]=mode;
   result["changed_function_verification"]=false;result["guard_fault_rollback"]=false;
   output<<llvm::formatv("{0}",llvm::json::Value(std::move(result))).str()<<'\n';output.flush();
   if(error!=command->getInteger("expect_errno").value_or(0))throw std::runtime_error("unexpected result at step "+std::to_string(index));
  }
  btf__free(types);return 0;
 }catch(const std::exception &error){std::cerr<<error.what()<<'\n';return 1;}
}
