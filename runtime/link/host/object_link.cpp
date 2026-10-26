// SPDX-License-Identifier: GPL-2.0-only
// Source-checked object comparisons through the shared workload owner.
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
#include <algorithm>
#include <set>
#include "../../../experiments/rt-live/workload_processes.h"
#include "workload.h"
#include "source_compatibility.h"
#include "source_registry.h"
#include "../../../tools/componentizer/effects/field_authority.h"
#include "native_btf.h"
#include "../include/object_views.h"
#include "native_policy.h"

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
  if((request.operation==0||request.operation==2||request.operation==4||request.operation==5)&&!request.result)++publications;
  return request.result;
 }
 int select(int fd){rt_object_request request{};request.operation=1;request.descriptor=fd;return call(request);}
 int revoke(int fd){rt_object_request request{};request.operation=3;request.descriptor=fd;return call(request);}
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
 llvm::json::Object start(const llvm::json::Object &command,bool background,ObjectPolicy &policy){
  int requests[2],replies[2];if(pipe2(requests,O_CLOEXEC)||pipe2(replies,O_CLOEXEC))throw std::runtime_error("workload owner pipes");
  owner=fork();if(owner<0)throw std::runtime_error("workload owner fork");
  if(!owner){
   close(requests[1]);close(replies[0]);DIR *fds=opendir("/proc/self/fd");if(!fds)_exit(126);
   while(auto *entry=readdir(fds)){char *end=nullptr;long fd=strtol(entry->d_name,&end,10);if(!end||*end||fd<=2||fd==dirfd(fds)||fd==requests[0]||fd==replies[1]||fd==policy.program||fd==policy.map)continue;close(fd);}closedir(fds);
   RtLinkWorkload job;auto result=job.start(command,"/output",background);bool active=background&&!result.getInteger("errno").value_or(-EIO);
   // The forked workload inherited selection. Its subreaper owner must not
   // keep a hidden task lease after an opened object becomes the sole owner.
   int cleared=policy.select(-1);close(policy.program);close(policy.map);
   if(cleared){result["errno"]=cleared;job.finish();active=false;}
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
static int64_t now_ns(){timespec t{};clock_gettime(CLOCK_MONOTONIC_RAW,&t);return int64_t(t.tv_sec)*1000000000+t.tv_nsec;}
int main(int argc,char **argv){
 if(argc!=3&&argc!=4)return 2;
 const std::string mode=argc==4?argv[3]:"protected";
 if(mode!="protected"&&mode!="native-comparison"&&mode!="verified-comparison"&&mode!="mixed-comparison")return 2;
 const bool native_comparison=mode=="native-comparison";
 const bool verified_comparison=mode=="verified-comparison";
 try{
  ObjectPolicy policy(argv[1]);RtSourceCompatibility compatibility;
  std::map<std::string,std::unique_ptr<RtNativePolicy>> globals;
  std::set<std::string> global_active;
  std::map<std::string,std::string> shared_objects;
  auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);
  if(libbpf_get_error(types))throw std::runtime_error("native BTF unavailable");
  std::map<std::string,std::vector<unsigned>> ids;
  for(unsigned id=1;id<btf__type_cnt(types);++id){auto *type=btf__type_by_id(types,id);if(btf_kind(type)==BTF_KIND_FUNC)ids[btf__name_by_offset(types,type->name_off)].push_back(id);}
  auto function_id=[&](const std::string &name){if(ids[name].size()!=1)throw std::runtime_error("missing or ambiguous native function: "+name);return ids[name][0];};
  auto configure_tables=[&](int descriptor,const llvm::json::Object &command){
   auto *tables=command.getArray("_tables");if(!tables)return 0;
   for(size_t offset=0;offset<tables->size();){
    rt_object_request request{};request.operation=6;request.descriptor=descriptor;
    for(;offset<tables->size()&&request.count<RT_OBJECT_CAPACITY;++offset){
     auto *table=(*tables)[offset].getAsObject();if(!table)throw std::runtime_error("invalid operations table");
     auto name=string(*table,"symbol"),type=string(*table,"type");
     auto id=btf__find_by_name_kind(types,type.c_str(),BTF_KIND_STRUCT);
     if(id<=0||name.empty()||name.size()>=sizeof(request.tables[0].symbol))throw std::runtime_error("unresolved operations table");
     auto &target=request.tables[request.count++];target.type=id;memcpy(target.symbol,name.c_str(),name.size()+1);
    }
    int error=policy.call(request);if(error)return error;
   }
   return 0;
  };
  std::map<std::string,int> views;std::map<std::string,std::unique_ptr<ObjectJob>> jobs;
  std::string selected_view;
  using SourceLease=RtSourceLease;
  std::map<std::string,SourceLease> view_code;
  std::map<std::string,std::map<std::string,SourceLease>> view_members;
  std::set<std::string> composed_views;
  std::vector<SourceLease> source_leases;
  auto alive=[](const SourceLease &lease){
   unsigned count=0;
   for(auto id:lease.ids){
    int fd=lease.kind=="program" ? bpf_prog_get_fd_by_id(id) : bpf_btf_get_fd_by_id(id);
    if(fd>=0){++count;close(fd);}else if(errno!=ENOENT)throw std::runtime_error("query object code lease");
   }
   return count;
  };
  auto collect_sources=[&](){
   llvm::json::Array retired;
   for(auto it=source_leases.begin();it!=source_leases.end();){
    if(alive(*it)){++it;continue;}
    auto removed=compatibility.retire(it->owner);
    retired.push_back(llvm::json::Object{{"name",it->name},{"owner",it->owner},{"code_kind",it->kind},{"contracts",removed}});
    it=source_leases.erase(it);
   }
   return retired;
  };
  // Hold all leases until the session's process trees have fully drained.
  std::vector<int> leases;
  struct Cleanup {
   std::map<std::string,std::unique_ptr<ObjectJob>> &jobs;std::vector<int> &leases;ObjectPolicy &policy;
   ~Cleanup(){policy.select(-1);for(auto &job:jobs)job.second->finish();for(int fd:leases)close(fd);}
  } cleanup{jobs,leases,policy};
  const std::string output_path=getenv("RT_OBJECT_OUTPUT")?getenv("RT_OBJECT_OUTPUT"):"/output";
  const auto session_owner=std::to_string(getpid())+":"+std::to_string(now_ns())+":";
  std::ifstream input(argv[2]);if(!input)throw std::runtime_error("open object session");
  std::ofstream output(output_path+"/object-session.jsonl");if(!output)throw std::runtime_error("open session output");std::string line;unsigned index=0;
  while(std::getline(input,line)){
   if(line.empty())continue;++index;
   auto parsed=llvm::json::parse(line);if(!parsed){llvm::consumeError(parsed.takeError());throw std::runtime_error("invalid session JSON");}
   auto *command=parsed->getAsObject();if(!command)throw std::runtime_error("session command is not an object");
   auto op=string(*command,"op");llvm::json::Object result{{"step",index},{"op",op},{"errno",0}};
   RtSharedSourceRegistry shared;shared.load(compatibility,source_leases);
   auto retired=collect_sources();if(index==1 || !retired.empty())shared.save(compatibility,source_leases);
   const bool publication=op=="baseline"||op=="prepare"||op=="prepare_global"||op=="compose";
   if(!publication)shared.unlock();
   int error=0;
   auto retirement_wait=command->getInteger("retirement_wait_ms").value_or(0);
   if(retirement_wait<0 || retirement_wait>60000)throw std::runtime_error("invalid retirement wait");
   if(op=="baseline"){
    auto name=string(*command,"function");compatibility.baseline({name,RtSourceCompatibility::read(string(*command,"effects"))});
   }else if(op=="prepare"){
    auto name=string(*command,"name");if(views.count(name))throw std::runtime_error("view name already resident");
    if(mode=="protected"){
     // A verified callback comparison is still missing the protected path's
     // compiler-guard fault rollback. Native comparisons supply no memory
     // safety or termination proof. Keep both out of protected admission.
     error=-EOPNOTSUPP;
     result["reason"]="verified_object_admission_and_guard_fault_rollback_required";
     result["compared_versions"]=0;result["kernel_publications"]=0;
     result["resident_views"]=int64_t(views.size());result["descriptor"]=-1;result["name"]=name;
    }else{
    auto backend=command->getString("backend").value_or(native_comparison?"native":verified_comparison?"verified":"");
    if(backend!="native"&&backend!="verified")throw std::runtime_error("mixed preparation requires an explicit backend");
    if((native_comparison&&backend!="native")||(verified_comparison&&backend!="verified"))throw std::runtime_error("backend differs from comparison mode");
    const bool native_comparison=backend=="native",verified_comparison=backend=="verified";
    result["backend"]=backend;
    auto *bindings=command->getArray("bindings");if(!bindings||bindings->size()>RT_OBJECT_CAPACITY)throw std::runtime_error("invalid native batch size");
    std::vector<RtSourceCompatibility::Member> effects;rt_object_request request{};request.descriptor=-1;request.generation=index;
    btf *target_types=types;int module_descriptor=-1;
    struct ModuleTypes {btf *&types;btf *base;int &fd;~ModuleTypes(){if(types!=base)btf__free(types);if(fd>=0)close(fd);}} module_types{target_types,types,module_descriptor};
    if(auto module=command->getString("module")){
     if(!native_comparison)throw std::runtime_error("module targets require native-comparison mode");
     target_types=rt_module_btf(module->str(),types,module_descriptor);
     request.operation=4;request.native_btf=module_descriptor;
     result["module"]=*module;
    }
    auto replacement_id=[&](const std::string &name){
     if(target_types==types)return function_id(name);
     unsigned found=0;
     for(unsigned id=btf__type_cnt(types);id<btf__type_cnt(target_types);++id){auto *type=btf__type_by_id(target_types,id);
      if(btf_kind(type)==BTF_KIND_FUNC&&name==btf__name_by_offset(target_types,type->name_off)){
       if(found)throw std::runtime_error("ambiguous module function: "+name);found=id;
      }}
     if(!found)throw std::runtime_error("missing module function: "+name);return found;
    };
    std::vector<bpf_object *> candidates;llvm::json::Array program_ids,program_sizes;
    struct LoadedObject {bpf_object *object; bpf_program *program;std::string log;};
    std::map<std::pair<std::string,std::string>,LoadedObject> loaded;
    struct CandidateCleanup {std::vector<bpf_object *> &objects;~CandidateCleanup(){for(auto *object:objects)bpf_object__close(object);}} candidate_cleanup{candidates};
    for(auto &binding:*bindings){auto *member=binding.getAsObject();if(!member)throw std::runtime_error("invalid binding");
     auto *extension=member->get("effects_extension");
     effects.push_back({string(*member,"function"),RtSourceCompatibility::read(string(*member,"effects")),
         extension ? *extension : llvm::json::Value(nullptr)});
    }
    std::string reason;unsigned compared=0,before=policy.publications;
    error=compatibility.check(effects,reason,compared);
    bool source_allowed=!error,unsupported_fields=false;
    if(verified_comparison)request.operation=2;
    for(auto &binding:*bindings){if(error)break;auto *member=binding.getAsObject();if(!member)throw std::runtime_error("invalid binding");
     auto native=string(*member,"function");
     if(native_comparison){auto replacement=string(*member,"replacement");request.sources[request.count++]={function_id(native),replacement_id(replacement)};}
     else{
      auto path=string(*member,"object");
      auto entry=member->getString("program").value_or("entry").str();
      auto key=std::make_pair(path,entry);
      if(!loaded.count(key)){
      std::vector<char> log(16<<20);
      LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=1);
      auto *object=bpf_object__open_file(path.c_str(),&options);
      if(libbpf_get_error(object)){error=-EINVAL;break;}candidates.push_back(object);
      auto *program=bpf_object__find_program_by_name(object,entry.c_str());
      if(!program){error=-ENOENT;break;}
      if(!member->get("program"))bpf_program__set_type(program,BPF_PROG_TYPE_SOCKET_FILTER);
      bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,1);
      std::vector<bpf_ebpfos_field_access> fields;
      if(member->getBoolean("component_fields").value_or(false)){
       auto compiled=member->getString("compiled_function").value_or(native);
       std::string owner=compiled.str();
       std::vector<ebpfos_named_field_access> original;
       try{
        const auto &source=compatibility.original(native);const llvm::json::Value *authority=&source;
        if(auto *model=source.getAsObject();model && model->getInteger("format")==2){
         authority=model->get("original_field_authority");
         if(!authority)throw std::runtime_error("complete original field authority missing");
        }
        original=ebpfos::effects::originalFieldAuthority(*authority,types,function_id(native),owner.c_str());
       }
       catch(const std::runtime_error &failure){error=-EOPNOTSUPP;unsupported_fields=true;result["field_authority_error"]=std::string(failure.what());break;}
       // Keep the function name alive until the shared final-order binder
       // has consumed the rows. No authority belongs to the loader entry.
       error=bpf_object__prepare(object);
       if(!error){fields.resize(original.size());unsigned count=0;
        error=ebpfos_bind_field_authority(bpf_object__btf(object),bpf_program__func_info(program),bpf_program__func_info_cnt(program),sizeof(bpf_func_info),original.data(),original.size(),fields.data(),fields.size(),&count);
        fields.resize(count);
       }
       if(!error)error=bpf_program__set_flags(program,bpf_program__flags(program)|BPF_F_EBPFOS_COMPONENT);
       if(!error)error=bpf_program__set_ebpfos_field_accesses(program,fields.empty()?nullptr:fields.data(),fields.size());
       std::ofstream receipt(output_path+"/fields-"+std::to_string(index)+"-"+std::to_string(request.count)+".csv");receipt<<"function,type,offset,size\n";
       for(auto &field:fields)receipt<<field.func_info_idx<<','<<field.btf_id<<','<<field.offset<<','<<field.size<<'\n';
       if(error)break;
      }
      error=bpf_object__load(object);
      std::ofstream(output_path+"/verifier-"+std::to_string(index)+"-"+std::to_string(request.count)+".log")<<log.data();
      if(error){error=error<0?error:-errno;break;}
      loaded.emplace(key,LoadedObject{object,program,log.data()});
      }
      auto &candidate=loaded.at(key);auto *program=candidate.program;auto *object=candidate.object;
      std::ofstream(output_path+"/verifier-"+std::to_string(index)+"-"+std::to_string(request.count)+".log")<<candidate.log;
      bpf_prog_info info{};unsigned length=sizeof(info);
      if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&length)){error=-errno;break;}
      // Retain the loaded ABI as well as the input ELF. libbpf can sanitize
      // BTF for probed kernel capabilities before loading it.
      auto *actual=btf__load_from_kernel_by_id(info.btf_id);
      if(actual&&!libbpf_get_error(actual)){
       unsigned bytes=0;auto *data=btf__raw_data(actual,&bytes);
       std::ofstream receipt(output_path+"/callback-"+std::to_string(index)+"-"+std::to_string(request.count)+".btf",std::ios::binary);
       receipt.write(static_cast<const char *>(data),bytes);btf__free(actual);
      }
      if(request.count && request.program_type!=info.type){error=-EPROTOTYPE;break;}
      request.program_type=info.type;
      program_ids.push_back(int64_t(info.id));
      program_sizes.push_back(llvm::json::Object{{"function",native},{"translated_bytes",int64_t(info.xlated_prog_len)},{"jit_bytes",int64_t(info.jited_prog_len)}});
      auto compiled=member->getString("compiled_function").value_or(native);
      auto id=btf__find_by_name_kind(bpf_object__btf(object),compiled.str().c_str(),BTF_KIND_FUNC);
      if(id<=0){error=-ENOENT;break;}
      request.verified[request.count++]={unsigned(bpf_program__fd(program)),function_id(native),unsigned(id)};
     }
    }
    if(error && source_allowed)reason=unsupported_fields?"source_field_authority_unsupported":"replacement_load_refused";
    if(!error){error=policy.call(request);
     if(!error){error=configure_tables(request.descriptor,*command);if(error){close(request.descriptor);request.descriptor=-1;--policy.publications;}}
     if(!error){
     views[name]=request.descriptor;leases.push_back(request.descriptor);
     view_code.erase(name);view_members.erase(name);composed_views.erase(name);
     SourceLease lease{session_owner+std::to_string(index),name,verified_comparison ? "program" : "module_btf",{}};
     for(auto &id:program_ids)lease.ids.insert(unsigned(*id.getAsInteger()));
     if(native_comparison && module_descriptor>=0){
      bpf_btf_info info{};unsigned length=sizeof(info);
      if(bpf_obj_get_info_by_fd(module_descriptor,&info,&length) || !info.id)throw std::runtime_error("query published native module BTF");
      lease.ids.insert(info.id);
     }
     // Core native bodies have no disappearing code witness. Keep their
     // contracts conservatively, without requiring BPF verification to link.
     compatibility.published(std::move(effects),lease.ids.empty() ? "" : lease.owner);
     if(!lease.ids.empty()){view_code[name]=lease;source_leases.push_back(std::move(lease));}
     // Composition reuses these exact checked members. Their original
     // registry owners remain live through the kernel's copied code leases;
     // no parent descriptor or synthetic lifetime witness is retained.
     auto code=view_code.count(name) ? view_code.at(name) : SourceLease{};
     if(code.kind.empty())code.kind="builtin";
     unsigned ordinal=0;
     for(auto &binding:*bindings){auto member_code=code;
      if(verified_comparison){member_code.ids.clear();member_code.ids.insert(unsigned(*program_ids[ordinal].getAsInteger()));}
      view_members[name][string(*binding.getAsObject(),"function")]=std::move(member_code);++ordinal;
     }
    }}
    result["reason"]=reason;result["compared_versions"]=compared;result["kernel_publications"]=policy.publications-before;
    result["resident_views"]=int64_t(views.size());result["descriptor"]=request.descriptor;result["name"]=name;
    result["operations_tables"]=int64_t(error?0:command->getArray("_tables")?command->getArray("_tables")->size():0);
    if(auto *refusals=command->get("_table_refusals"))result["table_refusals"]=*refusals;
    result["replacement_verified"]=verified_comparison&&!error;
    result["program_ids"]=std::move(program_ids);
    if(!program_sizes.empty())result["program_sizes"]=std::move(program_sizes);
    }
   }else if(op=="compose"){
    auto name=string(*command,"name"),base=string(*command,"base");
    auto *imports=command->getArray("imports");
    result["name"]=name;result["kernel_publications"]=0;result["descriptor"]=-1;
    if(mode=="protected"){error=-EOPNOTSUPP;result["reason"]="comparison_required";}
    else {
     if(views.count(name)||!views.count(base)||!view_members.count(base)||!imports||imports->empty()||imports->size()>RT_OBJECT_CAPACITY)throw std::runtime_error("invalid composed view");
     auto members=view_members.at(base);
     rt_object_request request{};request.operation=5;request.descriptor=views.at(base);request.generation=index;
     for(auto &item:*imports){auto *member=item.getAsObject();if(!member)throw std::runtime_error("invalid composed import");
      auto source=string(*member,"view"),function=string(*member,"function");
      if(!views.count(source)||!view_members.count(source)||!view_members.at(source).count(function)||!members.count(function))throw std::runtime_error("unresolved composed member");
      request.imports[request.count++]={unsigned(views.at(source)),function_id(function)};
      members[function]=view_members.at(source).at(function);
     }
     error=policy.call(request);
     if(!error){error=configure_tables(request.descriptor,*command);if(error){close(request.descriptor);request.descriptor=-1;--policy.publications;}}
     if(!error){views[name]=request.descriptor;leases.push_back(request.descriptor);view_code.erase(name);view_members[name]=std::move(members);composed_views.insert(name);result["kernel_publications"]=1;result["descriptor"]=request.descriptor;}
     result["reason"]="reuse_checked_members";result["functions"]=int64_t(error?0:view_members.at(name).size());
    }
   }else if(op=="prepare_global"){
    auto name=string(*command,"name");std::string reason;unsigned compared=0;
    auto *bindings=command->getArray("bindings");
    if(!bindings || bindings->empty() || bindings->size()>RT_NATIVE_CAPACITY || globals.count(name))throw std::runtime_error("invalid global native batch");
    std::vector<RtSourceCompatibility::Member> effects;
    for(auto &binding:*bindings){auto *member=binding.getAsObject();if(!member)throw std::runtime_error("invalid global binding");
     auto *extension=member->get("effects_extension");
     effects.push_back({string(*member,"function"),RtSourceCompatibility::read(string(*member,"effects")),extension ? *extension : llvm::json::Value(nullptr)});
    }
    auto shared_object=command->getString("_shared_object");
    if(auto refused=command->getString("_shared_refused")) {
     error=-EOPNOTSUPP;reason=refused->str();
    }else if(shared_object && (command->getString("backend")!="native" || mode=="verified-comparison")){
     error=-EOPNOTSUPP;reason="shared_object_native_backend_required";
    }else if(shared_object){
     // A shared scheduler object has one implementation for all of its
     // users. Without an interleaving proof, accept only the same complete
     // source unit, including its return values, helpers and initializers.
     for(auto &member:effects){
      auto original=compatibility.original(member.function);auto *old=original.getAsObject();
      auto *next=member.effects.getAsObject();
      if(!old||!next||old->getInteger("format")!=2||next->getInteger("format")!=2||
         !old->getString("ir")||old->getString("ir")!=next->getString("ir")||
         old->getString("function")!=next->getString("function")){
       error=-EOPNOTSUPP;reason="shared_object_requires_unchanged_source";break;
      }
     }
    }
    if(!error){
     if(mode=="protected"){error=-EOPNOTSUPP;reason="native_global_comparison_required";}
     else error=compatibility.check(effects,reason,compared);
    }
    result["kernel_publications"]=0;result["descriptor"]=-1;
    if(!error){
     int module_fd=-1;auto module=string(*command,"module");
     auto *targets=rt_module_btf(module,types,module_fd);
     struct ReleaseTypes {btf *types;int fd;~ReleaseTypes(){btf__free(types);close(fd);}} release{targets,module_fd};
     auto prepared=std::make_unique<RtNativePolicy>("/native-manager.o");
     prepared->request.btf_fd=module_fd;prepared->request.count=bindings->size();prepared->request.descriptor=-1;
     unsigned slot=0;
     for(auto &binding:*bindings){auto *member=binding.getAsObject();
      auto replacement=string(*member,"replacement");unsigned found=0;
      for(unsigned id=btf__type_cnt(types);id<btf__type_cnt(targets);++id){auto *type=btf__type_by_id(targets,id);
       if(btf_kind(type)==BTF_KIND_FUNC && replacement==btf__name_by_offset(targets,type->name_off)){
        if(found)throw std::runtime_error("ambiguous global target");found=id;
       }
      }
      if(!found)throw std::runtime_error("missing global target");
      prepared->request.entries[slot++]={function_id(string(*member,"function")),found,found};
     }
     error=prepared->call(6);
     if(!error){
      bpf_btf_info info{};unsigned length=sizeof(info);
      if(bpf_obj_get_info_by_fd(module_fd,&info,&length) || !info.id)throw std::runtime_error("query global module BTF");
      auto owner=session_owner+std::to_string(index);compatibility.published(std::move(effects),owner);
      source_leases.push_back({owner,name,"module_btf",{info.id}});
      if(shared_object){
       shared_objects[name]=shared_object->str();global_active.erase(name);
       view_code[name]={owner,name,"module_btf",{info.id}};view_members[name]={};
      }
      result["kernel_publications"]=1;result["descriptor"]=prepared->request.descriptor;
      globals[name]=std::move(prepared);
     }
    }
    result["name"]=name;result["reason"]=reason;result["compared_versions"]=compared;
    result["replacement_verified"]=false;result["trust"]="trusted native module";
    if(shared_object){result["binding_scope"]="shared_object";result["object"]=*shared_object;result["affects_all_object_users"]=true;}
   }else if(op=="switch_global" || op=="close_global"){
    auto named=command->getString("name");
    if(!named && globals.size()!=1)throw std::runtime_error("global operation needs one journal or an explicit name");
    std::string name=named?named->str():globals.begin()->first;
    if(!globals.count(name))throw std::runtime_error("global native journal is not prepared");
    auto &global=globals.at(name);
    if(op=="switch_global"){
     auto from=command->getInteger("from"),to=command->getInteger("to");
     if(!from || !to || *from<0 || *from>1 || *to<0 || *to>1)throw std::runtime_error("invalid global generation");
     global->request.from=*from;global->request.to=*to;error=global->call(1);
     if(!error){if(*to)global_active.insert(name);else global_active.erase(name);}
     result["switch_ns"]=int64_t(global->request.end-global->request.begin);result["from"]=*from;result["to"]=*to;
    }else{
     // Restored calls have drained through the existing native stack audit.
     result["retirement_stage"]="audit";
     global->request.generation=1;error=global->call(5,retirement_wait);
     result["retirement_attempts"]=int64_t(global->retirement_attempts);
     if(!error){result["retirement_stage"]="close";error=global->call(2);}
     if(!error){globals.erase(name);global_active.erase(name);result["retirement_stage"]="closed";}
    }
   }else if(op=="revoke"){
    auto name=string(*command,"name");if(!views.count(name))throw std::runtime_error("unknown object view");
    auto begin=now_ns();error=policy.revoke(views[name]);result["revocation_ns"]=now_ns()-begin;
    result["name"]=name;result["binding_revoked"]=!error;
   }else if(op=="select"){
    auto name=command->getString("name");
    if(name&&shared_objects.count(name->str())){
     if(!globals.count(name->str()))throw std::runtime_error("shared object journal is closed");
     auto &global=globals.at(name->str());
     if(!global_active.count(name->str())){global->request.from=0;global->request.to=1;error=global->call(1);if(!error)global_active.insert(name->str());}
     result["name"]=*name;result["object"]=shared_objects.at(name->str());result["selection_scope"]="shared_object";
     result["affects_all_object_users"]=true;
    }else{
    if(name&&!views.count(name->str()))throw std::runtime_error("unknown object view");
    error=policy.select(name?views.at(name->str()):-1);
    if(!error)selected_view=name?name->str():"";
    result["name"]=selected_view;result["selection_scope"]="future_objects";
    }
   }else if(op=="close_view"){
    auto name=string(*command,"name");
    if(shared_objects.count(name)){
     if(!globals.count(name))throw std::runtime_error("shared object journal is closed");
     auto &global=globals.at(name);
     if(global_active.count(name)){result["retirement_stage"]="restore";global->request.from=1;global->request.to=0;error=global->call(1);if(!error)global_active.erase(name);}
     if(!error){result["retirement_stage"]="audit";global->request.generation=1;error=global->call(5,retirement_wait);result["retirement_attempts"]=int64_t(global->retirement_attempts);}
     if(!error){result["retirement_stage"]="close";error=global->call(2);}
     if(!error){globals.erase(name);result["retirement_stage"]="closed";}
     result["name"]=name;result["binding_scope"]="shared_object";result["object"]=shared_objects.at(name);
     result["controller_lease_closed"]=!error;
    }else{
    auto found=views.find(name);if(found==views.end())throw std::runtime_error("unknown object view");
    if(selected_view==name){error=policy.select(-1);if(error)throw std::runtime_error("clear selected object view");selected_view.clear();}
    auto lease=std::find(leases.begin(),leases.end(),found->second);if(lease==leases.end())throw std::runtime_error("object lease missing");
    if(close(found->second))error=-errno;else{leases.erase(lease);views.erase(found);}
    result["name"]=name;result["controller_lease_closed"]=!error;
    }
   }else if(op=="status"){
    auto name=string(*command,"name");if(!view_members.count(name))throw std::runtime_error("unknown object view");
    auto remaining=command->getInteger("release_wait_ms").value_or(0);if(remaining<0||remaining>10000)throw std::runtime_error("invalid release wait");
    unsigned count;
    if(!view_code.count(name)){
     std::set<std::pair<std::string,unsigned>> units;
     unsigned builtins=0;
     for(auto &member:view_members.at(name)){builtins+=member.second.kind=="builtin";for(auto id:member.second.ids)units.emplace(member.second.kind,id);}
     unsigned programs=0,modules=0;
     do{count=programs=modules=0;for(auto &unit:units){SourceLease code;code.kind=unit.first;code.ids.insert(unit.second);unsigned live=alive(code);count+=live;if(unit.first=="program")programs+=live;else modules+=live;}if(!count||!remaining)break;usleep(1000);--remaining;}while(true);
     result["code_kind"]=composed_views.count(name)?"composed":"builtin";result["code_units"]=int64_t(units.size());result["programs_alive"]=int64_t(programs);result["modules_alive"]=int64_t(modules);
     if(builtins)result["builtin_members"]=int64_t(builtins);
    }else{
    do{count=alive(view_code[name]);if(!count||remaining==0)break;usleep(1000);--remaining;}while(true);
    result["code_kind"]=view_code[name].kind;result["code_units"]=int64_t(view_code[name].ids.size());
    if(view_code[name].kind=="program"){
     result["programs_alive"]=int64_t(count);result["programs"]=int64_t(view_code[name].ids.size());
    }
    }
    result["name"]=name;result["code_units_alive"]=int64_t(count);
    result["controller_view_open"]=bool(views.count(name));
    if(shared_objects.count(name)){
     result["binding_scope"]="shared_object";result["object"]=shared_objects.at(name);
     result["controller_journal_open"]=bool(globals.count(name));
     result["binding_active"]=bool(globals.count(name)&&global_active.count(name));
    }
    shared.lock();shared.load(compatibility,source_leases);
    auto later=collect_sources();for(auto &entry:later)retired.push_back(std::move(entry));
    if(!later.empty())shared.save(compatibility,source_leases);shared.unlock();
   }else if(op=="spawn"){
    auto id=string(*command,"id");auto view=command->getString("view");
    if(!view&&!selected_view.empty())view=selected_view;
    if(jobs.count(id)||(view&&!views.count(view->str())))throw std::runtime_error("invalid workload or view name");
    error=policy.select(view?views[view->str()]:-1);
    if(!error){auto job=std::make_unique<ObjectJob>();result=job->start(*command,true,policy);error=result.getInteger("errno").value_or(-EIO);jobs[id]=std::move(job);}
    int restored=policy.select(selected_view.empty()?-1:views.at(selected_view));if(!error)error=restored;
   }else if(op=="join"){
    auto id=string(*command,"id");if(!jobs.count(id))throw std::runtime_error("unknown workload");result=jobs[id]->join();error=result.getInteger("errno").value_or(-EIO);
   }else if(op=="exec"){
    auto view=command->getString("view");
    if(!view&&!selected_view.empty())view=selected_view;
    if(view){if(!views.count(view->str()))throw std::runtime_error("unknown object view");error=policy.select(views[view->str()]);}
    if(!error){ObjectJob job;result=job.start(*command,false,policy);error=result.getInteger("errno").value_or(-EIO);}
    int restored=policy.select(selected_view.empty()?-1:views.at(selected_view));if(!error)error=restored;
    if(error&&view&&command->getBoolean("rollback_on_failure").value_or(false)){
     auto begin=now_ns();int rollback=policy.revoke(views[view->str()]);result["revocation_ns"]=now_ns()-begin;
     result["rollback_errno"]=rollback;result["binding_revoked"]=!rollback;
     result["rollback_scope"]="future_object_dispatch; old callbacks and shared writes are retained";
    }
   }else throw std::runtime_error("unknown object session operation");
   if(publication){shared.save(compatibility,source_leases);shared.unlock();}
   result["step"]=index;result["errno"]=error;result["mode"]=mode;
   result["retired_source_views"]=std::move(retired);
   result["changed_function_verification"]=false;result["guard_fault_rollback"]=false;
   output<<llvm::formatv("{0}",llvm::json::Value(std::move(result))).str()<<'\n';output.flush();
   if(error!=command->getInteger("expect_errno").value_or(0))throw std::runtime_error("unexpected result at step "+std::to_string(index));
  }
  btf__free(types);return 0;
 }catch(const std::exception &error){std::cerr<<error.what()<<'\n';return 1;}
}
