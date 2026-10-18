/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TASK_LINK_SERVICE_H
#define RT_TASK_LINK_SERVICE_H
#include "../../experiments/rt-live/task_view_trial.h"
class RtTaskLinkService {
 struct Saved {int descriptor;std::set<std::string> names;};
 const llvm::json::Array &catalog;btf *native;Loaded manager;std::string output;
 std::map<std::string,RtFunctionCandidate> candidates;std::set<std::string> selected;
 rt_task_view_owner owner=RT_TASK_VIEW_OWNER_INITIALIZER;
 std::vector<Saved> history;RtObserver observer;bool observing=false;unsigned serial=0;
 std::ofstream journal;
 static const char *reason(int rc){return rc==-ENOENT?"missing_native_entry":rc==-EPROTOTYPE||rc==-EINVAL||rc==-ENOTUNIQ?"entry_check":rc==-EOPNOTSUPP?"execution_context":"runtime_refusal";}
 int request_view(rt_task_request &r,const std::string &label){int rc=rt_task_view_request(manager.object,&r);journal<<label<<','<<rc<<','<<owner.active<<','<<owner.current<<','<<selected.size()<<'\n';journal.flush();return rc;}
 llvm::json::Object prepare(const std::string &name){
  if(candidates.count(name))return llvm::json::Object{{"function",name},{"reason","ready"},{"stage","resident"},{"errno",0},{"applied",false}};
  int nid=btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC);
  auto refused=[&](const char *kind,const char *stage,int rc){return llvm::json::Object{{"function",name},{"reason",kind},{"stage",stage},{"errno",rc},{"applied",false}};};
  if(nid<=0)return refused("missing_native_entry","native_entry",-ENOENT);
  const llvm::json::Object *row=nullptr;for(auto &v:catalog)if(auto *r=v.getAsObject())if(r->getString("function")==name){if(row)return refused("ambiguous_candidate","catalog",-EEXIST);row=r;}
  if(!row||row->getString("status")!="emitted")return refused("not_verified_current_image","catalog",-ENOENT);
  auto candidate=rt_function_candidate(*row,native,LoadContext::syscall,output+"/candidate"+std::to_string(++serial));
  if(candidate.result){int rc=candidate.result;bool failed=candidate.program.rc;close(candidate.program);return refused(failed?rt_candidate_load_reason(rc):"entry_check","program_load",rc);}
  rt_task_request r{};r.operation=1;r.count=1;r.generation=serial;r.sources[0]={unsigned(candidate.program.fd),unsigned(candidate.native_id),unsigned(candidate.compiled_id)};
  int fd=request_view(r,"prepare-"+name);if(fd<0){close(candidate.program);return refused(reason(fd),"cold_link",fd);}::close(fd);
  if(observing)observer.attach(candidate.program.fd,name,1);
  candidates.emplace(name,candidate);return llvm::json::Object{{"function",name},{"reason","ready"},{"stage","current_image_verified"},{"errno",0},{"applied",false}};
 }
 int publish(const std::set<std::string> &next){
  if(next.size()>RT_TASK_EXPORTS)return -E2BIG;
  rt_task_request r{};r.operation=1;r.count=next.size();r.generation=++serial;unsigned slot=0;
  for(auto &name:next){auto &c=candidates.at(name);r.sources[slot++]={unsigned(c.program.fd),unsigned(c.native_id),unsigned(c.compiled_id)};}
  int fd=next.empty()?-1:request_view(r,"compose");if(!next.empty()&&fd<0)return fd;
  // Arm the existing caller-owned journal before selection; a lost reply keeps
  // both code leases and blocks further work until explicit recovery.
  int rc=rt_task_view_owner_choose(&owner,manager.object,fd);if(fd>=0)::close(fd);
  journal<<"select,"<<rc<<','<<owner.active<<','<<owner.current<<','<<next.size()<<'\n';journal.flush();return rc;
 }
public:
 RtTaskLinkService(const llvm::json::Array &rows,btf *types,const char *path,const char *directory):catalog(rows),native(types),output(directory),journal(output+"/task-journal.csv"){
  journal<<"step,result,pending,descriptor,exports\n";manager=load(path,nullptr,nullptr,output+"/task-manager");
 }
 int initialize(){return manager.rc?manager.rc:rt_task_view_owner_init(&owner,manager.object);}
 bool observe(){auto *p=getenv("RT_LINK_COUNT_PLAN"),*o=getenv("RT_LINK_COUNT_OBJECT");if(!p&&!o)return true;if(!p||!o)return false;std::ofstream(output+"/sample-attachments.csv")<<"function,version,slot,rc\n";observing=observer.open(p,o,true,output);return observing;}
 llvm::json::Object execute(const llvm::json::Object &command){
  std::string op=command.getString("op").value_or("").str();int error=0;bool partial=false;llvm::json::Array outcomes;
  if(op=="exec"){if(owner.active)return llvm::json::Object{{"op",op},{"errno",-EOWNERDEAD},{"reason","recovery_required"}};return rt_link_exec(command,output);}
  if(op=="rollback"){
   if(owner.active)error=rt_task_view_trial_finish(&owner,manager.object,0);
   else if(history.empty())error=-ENOENT;
   else{auto &saved=history.back();error=rt_task_view_owner_choose(&owner,manager.object,saved.descriptor);if(!error){selected=saved.names;if(saved.descriptor>=0)::close(saved.descriptor);history.pop_back();}}
  }else if(op=="status"){}
  else if(op=="link"||op=="unlink"||op=="link_all"){
   if(owner.active)error=-EOWNERDEAD;
   else{
    std::vector<std::string> names;std::set<std::string> seen;
    if(op=="link_all"){for(auto &v:catalog)if(auto *r=v.getAsObject())if(auto n=r->getString("function"))names.push_back(n->str());}
    else if(auto *list=command.getArray("functions")){for(auto &v:*list){auto n=v.getAsString();if(!n){error=-EINVAL;break;}names.push_back(n->str());}}else error=-EINVAL;
    auto next=selected;
    if(!error)for(auto &name:names){
     if(!seen.insert(name).second){outcomes.push_back(llvm::json::Object{{"function",name},{"reason","duplicate_request"},{"stage","selection"},{"errno",0},{"applied",false}});continue;}
     if(op=="unlink"){bool changed=next.erase(name);outcomes.push_back(llvm::json::Object{{"function",name},{"reason",changed?"unlinked":"not_owned"},{"stage","selection"},{"errno",0},{"applied",bool(changed)}});}
     else{auto r=prepare(name);if(r.getInteger("errno").value_or(-EINVAL)){partial=true;}else{bool changed=next.insert(name).second;r["reason"]=changed?"linked":"already_linked";r["applied"]=changed;}outcomes.push_back(std::move(r));}
    }
    if(!error&&next!=selected){
     int previous=owner.current<0?-1:fcntl(owner.current,F_DUPFD_CLOEXEC,0);
     if(owner.current>=0&&previous<0)error=-errno;
     else{error=publish(next);if(!error){history.push_back({previous,selected});selected=std::move(next);}else if(previous>=0)::close(previous);}
    }
    if(error)for(auto &v:outcomes)if(auto *r=v.getAsObject()){if(r->getBoolean("applied").value_or(false)){(*r)["applied"]=false;(*r)["reason"]=reason(error);(*r)["errno"]=error;(*r)["stage"]="publication";}}
   }
  }else error=-EINVAL;
  llvm::json::Array active;for(auto &n:selected)active.push_back(n);
  return llvm::json::Object{{"op",op},{"scope","task"},{"errno",error},{"reason",owner.active?"recovery_required":error?"runtime_refusal":partial?"partial":"complete"},
   {"recovery_pending",bool(owner.active)},{"partial",partial&&!error},{"active",std::move(active)},{"functions",std::move(outcomes)}};
 }
 int finish(){int rc=owner.active?rt_task_view_trial_finish(&owner,manager.object,0):0;if(!rc)rc=rt_task_view_owner_close(&owner,manager.object);if(observing)observer.finish();for(auto &s:history)if(s.descriptor>=0)::close(s.descriptor);for(auto &[n,c]:candidates)close(c.program);close(manager);return rc;}
};
static int rt_task_link_service(const char *catalog,const char *manager,const char *commands,const char *output){
 auto bytes=llvm::MemoryBuffer::getFile(catalog);if(!bytes)return 2;auto parsed=llvm::json::parse((*bytes)->getBuffer());if(!parsed||!parsed->getAsArray())return 2;
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 2;
 RtTaskLinkService service(*parsed->getAsArray(),native,manager,output);if(service.initialize()||!service.observe()){btf__free(native);return 2;}
 std::ifstream file;if(strcmp(commands,"-")){file.open(commands);if(!file)return 2;}
 auto &stream=strcmp(commands,"-")?static_cast<std::istream&>(file):std::cin;std::string line;
 while(std::getline(stream,line)){auto v=llvm::json::parse(line);auto result=v&&v->getAsObject()?service.execute(*v->getAsObject()):llvm::json::Object{{"errno",-EINVAL},{"reason","invalid_command"}};llvm::outs()<<llvm::formatv("{0}\n",llvm::json::Value(std::move(result)));llvm::outs().flush();}
 int rc=service.finish();btf__free(native);return rc?1:0;
}
#endif
