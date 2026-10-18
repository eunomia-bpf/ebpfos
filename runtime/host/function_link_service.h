/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_LINK_SERVICE_H
#define RT_FUNCTION_LINK_SERVICE_H
#include <iostream>
#include "workload.h"
#include "command_catalog.h"
#include <cstdlib>
#include <llvm/Support/FormatVariadic.h>
// Both the batch publisher and named interface use this cold journal operation.
// Query actual state after an error; never infer publication from a reply alone.
static int rt_link_transition(Loaded &manager,rt_entry_request &r,unsigned from,
 unsigned to,std::ofstream &journal,const std::string &label){
 r.operation=1;r.from=from;r.to=to;int rc=request(manager,r,journal,label);
 if(rc){r.operation=2;int query=request(manager,r,journal,label+"-state");if(query)return query;}
 return rc;
}
class RtFunctionLinkService {
 struct Member {Candidate source;Loaded manager;rt_entry_request request{};unsigned state=0;};
 struct Change {std::string name;unsigned before,after;};
 struct Outcome {std::string name,reason,stage;int result=0;};
 const llvm::json::Array &catalog;btf *native;std::string manager_path,output;
 std::map<std::string,std::unique_ptr<Member>> members;
 std::vector<std::vector<Change>> history;std::vector<Change> pending;
 std::ofstream journal,patches;RtObserver observer;bool observing=false;
 unsigned serial=0;
 static const char *link_reason(int rc){
  if(rc==-ENOENT)return "missing_native_entry";
  if(rc==-EOPNOTSUPP)return "execution_context";
  if(rc==-EPROTOTYPE||rc==-EINVAL||rc==-ERANGE)return "entry_check";
  return "runtime_refusal";
 }
 int inspect(Member &m,const std::string &label){
  return !m.source.ip||code(m.manager,m.request,journal,patches,m.source,m.state,label)?0:-EIO;
 }
 int change(Member &m,unsigned to,const std::string &label){
  int rc=rt_link_transition(m.manager,m.request,m.state,to,journal,label);
  if(m.request.state<0||m.request.state>1)return rc?rc:-EUCLEAN;
  m.state=m.request.state;int checked=inspect(m,label);return rc?rc:checked;
 }
 int recover(){
  while(!pending.empty()){
   auto &c=pending.back();auto &m=*members.at(c.name);
   // Read actual state even if the previous transport did not acknowledge it.
   m.request.operation=2;int rc=request(m.manager,m.request,journal,"recover-state-"+c.name);
   if(rc||m.request.state<0||m.request.state>1)return rc?rc:-EUCLEAN;
   m.state=m.request.state;rc=change(m,c.before,"recover-"+c.name);if(rc)return rc;
   pending.pop_back();
  }return 0;
 }
 Outcome prepare(const std::string &name,const llvm::json::Array &offers,bool refresh=false){
  if(members.count(name))return refresh?Outcome{name,"version_refresh_unsupported","catalog",-EOPNOTSUPP}:Outcome{name,"ready","resident",0};
  int nid=btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC);
  if(nid<=0)return {name,"missing_native_entry","native_entry",-ENOENT};
  const llvm::json::Object *row=nullptr;
  for(auto &value:offers){auto *candidate=value.getAsObject();if(candidate&&candidate->getString("function")==name){
   if(row)return {name,"ambiguous_candidate","catalog",-EEXIST};row=candidate;}}
  if(!row||row->getString("status")!="emitted")return {name,"not_verified_current_image","catalog",-ENOENT};
  auto object=row->getString("object"),table=row->getString("fields");
  if(!object||!table)return {name,"invalid_candidate","catalog",-EINVAL};
  auto m=std::make_unique<Member>();auto &c=m->source;c.name=name;c.module=row->getString("module").value_or("").str();
  std::string prefix=output+"/candidate"+std::to_string(++serial);
  auto candidate=rt_function_candidate(*row,native,LoadContext::native_entry,prefix);c.first=candidate.program;
  if(candidate.result){int rc=candidate.result;bool failed=c.first.rc;close(c.first);return {name,failed?rt_candidate_load_reason(rc):"missing_compiled_export","program_load",rc};}
  int id=candidate.compiled_id;
  c.entry={unsigned(nid),unsigned(id),unsigned(c.first.fd),unsigned(c.first.fd)};
  c.first_target=candidate.address;c.second_target=c.first_target;
  c.bindings[0]={unsigned(c.first.fd),unsigned(id),c.first_target,object->str(),table->str(),prefix};
  if(auto *site=row->getObject("site"))c.ip=site->getInteger("trace_address").value_or(0);
  m->manager=load(manager_path.c_str(),nullptr,nullptr,prefix+"-manager");
  if(m->manager.rc){int rc=m->manager.rc;close(m->manager);close(c.first);return {name,"runtime_refusal","manager_load",rc};}
  auto &r=m->request;r.count=1;r.entries[0]=c.entry;
  int rc=request(m->manager,r,journal,"prepare-"+name);
  if(rc){
   // An open may have executed before a transport failure. Close through the
   // manager before releasing descriptors; the kernel retains published code.
   r.operation=3;request(m->manager,r,journal,"refused-close-"+name);
   close(m->manager);close(c.first);return {name,link_reason(rc),"cold_link",rc};
  }
  if(c.ip){r.operation=5;r.probe_address=c.ip;rc=request(m->manager,r,journal,"original-"+name);
   if(!rc&&!r.probe_result){c.before[0]=r.probe_first;c.before[1]=r.probe_second;}else rc=rc?rc:r.probe_result;}
  if(rc||!c.first_target){r.operation=3;request(m->manager,r,journal,"invalid-close-"+name);close(m->manager);close(c.first);return {name,"entry_check","entry_readback",rc?rc:-ENOENT};}
  if(observing)observer.attach(c.first.fd,name,1);
  members.emplace(name,std::move(m));return {name,"ready","current_image_verified",0};
 }
 llvm::json::Array active()const{
  llvm::json::Array result;for(auto &[name,m]:members)if(m->state)result.push_back(name);return result;
 }
public:
 RtFunctionLinkService(const llvm::json::Array &rows,btf *types,std::string manager,std::string out):
 catalog(rows),native(types),manager_path(std::move(manager)),output(std::move(out)),
 journal(output+"/link-journal.csv"),patches(output+"/entry-bytes.csv"){
  journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";
  patches<<"phase,module,function,version,trace_address,word0,word1,target,matched,dump_prefix\n";
 }
 bool observe(){
  auto *plan=getenv("RT_LINK_COUNT_PLAN"),*object=getenv("RT_LINK_COUNT_OBJECT");
  if(!plan&&!object)return true;if(!plan||!object)return false;
  std::ofstream(output+"/sample-attachments.csv")<<"function,version,slot,rc\n";
  observing=observer.open(plan,object,true,output);return observing;
 }
 llvm::json::Object execute(const llvm::json::Object &command){
  auto operation=command.getString("op");std::string op=operation?operation->str():"";
  llvm::json::Array outcomes;int error=0,recovery=0;bool refused=false;
  if(op=="exec"){if(!pending.empty())return llvm::json::Object{{"op",op},{"errno",-EOWNERDEAD},{"reason","recovery_required"}};return rt_link_exec(command,output);}
  if(op=="status"){
   for(auto &[name,m]:members){m->request.operation=2;int rc=request(m->manager,m->request,journal,"status-"+name);
    if(rc||m->request.state<0||m->request.state>1){error=rc?rc:-EUCLEAN;break;}m->state=m->request.state;}
  }else if(op=="rollback"){
   bool failed=!pending.empty();if(!failed){if(history.empty())error=-ENOENT;else{
    for(auto c:history.back())pending.push_back({c.name,c.before,c.after});}}
   if(!error){error=recover();if(!error&&!failed)history.pop_back();}
  }else if(op=="link"||op=="unlink"||op=="link_all"){
   if(!pending.empty())error=-EOWNERDEAD;
   else{
    RtCommandCatalog offered(command,catalog);
    if(offered.error)error=offered.error;
    if(op=="unlink"&&command.get("catalog"))error=-EINVAL;
    std::vector<std::string> names;
    if(op=="link_all"){for(auto &item:*offered.rows)if(auto *r=item.getAsObject())if(auto name=r->getString("function"))names.push_back(name->str());}
    else if(auto *list=command.getArray("functions")){
     for(auto &item:*list){auto name=item.getAsString();if(!name){error=-EINVAL;break;}names.push_back(name->str());}
    }else error=-EINVAL;
    std::vector<Outcome> results;std::vector<Change> changes;std::set<std::string> seen;
    // Complete checks for every requested name before any binding changes.
    if(!error)for(auto &name:names){
     if(!seen.insert(name).second){results.push_back({name,"duplicate_request","selection",0});continue;}
     auto found=members.find(name);Outcome result{name,"ready","resident",0};
     if(op!="unlink")result=prepare(name,*offered.rows,offered.supplied());
     else if(found==members.end()){
      if(btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC)<=0)result={name,"missing_native_entry","native_entry",-ENOENT};
      else result={name,"not_owned","selection",0};
     }
     found=members.find(name);
     if(result.result){refused=true;}
     else if(found!=members.end()){
      unsigned to=op=="unlink"?0:1;auto &m=*found->second;
      if(m.state==to)result.reason=to?"already_linked":"already_native";
      else changes.push_back({name,m.state,to});
     }results.push_back(result);
    }
    if(!error)for(auto &c:changes){
     pending.push_back(c);error=change(*members.at(c.name),c.after,op+"-"+c.name);
     if(error){for(auto &r:results)if(r.name==c.name){r.result=error;r.reason="runtime_refusal";r.stage="switch";}recovery=recover();break;}
    }
    if(!error){if(!changes.empty())history.push_back(changes);pending.clear();}
    for(auto &r:results){bool applied=!error&&r.reason!="duplicate_request"&&std::any_of(changes.begin(),changes.end(),[&](auto &c){return c.name==r.name;});
     if(r.reason=="ready")r.reason=error?"rolled_back":applied?(op=="unlink"?"unlinked":"linked"):"unchanged";
     outcomes.push_back(llvm::json::Object{{"function",r.name},{"reason",r.reason},{"stage",r.stage},{"errno",r.result},{"applied",applied}});}
   }
  }else error=-EINVAL;
  if(error&&outcomes.empty()&&command.get("catalog")&&(op=="link"||op=="link_all"))outcomes=rt_catalog_request_refusals(command,error);
  return llvm::json::Object{{"op",op},{"errno",error},{"recovery_errno",recovery},{"partial",refused&&!error},{"recovery_pending",!pending.empty()},{"recovery_function",pending.empty()?"":pending.back().name},
   {"reason",error?(error==-EOWNERDEAD?"recovery_required":op=="rollback"&&error==-ENOENT?"no_transaction":"runtime_refusal"):refused?"partial":"complete"},
   {"active",active()},{"functions",std::move(outcomes)}};
 }
 int finish(){
  int rc=pending.empty()?0:recover();
  for(auto &[name,m]:members){int error=change(*m,0,"shutdown-"+name);if(error&&!rc)rc=error;
   if(!error){m->request.operation=3;error=request(m->manager,m->request,journal,"close-"+name);if(error&&!rc)rc=error;}}
  if(observing)observer.finish();
  for(auto &[name,m]:members){close(m->manager);close(m->source.first);}return rc;
 }
};
static int rt_function_link_service(const char *catalog,const char *manager,const char *commands,const char *output){
 auto input=llvm::MemoryBuffer::getFile(catalog);if(!input)return 2;
 auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed||!parsed->getAsArray())return 2;
 // The same transport resource adjustment as the batch path, sized from the
 // catalog. This does not alter any verification budget or call-path work.
 struct rlimit limit{};if(getrlimit(RLIMIT_NOFILE,&limit))return 2;
 auto previous=limit.rlim_cur;auto needed=rlim_t(parsed->getAsArray()->size())*16+1024;
 limit.rlim_cur=std::max(limit.rlim_cur,needed);limit.rlim_max=std::max(limit.rlim_max,limit.rlim_cur);
 if(setrlimit(RLIMIT_NOFILE,&limit))return 2;
 std::ofstream(std::string(output)+"/fd-limits.csv")<<"soft_before,soft_after,hard\n"<<previous<<','<<limit.rlim_cur<<','<<limit.rlim_max<<'\n';
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 2;
 RtFunctionLinkService service(*parsed->getAsArray(),native,manager,output);if(!service.observe()){btf__free(native);return 2;}
 std::ifstream file;if(strcmp(commands,"-")){file.open(commands);if(!file){btf__free(native);return 2;}}
 auto &stream=strcmp(commands,"-")?static_cast<std::istream&>(file):std::cin;std::string line;
 while(std::getline(stream,line)){
  auto value=llvm::json::parse(line);llvm::json::Object result;
  if(!value||!value->getAsObject())result=llvm::json::Object{{"errno",-EINVAL},{"reason","invalid_command"}};
  else result=service.execute(*value->getAsObject());
  llvm::outs()<<llvm::formatv("{0}\n",llvm::json::Value(std::move(result)));llvm::outs().flush();
 }
 int rc=service.finish();btf__free(native);return rc?1:0;
}
#endif
