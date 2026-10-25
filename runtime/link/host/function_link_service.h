/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_LINK_SERVICE_H
#define RT_FUNCTION_LINK_SERVICE_H
#include <iostream>
#include "workload.h"
#include "command_catalog.h"
#include "complete_selection.h"
#include <cstdlib>
#include <llvm/Support/FormatVariadic.h>
#include "../include/function_switch_timing.h"
// Both the batch publisher and named interface use this cold journal operation.
// Query actual state after an error; never infer publication from a reply alone.
static int rt_link_transition(Loaded &manager,rt_entry_request &r,unsigned from,
 unsigned to,std::ofstream &journal,const std::string &label,std::ofstream *times=nullptr){
 int map=times?bpf_object__find_map_fd_by_name(manager.object,"entry_sw_times"):-1;unsigned key=0;
 rt_function_switch_timing before{},after{};
 bool read_before=map>=0&&!bpf_map_lookup_elem(map,&key,&before);
 r.operation=1;r.from=from;r.to=to;int rc=request(manager,r,journal,label);
 if(map>=0){
  bool observed=read_before&&!bpf_map_lookup_elem(map,&key,&after)&&after.sequence==before.sequence+1;
  *times<<label<<','<<observed<<','<<rc<<','<<after.sequence<<','<<after.descriptor<<','<<from<<','<<to<<','
   <<after.from<<','<<after.to<<','<<after.result<<','<<after.begin_ns<<','<<after.end_ns<<','
   <<after.clock_begin_ns<<','<<after.clock_end_ns<<",CLOCK_MONOTONIC\n";times->flush();
 }
 if(rc){r.operation=2;int query=request(manager,r,journal,label+"-state");if(query)return query;}
 return rc;
}
class RtFunctionLinkService {
 struct Version {Loaded program;Binding binding;unsigned program_id=0;};
 struct Journal {Loaded manager;rt_entry_request request{};Candidate source{};unsigned state=0,slots[2]={0,0};};
 struct Member {Candidate source{};std::vector<Version> versions;std::vector<std::unique_ptr<Journal>> journals;Journal *current=nullptr;unsigned selected=0;bool published=false;};
 struct Change {std::string name;unsigned before,after;};
 struct Outcome {std::string name,reason,stage;int result=0;unsigned version=0;std::string preparation_reason,preparation_stage;};
 const llvm::json::Array &catalog;btf *native;std::string manager_path,output;
 std::map<std::string,std::unique_ptr<Member>> members;
 std::vector<std::vector<Change>> history;std::vector<Change> pending;
 std::ofstream journal,patches,switch_times;RtObserver observer;bool observing=false;unsigned serial=0;
 static const char *link_reason(int rc){
  if(rc==-ENOENT)return "missing_native_entry";
  if(rc==-EOPNOTSUPP)return "execution_context";
  if(rc==-EPROTOTYPE||rc==-EINVAL||rc==-ERANGE)return "entry_check";
  return "runtime_refusal";
 }
 int state(Member &m){
  auto &j=*m.current;int actual=j.request.state;
  if(actual<0||actual>2)return -EUCLEAN;
  if(actual&&(!j.slots[actual-1]||j.slots[actual-1]>m.versions.size()))return -EUCLEAN;
  j.state=actual;m.selected=actual?j.slots[actual-1]:0;return 0;
 }
 int query(Member &m,const std::string &label){
  if(!m.current)return 0;
  auto &j=*m.current;j.request.operation=2;int rc=request(j.manager,j.request,journal,label);return rc?rc:state(m);
 }
 int inspect(Member &m,const std::string &label){
  auto &j=*m.current;
  // A cold journal can refer to a site owned by another client. If our
  // publication refused, that owner's later unlink is legal; its old bytes
  // are not our native baseline to enforce at shutdown.
  if(!j.state&&!m.published)return 0;
  return !j.source.ip||code(j.manager,j.request,journal,patches,j.source,j.state,label)?0:-EIO;
 }
 int release_unused_journals(Member &m){
  // Version programs remain resident. A cold journal that is neither active
  // nor current owns only preparation resources; its descriptor can be
  // checked again if a later native-to-version publication needs it.
  for(auto i=m.journals.begin();i!=m.journals.end();){
   auto &j=**i;if(&j==m.current||j.state){++i;continue;}
   j.request.operation=3;int rc=request(j.manager,j.request,journal,"discard-cold-"+m.source.name);
   if(rc)return rc;
   close(j.manager);i=m.journals.erase(i);
  }return 0;
 }
 int open_journal(Member &m,unsigned version,std::string &stage){
  stage="cold_release";int released=release_unused_journals(m);if(released)return released;
  auto &v=m.versions.at(version-1);auto j=std::make_unique<Journal>();j->source=m.source;
  j->source.first_target=j->source.second_target=v.binding.target;j->source.bindings[0]=j->source.bindings[1]=v.binding;
  j->slots[0]=j->slots[1]=version;std::string prefix=output+"/journal"+std::to_string(++serial);
  stage="manager_load";j->manager=load(manager_path.c_str(),nullptr,nullptr,prefix);
  if(j->manager.rc){int rc=j->manager.rc;close(j->manager);return rc;}
  auto &r=j->request;r.count=1;r.entries[0]={m.source.entry.native_function,v.binding.id,v.binding.fd,v.binding.fd};
  stage="cold_link";int rc=request(j->manager,r,journal,"prepare-"+m.source.name+"-v"+std::to_string(version));
  // Only the initial, unowned entry supplies the baseline. A later cold
  // journal is prepared while our old compiled version can still be active.
  if(!rc&&m.journals.empty()&&m.source.ip){stage="entry_readback";r.operation=5;r.probe_address=m.source.ip;
   rc=request(j->manager,r,journal,"original-"+m.source.name);
   if(!rc)rc=r.probe_result;
   if(!rc){m.source.before[0]=r.probe_first;m.source.before[1]=r.probe_second;}}
  // A cold refusal can return before acquiring an entry descriptor. Release
  // only an acquired entry; the loaded manager still needs its own cleanup.
  if(rc){if(r.descriptor>=0){r.operation=3;request(j->manager,r,journal,"refused-close-"+m.source.name);}close(j->manager);return rc;}
  j->source.before[0]=m.source.before[0];j->source.before[1]=m.source.before[1];
  if(!m.current)m.current=j.get();m.journals.push_back(std::move(j));return 0;
 }
 int change(Member &m,unsigned to,const std::string &label){
  if(to>m.versions.size()||(to&&m.versions[to-1].program.fd<0))return -EINVAL;
  if(!m.current){if(!to)return 0;std::string stage;int rc=open_journal(m,to,stage);if(rc)return rc;}
  if(to&&m.current->state==0){
   // No old compiled frame is introduced just to stage from native. Use an
   // already prepared inactive journal, or construct one for this version.
   Journal *ready=nullptr;
   for(auto &j:m.journals)if(!j->state&&(j->slots[0]==to||j->slots[1]==to)){ready=j.get();break;}
   if(!ready){std::string stage;int rc=open_journal(m,to,stage);if(rc)return rc;ready=m.journals.back().get();}
   m.current=ready;
  }
  auto &j=*m.current;unsigned physical=0;
  if(to){
   if(j.state&&j.slots[j.state-1]==to)physical=j.state;
   else if(j.slots[0]==to)physical=1;
   else if(j.slots[1]==to)physical=2;
   else{
    if(!j.state)return -EUCLEAN;
    physical=3-j.state;auto &binding=m.versions[to-1].binding;
    auto &r=j.request;r.operation=6;r.from=j.state;r.count=1;
    r.entries[0]={m.source.entry.native_function,binding.id,binding.fd,binding.fd};
    // A failed reply may follow a successful inactive-slot update. Mark the
    // slot unknown BEFORE dispatch; only a fresh acknowledged prepare makes
    // it selectable. The active slot and all version leases stay intact.
    j.slots[physical-1]=0;int rc=request(j.manager,r,journal,label+"-prepare");
    if(rc)return rc;if(r.state!=int(j.state))return -EUCLEAN;
    j.slots[physical-1]=to;j.source.bindings[physical-1]=binding;
    if(physical==1)j.source.first_target=binding.target;else j.source.second_target=binding.target;
   }
  }
  if(!j.state&&physical&&!m.published&&m.source.ip){
   // A refused first publication may have observed a peer's jump. Refresh
   // the unowned baseline on a later attempt, after that peer can leave.
   auto &r=j.request;r.operation=5;r.probe_address=m.source.ip;
   int rc=request(j.manager,r,journal,label+"-baseline");if(rc||r.probe_result)return rc?rc:r.probe_result;
   m.source.before[0]=r.probe_first;m.source.before[1]=r.probe_second;
   for(auto &owned:m.journals){owned->source.before[0]=r.probe_first;owned->source.before[1]=r.probe_second;}
  }
  // Attach before publication, then release old observers only after the
  // checked transition and readback. Resident target programs and cumulative
  // counter maps remain owned; selecting an old version reattaches its key.
  if(observing&&to&&!observer.attached(m.source.name,to))observer.attach(m.versions[to-1].program.fd,m.source.name,to);
  int rc=rt_link_transition(j.manager,j.request,j.state,physical,journal,label,&switch_times);
  int observed=state(m);if(observed)return rc?rc:observed;
  if(j.state)m.published=true;
  int checked=inspect(m,label);
  if(!rc&&!checked&&observing)for(unsigned version=1;version<=m.versions.size();++version)if(version!=m.selected)observer.detach(m.source.name,version);
  return rc?rc:checked;
 }
 int recover(){
  while(!pending.empty()){
   auto &c=pending.back();auto &m=*members.at(c.name);
   int rc=query(m,"recover-state-"+c.name);if(rc)return rc;
   rc=change(m,c.before,"recover-"+c.name);if(rc)return rc;pending.pop_back();
  }return 0;
 }
 Outcome prepare(const std::string &name,const llvm::json::Array &offers,bool refresh=false){
  auto found=members.find(name);
  if(found!=members.end()&&refresh){int rc=release_unused_journals(*found->second);if(rc)return {name,"runtime_refusal","cold_release",rc};}
  if(found!=members.end()&&!refresh){
   auto &m=*found->second;if(m.selected)return {name,"ready","resident",0,m.selected};
   for(unsigned i=0;i<m.versions.size();++i)if(m.versions[i].program.fd>=0)return {name,"ready","resident",0,i+1};
   // Retired handles never designate later descriptor reuse. An ordinary
   // catalog link can prepare a new version after all resident handles close.
  }
  int nid=btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC);
  if(nid<=0)return {name,"missing_native_entry","native_entry",-ENOENT};
  const llvm::json::Object *row=nullptr;
  for(auto &value:offers)if(auto *r=value.getAsObject())if(r->getString("function")==name){if(row)return {name,"ambiguous_candidate","catalog",-EEXIST};row=r;}
  if(!row||row->getString("status")!="emitted")return {name,"not_verified_current_image","catalog",-ENOENT,0,
    row?row->getString("reason").value_or("").str():"",row?row->getString("stage").value_or("").str():""};
  auto object=row->getString("object"),table=row->getString("fields");if(!object||!table)return {name,"invalid_candidate","catalog",-EINVAL};
  std::string prefix=output+"/candidate"+std::to_string(++serial);
  auto candidate=rt_function_candidate(*row,native,LoadContext::native_entry,prefix);
  if(candidate.result){int rc=candidate.result;bool failed=candidate.program.rc;close(candidate.program);return {name,failed?rt_candidate_load_reason(rc):"missing_compiled_export","program_load",rc};}
  auto fresh=std::make_unique<Member>();Member &m=found==members.end()?*fresh:*found->second;
  if(found==members.end()){
   m.source.name=name;m.source.module=row->getString("module").value_or("").str();m.source.entry.native_function=nid;
   if(auto *site=row->getObject("site"))m.source.ip=site->getInteger("trace_address").value_or(0);
  }
  unsigned version=m.versions.size()+1;
  bpf_prog_info info{};unsigned bytes=sizeof(info);unsigned id=bpf_obj_get_info_by_fd(candidate.program.fd,&info,&bytes)?0:info.id;
  m.versions.push_back({candidate.program,{unsigned(candidate.program.fd),unsigned(candidate.compiled_id),candidate.address,object->str(),table->str(),prefix},id});
  std::string stage;int rc=open_journal(m,version,stage);
  if(rc){close(m.versions.back().program);m.versions.pop_back();return {name,stage=="cold_link"?link_reason(rc):"runtime_refusal",stage,rc};}
  if(found==members.end())members.emplace(name,std::move(fresh));
  return {name,"ready","current_image_verified",0,version};
 }
 bool protected_version(const std::string &name,unsigned version)const{
  auto &m=*members.at(name);if(m.selected==version)return true;
  for(auto &transaction:history)for(auto &c:transaction)if(c.name==name&&(c.before==version||c.after==version))return true;
  for(auto &c:pending)if(c.name==name&&(c.before==version||c.after==version))return true;
  return false;
 }
 int retire(const llvm::json::Object &command,llvm::json::Array &outcomes,llvm::json::Array &retired,unsigned &detached){
  if(!pending.empty())return -EOWNERDEAD;
  auto *list=command.getArray("functions");auto *choices=command.getObject("candidates");
  if(!list||!choices)return -EINVAL;
  std::set<std::string> names;for(auto &value:*list){auto name=value.getAsString();if(!name||!names.insert(name->str()).second)return -EINVAL;}
  if(names.empty()||choices->size()!=names.size())return -EINVAL;
  std::map<std::string,unsigned> targets;bool refused=false;
  // Closing loader descriptors is irreversible for these stable handles.
  // Check the whole batch before releasing any descriptor or observer.
  for(auto &name:names){
   auto version=choices->getInteger(name);auto found=members.find(name);int error=0;
   if(!version||*version<=0||found==members.end()||uint64_t(*version)>found->second->versions.size())error=-EINVAL;
   else if(protected_version(name,unsigned(*version)))error=-EBUSY;
   if(!error)targets.emplace(name,unsigned(*version));else refused=true;
   outcomes.push_back(llvm::json::Object{{"function",name},{"candidate",version.value_or(0)},{"errno",error},{"reason",error==-EBUSY?"candidate_in_use":error?"invalid_resident_candidate":"ready"},{"stage","retirement"},{"applied",false}});
  }
  if(refused){for(auto &row:outcomes)if(auto *item=row.getAsObject())if(item->getInteger("errno")==0){(*item)["errno"]=-ECANCELED;(*item)["reason"]="component_incomplete";}return -ECANCELED;}
  for(auto &[name,version]:targets){
   auto &m=*members.at(name);
   for(auto i=m.journals.begin();i!=m.journals.end();){auto &j=**i;
    // Active entry slots retain their own program leases. Native, unowned
    // journals can release preparation resources without a code transition.
    if(j.state||(j.slots[0]!=version&&j.slots[1]!=version)){++i;continue;}
    j.request.operation=3;int rc=request(j.manager,j.request,journal,"retire-cold-"+name);if(rc)return rc;
    if(&j==m.current)m.current=nullptr;close(j.manager);i=m.journals.erase(i);
   }
  }
  for(auto &[name,version]:targets){
   auto &v=members.at(name)->versions[version-1];bool changed=v.program.fd>=0;
   if(observing)detached+=observer.detach(name,version);
   if(changed){unsigned id=v.program_id;
    close(v.program);retired.push_back(llvm::json::Object{{"function",name},{"candidate",version},{"version",version},{"program_id",int64_t(id)}});}
   for(auto &row:outcomes)if(auto *item=row.getAsObject())if(item->getString("function")==name){(*item)["applied"]=changed;(*item)["reason"]=changed?"retired":"already_retired";}
  }return 0;
 }
 using LifetimeKey=std::pair<std::string,unsigned>;
 llvm::json::Array lifetimes(unsigned wait_ms,unsigned &polls,const std::set<LifetimeKey> *wait_for)const{
  auto now=[](){timespec t{};clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;};
  auto deadline=now()+uint64_t(wait_ms)*1000000;
  for(;;){llvm::json::Array rows;bool pending=false;++polls;
   for(auto &[name,m]:members)for(unsigned i=0;i<m->versions.size();++i){auto &v=m->versions[i];
    int fd=v.program_id?bpf_prog_get_fd_by_id(v.program_id):-1;
    int error=v.program_id?(fd<0?-errno:0):-ENODATA;if(fd>=0)::close(fd);
    bool resident=v.program.fd>=0;
    pending|=!resident&&!error&&(!wait_for||wait_for->count({name,i+1}));
    rows.push_back(llvm::json::Object{{"function",name},{"candidate",i+1},{"version",i+1},{"program_id",int64_t(v.program_id)},{"resident",resident},{"lookup_errno",error}});
   }
   // Diagnostic polling drops only its own temporary lookup descriptors.
   // Published entry leases can outlive loader handles and an empty binding
   // set. Neither timeout nor an unlinked site establishes quiescence.
   if(!pending||!wait_ms||now()>=deadline)return rows;
   usleep(10000);
  }
 }
 llvm::json::Array active()const{llvm::json::Array result;for(auto &[name,m]:members)if(m->selected)result.push_back(name);return result;}
 llvm::json::Array bindings()const{llvm::json::Array result;for(auto &[name,m]:members)if(m->selected)result.push_back(llvm::json::Object{{"function",name},{"candidate",m->selected},{"physical",m->current->state}});return result;}
public:
 RtFunctionLinkService(const llvm::json::Array &rows,btf *types,std::string manager,std::string out):
 catalog(rows),native(types),manager_path(std::move(manager)),output(std::move(out)),journal(output+"/link-journal.csv"),patches(output+"/entry-bytes.csv"),switch_times(output+"/switch-kernel-times.csv"){
  switch_times<<"operation,observed,control_result,sequence,descriptor,requested_from,requested_to,from,to,kernel_result,begin_ns,end_ns,clock_begin_ns,clock_end_ns,clock\n";
  journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";patches<<"phase,module,function,version,trace_address,word0,word1,target,matched,dump_prefix\n";
 }
 bool observe(){auto *plan=getenv("RT_LINK_COUNT_PLAN"),*object=getenv("RT_LINK_COUNT_OBJECT");if(!plan&&!object)return true;if(!plan||!object)return false;
  auto *timing=getenv("RT_LINK_SAMPLE_TIMING");
  std::ofstream(output+"/sample-attachments.csv")<<"function,version,slot,rc\n";observing=observer.open(plan,object,!(timing&&std::string(timing)=="1"),output);return observing;}
 llvm::json::Object execute(const llvm::json::Object &command){
  if(command.getString("op")=="exec"&&command.get("rollback_on_failure"))return llvm::json::Object{{"op","exec"},{"errno",-EOPNOTSUPP},{"reason","task_scope_required"}};
  std::string op=command.getString("op").value_or("").str();llvm::json::Array outcomes,retired;unsigned detached=0;int error=0,recovery=0;bool refused=false;
  if(op=="spawn"||op=="join"||op=="job_status")return llvm::json::Object{{"op",op},{"errno",-EOPNOTSUPP},{"reason","task_scope_required"}};
  // These options describe status only. Validate before an exec, publication,
  // unlink or retirement can have effects; an invalid query scope must never
  // turn a completed mutation into an EINVAL reply.
  if(op!="status"&&(command.get("lifetimes")||command.get("lifetime_candidates")||command.get("lifetime_wait_ms")))error=-EINVAL;
  if(!error&&op=="status"&&command.get("lifetimes")&&!command.getBoolean("lifetimes"))error=-EINVAL;
  unsigned wait_ms=0;std::set<LifetimeKey> wait_for;bool limited=command.get("lifetime_candidates");
  if(!error&&limited){
   auto *list=command.getArray("lifetime_candidates");
   if(op!="status"||!command.getBoolean("lifetimes").value_or(false)||!list)error=-EINVAL;
   else for(auto &value:*list){auto *row=value.getAsObject();if(!row){error=-EINVAL;break;}
    auto name=row->getString("function");auto candidate=row->getInteger("candidate");
    if(!name||!candidate||*candidate<=0){error=-EINVAL;break;}
    auto found=members.find(name->str());if(found==members.end()||uint64_t(*candidate)>found->second->versions.size()){error=-EINVAL;break;}
    wait_for.emplace(name->str(),unsigned(*candidate));
   }
  }
  if(!error&&op=="status"&&command.get("lifetime_wait_ms")){
   auto value=command.getInteger("lifetime_wait_ms");
   if(!command.getBoolean("lifetimes").value_or(false)||!value||*value<0||*value>5000)error=-EINVAL;
   else wait_ms=unsigned(*value);
  }
  if(!error&&op=="exec"){if(!pending.empty())return llvm::json::Object{{"op",op},{"errno",-EOWNERDEAD},{"reason","recovery_required"}};return rt_link_exec(command,output);}
  if(error){}
  else if(op=="status"){for(auto &[name,m]:members){error=query(*m,"status-"+name);if(error)break;}}
  else if(op=="commit"){
   // Accept the current bindings by dropping undo history only. Entry graphs,
   // selected versions and their code leases remain owned independently.
   if(!pending.empty())error=-EOWNERDEAD;else history.clear();
  }
  else if(op=="retire")error=retire(command,outcomes,retired,detached);
  else if(op=="rollback"){
   bool failed=!pending.empty();if(!failed){if(history.empty())error=-ENOENT;else pending=history.back();}
   if(!error){error=recover();if(!error&&!failed)history.pop_back();}
  }else if(op=="link"||op=="unlink"||op=="link_all"){
   if(!pending.empty())error=-EOWNERDEAD;
   else{
    RtCommandCatalog offered(command,catalog);if(offered.error)error=offered.error;if(op=="unlink"&&command.get("catalog"))error=-EINVAL;
    auto *resident=command.getObject("candidates");
    if(command.get("candidates")&&(!resident||op!="link"||command.get("catalog")))error=-EINVAL;
    std::vector<std::string> names;
    if(op=="link_all"){for(auto &v:*offered.rows)if(auto *r=v.getAsObject())if(auto name=r->getString("function"))names.push_back(name->str());}
    else if(auto *list=command.getArray("functions")){for(auto &v:*list){auto name=v.getAsString();if(!name){error=-EINVAL;break;}names.push_back(name->str());}}else error=-EINVAL;
    bool require_all=false;if(!error)error=rt_complete_selection(command,op,require_all);
    std::vector<Outcome> results;std::vector<Change> changes;std::set<std::string> seen;
    if(!error)for(auto &name:names){
     if(!seen.insert(name).second){results.push_back({name,"duplicate_request","selection",0});continue;}
     auto found=members.find(name);Outcome result{name,"ready","resident",0};
     if(op!="unlink"){
      if(resident){
       auto version=resident->getInteger(name);
       if(found==members.end()||!version||*version<=0||uint64_t(*version)>found->second->versions.size()||found->second->versions[*version-1].program.fd<0)
        result={name,"invalid_resident_candidate","selection",-EINVAL};
       else result.version=unsigned(*version);
      }else result=prepare(name,*offered.rows,offered.supplied());
     }
     else if(found==members.end())result=btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC)<=0?Outcome{name,"missing_native_entry","native_entry",-ENOENT}:Outcome{name,"not_owned","selection",0};
     found=members.find(name);
     if(result.result)refused=true;
     else if(found!=members.end()){
      unsigned to=op=="unlink"?0:result.version;auto &m=*found->second;
      if(m.selected==to)result.reason=to?"already_linked":"already_native";else changes.push_back({name,m.selected,to});
     }results.push_back(result);
    }
    // A complete component must not become a partial selection. Cold
    // preparation may retain candidates; no entry is switched on refusal.
    if(!error&&require_all&&refused){
     error=-ECANCELED;
     for(auto &r:results)if(!r.result&&r.reason=="ready"){
      r.result=-ECANCELED;r.reason="component_incomplete";
     }
    }
    if(!error)for(auto &c:changes){pending.push_back(c);error=change(*members.at(c.name),c.after,op+"-"+c.name);
     if(error){for(auto &r:results)if(r.name==c.name){r.result=error;r.reason="runtime_refusal";r.stage="switch";}recovery=recover();break;}}
    if(!error){if(!changes.empty())history.push_back(changes);pending.clear();}
    for(auto &r:results){auto c=std::find_if(changes.begin(),changes.end(),[&](auto &c){return c.name==r.name;});bool applied=!error&&r.reason!="duplicate_request"&&c!=changes.end();
     if(r.reason=="ready")r.reason=error?"rolled_back":applied?(op=="unlink"?"unlinked":c->before?"replaced":"linked"):"unchanged";
     llvm::json::Object outcome{{"function",r.name},{"reason",r.reason},{"stage",r.stage},{"errno",r.result},{"candidate",r.version},{"applied",applied}};
     if(!r.preparation_reason.empty())outcome["preparation_reason"]=r.preparation_reason;
     if(!r.preparation_stage.empty())outcome["preparation_stage"]=r.preparation_stage;
     outcomes.push_back(std::move(outcome));}
   }
  }else error=-EINVAL;
  if(error&&outcomes.empty()&&command.get("catalog")&&(op=="link"||op=="link_all"))outcomes=rt_catalog_request_refusals(command,error);
  llvm::json::Array counts;
  if(!error&&op=="status"&&command.get("counts")){
   auto enabled=command.getBoolean("counts");
   if(!enabled)error=-EINVAL;else if(*enabled)error=observer.counts_snapshot(counts);
  }
  auto result=llvm::json::Object{{"op",op},{"errno",error},{"recovery_errno",recovery},{"partial",refused&&!error},{"recovery_pending",!pending.empty()},{"history_depth",int64_t(history.size())},{"recovery_function",pending.empty()?"":pending.back().name},
   {"reason",error?(error==-EOWNERDEAD?"recovery_required":op=="rollback"&&error==-ENOENT?"no_transaction":"runtime_refusal"):refused?"partial":"complete"},
   {"active",active()},{"bindings",bindings()},{"functions",std::move(outcomes)}};
  if(!error&&op=="status"&&command.getBoolean("counts").value_or(false))result["counts"]=std::move(counts);
  if(!error&&op=="status"&&command.getBoolean("lifetimes").value_or(false)){unsigned polls=0;result["programs"]=lifetimes(wait_ms,polls,limited?&wait_for:nullptr);result["lifetime_polls"]=int64_t(polls);}
  if(op=="retire"){result["retired"]=std::move(retired);result["detached_observers"]=int64_t(detached);}
  return result;
 }
 int finish(){int rc=pending.empty()?0:recover();
  for(auto &[name,m]:members){int error=change(*m,0,"shutdown-"+name);if(error&&!rc)rc=error;
   for(auto &j:m->journals){j->request.operation=3;error=request(j->manager,j->request,journal,"close-"+name);if(error&&!rc)rc=error;close(j->manager);}
   for(auto &v:m->versions)close(v.program);
  }if(observing)observer.finish();return rc;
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
