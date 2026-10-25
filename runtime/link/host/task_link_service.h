/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TASK_LINK_SERVICE_H
#define RT_TASK_LINK_SERVICE_H
#include "../../../experiments/rt-live/task_view_trial.h"
#include "command_catalog.h"
#include "complete_selection.h"
#include "selection_transport.h"
#include "../include/task_select_timing.h"
class RtTaskLinkService {
 using Selection=std::map<std::string,size_t>;
 struct Saved {int descriptor;Selection bindings;};
 const llvm::json::Array &catalog;btf *native;Loaded manager;std::string output,manager_path;
 std::vector<RtFunctionCandidate> candidates;Selection selected;
 std::vector<unsigned> program_ids;
 rt_task_view_owner owner=RT_TASK_VIEW_OWNER_INITIALIZER;RtLinkWorkload workload;
 std::vector<Saved> history;RtObserver observer;bool observing=false;unsigned serial=0;
 std::ofstream journal,selection_times;
 const bool revocable = getenv("RT_TASK_REVOCABLE") && std::string(getenv("RT_TASK_REVOCABLE"))=="1";
 unsigned version(size_t position)const{
  unsigned value=0;for(size_t i=0;i<=position;++i)
   value+=candidates[i].native_id==candidates[position].native_id;
  return value;
 }
 template<class Call>int timed_selection(bpf_object *control,const char *kind,Call call){
  int map=bpf_object__find_map_fd_by_name(control,"task_sel_times");unsigned key=0;
  rt_task_select_timing before{},after{};
  bool read_before=map>=0&&!bpf_map_lookup_elem(map,&key,&before);
  int rc=call();
  if(map>=0){
   bool observed=read_before&&!bpf_map_lookup_elem(map,&key,&after)&&after.sequence==before.sequence+1;
   selection_times<<kind<<','<<observed<<','<<rc<<','<<after.sequence<<','<<after.descriptor<<','<<after.result<<','
    <<after.begin_ns<<','<<after.end_ns<<','<<after.clock_begin_ns<<','<<after.clock_end_ns<<",CLOCK_MONOTONIC\n";selection_times.flush();
  }
  return rc;
 }
 // The BTF FUNC was already found before cold preparation. ENOENT here
 // means this task routing substrate has no usable entry (for example a
 // non-syscall), not that the function's native body is absent.
 static const char *reason(int rc){return rc==-ENOENT?"task_entry_unavailable":rc==-EPROTOTYPE||rc==-EINVAL||rc==-ENOTUNIQ?"entry_check":rc==-EOPNOTSUPP?"execution_context":"runtime_refusal";}
 int request_view(rt_task_request &r,const std::string &label){int rc=rt_task_view_request(manager.object,&r);journal<<label<<','<<rc<<','<<owner.active<<','<<owner.current<<','<<selected.size()<<'\n';journal.flush();return rc;}
 llvm::json::Object prepare(const std::string &name,const llvm::json::Array &offers,bool refresh,size_t &position){
  auto found=selected.find(name);
  if(!refresh&&found!=selected.end()){position=found->second;return llvm::json::Object{{"function",name},{"reason","ready"},{"stage","resident"},{"errno",0},{"applied",false}};}
  int nid=btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC);
  auto refused=[&](const char *kind,const char *stage,int rc){return llvm::json::Object{{"function",name},{"reason",kind},{"stage",stage},{"errno",rc},{"applied",false}};};
  if(nid<=0)return refused("missing_native_entry","native_entry",-ENOENT);
  const llvm::json::Object *row=nullptr;for(auto &v:offers)if(auto *r=v.getAsObject())if(r->getString("function")==name){if(row)return refused("ambiguous_candidate","catalog",-EEXIST);row=r;}
  if(!row||row->getString("status")!="emitted"){
   auto result=refused("not_verified_current_image","catalog",-ENOENT);
   rt_catalog_preparation_details(result,row);return result;
  }
  auto candidate=rt_function_candidate(*row,native,LoadContext::syscall,output+"/candidate"+std::to_string(++serial));
  if(candidate.result){int rc=candidate.result;bool failed=candidate.program.rc;close(candidate.program);return refused(failed?rt_candidate_load_reason(rc):"entry_check","program_load",rc);}
  rt_task_request r{};r.operation=revocable?4:1;r.count=1;r.generation=serial;r.sources[0]={unsigned(candidate.program.fd),unsigned(candidate.native_id),unsigned(candidate.compiled_id)};
  int fd=request_view(r,"prepare-"+name);if(fd<0){close(candidate.program);return refused(reason(fd),"cold_link",fd);}::close(fd);
  position=candidates.size();candidates.push_back(candidate);
  bpf_prog_info info{};unsigned bytes=sizeof(info);
  program_ids.push_back(bpf_obj_get_info_by_fd(candidate.program.fd,&info,&bytes)?0:info.id);
  if(observing)observer.attach(candidate.program.fd,name,version(position));
  return llvm::json::Object{{"function",name},{"reason","ready"},{"stage","current_image_verified"},{"errno",0},{"applied",false}};
 }
 int publish(const Selection &next,bpf_object *control){
  if(next.size()>RT_TASK_EXPORTS)return -E2BIG;
  rt_task_request r{};r.operation=revocable?4:1;r.count=next.size();r.generation=++serial;unsigned slot=0;
  for(auto &[name,index]:next){auto &c=candidates.at(index);r.sources[slot++]={unsigned(c.program.fd),unsigned(c.native_id),unsigned(c.compiled_id)};}
  int fd=next.empty()?-1:request_view(r,"compose");if(!next.empty()&&fd<0)return fd;
  // Arm the existing caller-owned journal before selection; a lost reply keeps
  // both code leases and blocks further work until explicit recovery.
  int rc=timed_selection(control,next.empty()?"restore":"select",[&]{return rt_task_view_owner_choose(&owner,control,fd);});if(fd>=0)::close(fd);
  journal<<"select,"<<rc<<','<<owner.active<<','<<owner.current<<','<<next.size()<<'\n';journal.flush();return rc;
 }
 std::string candidate_name(size_t index)const{
  auto *type=btf__type_by_id(native,candidates[index].native_id);
  return btf__name_by_offset(native,type->name_off);
 }
 bool protected_candidate(size_t index)const{
  for(auto &[name,value]:selected)if(value==index)return true;
  for(auto &saved:history)for(auto &[name,value]:saved.bindings)if(value==index)return true;
  return false;
 }
 int retire(const llvm::json::Object &command,llvm::json::Array &outcomes,
   llvm::json::Array &retired,unsigned &detached){
  if(owner.active)return -EOWNERDEAD;
  auto *list=command.getArray("functions");if(!list)return -EINVAL;
  bool keep=false;
  if(command.get("keep_observer")){auto value=command.getBoolean("keep_observer");if(!value)return -EINVAL;keep=*value;}
  std::set<std::string> names;
  for(auto &value:*list){auto name=value.getAsString();if(!name)return -EINVAL;names.insert(name->str());}
  auto *choices=command.getObject("candidates");
  if(command.get("candidates")&&(!choices||choices->size()!=names.size()))return -EINVAL;
  // Reuse link's stable resident handles. Restricting retirement to one
  // generation must never turn a malformed selector into "all generations".
  if(choices)for(auto &name:names)if(!choices->getInteger(name))return -EINVAL;
  std::map<std::string,std::vector<size_t>> targets;
  bool refused=false;
  for(auto &name:names){
   int error=btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC)>0?0:-ENOENT;
   if(!error&&choices){
    auto index=*choices->getInteger(name);
    if(index<0||uint64_t(index)>=candidates.size()||candidate_name(index)!=name)error=-EINVAL;
    else targets[name].push_back(index);
   }else if(!choices)for(size_t i=0;i<candidates.size();++i)if(candidate_name(i)==name)targets[name].push_back(i);
   for(auto index:targets[name])if(protected_candidate(index))error=-EBUSY;
   outcomes.push_back(llvm::json::Object{{"function",name},{"errno",error},{"reason",error==-EBUSY?"candidate_in_use":error==-EINVAL?"invalid_resident_candidate":error?"missing_native_entry":"ready"},{"stage","retirement"},{"applied",false}});
   refused|=bool(error);
  }
  // Closing a candidate is irreversible for this resident handle. Check the
  // entire request before dropping any FD or removable observer reference.
  if(refused){
   for(auto &row:outcomes)if(auto *item=row.getAsObject())if(item->getInteger("errno")==0){(*item)["errno"]=-ECANCELED;(*item)["reason"]="component_incomplete";}
   return -ECANCELED;
  }
  for(auto &name:names){
   bool changed=false;
   for(auto i:targets[name]){
    if(!keep)detached+=observer.detach(name,version(i));
    if(candidates[i].program.fd<0)continue;
    close(candidates[i].program);changed=true;
    retired.push_back(llvm::json::Object{{"function",name},{"candidate",int64_t(i)},{"version",int64_t(version(i))},{"program_id",int64_t(program_ids[i])}});
   }
   for(auto &row:outcomes)if(auto *item=row.getAsObject())if(item->getString("function")==name){(*item)["applied"]=changed;(*item)["reason"]=changed?"retired":"already_retired";}
  }
  return 0;
 }
 // Live tasks may retain other retired candidates. Only the requested IDs
 // control the diagnostic wait; every program still appears in the response.
 llvm::json::Array lifetimes(unsigned wait_ms,unsigned &polls,const std::set<size_t> *wait_for)const{
  auto now=[](){timespec t{};clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;};
  auto deadline=now()+uint64_t(wait_ms)*1000000;
  for(;;){
   llvm::json::Array rows;bool pending=false;++polls;
   for(size_t i=0;i<candidates.size();++i){
    int fd=program_ids[i]?bpf_prog_get_fd_by_id(program_ids[i]):-1;
    int error=program_ids[i]?(fd<0?-errno:0):-ENODATA;if(fd>=0)::close(fd);
    bool resident=candidates[i].program.fd>=0;
    pending|=!resident&&!error&&(!wait_for||wait_for->count(i));
    rows.push_back(llvm::json::Object{{"function",candidate_name(i)},{"candidate",int64_t(i)},{"version",int64_t(version(i))},{"program_id",int64_t(program_ids[i])},{"resident",resident},{"lookup_errno",error}});
   }
   // Diagnostic readback only: never force a lease drop or call this a drain.
   // A timeout returns the still-present IDs, not a release acknowledgement.
   if(!pending||!wait_ms||now()>=deadline)return rows;
   usleep(10000);
  }
 }
public:
 RtTaskLinkService(const llvm::json::Array &rows,btf *types,const char *path,const char *directory):catalog(rows),native(types),output(directory),manager_path(path),journal(output+"/task-journal.csv"),selection_times(output+"/selection-kernel-times.csv"){
  selection_times<<"operation,observed,control_result,sequence,descriptor,kernel_result,begin_ns,end_ns,clock_begin_ns,clock_end_ns,clock\n";
  journal<<"step,result,pending,descriptor,exports\n";manager=load(path,nullptr,nullptr,output+"/task-manager");
 }
 int initialize(){return manager.rc?manager.rc:rt_task_view_owner_init(&owner,manager.object);}
 bool observe(){auto *p=getenv("RT_LINK_COUNT_PLAN"),*o=getenv("RT_LINK_COUNT_OBJECT");if(!p&&!o)return true;if(!p||!o)return false;std::ofstream(output+"/sample-attachments.csv")<<"function,version,slot,rc\n";observing=observer.open(p,o,true,output);return observing;}
 llvm::json::Object execute(const llvm::json::Object &command){
  std::string op=command.getString("op").value_or("").str();int error=0;bool partial=false;llvm::json::Array outcomes,retired;unsigned detached=0;
  // Status options are refused before publication, view handoff or workload
  // execution. A diagnostic error must never conceal a completed mutation.
  if(op!="status"&&(command.get("lifetimes")||command.get("lifetime_wait_ms")||command.get("lifetime_candidates"))){
   llvm::json::Array active,bindings;for(auto &[name,index]:selected){active.push_back(name);bindings.push_back(llvm::json::Object{{"function",name},{"candidate",int64_t(index)},{"version",int64_t(version(index))}});}
   return llvm::json::Object{{"op",op},{"scope","task"},{"errno",-EINVAL},{"reason","runtime_refusal"},
    {"recovery_pending",bool(owner.active)},{"selection_known",!owner.active},{"recovered_pending",false},{"history_depth",int64_t(history.size())},{"partial",false},
    {"active",std::move(active)},{"bindings",std::move(bindings)},{"functions",llvm::json::Array{}}};
  }
  if(op=="join")return workload.join();
  if(op=="job_status")return workload.status();
  if(op=="offer_view"){
   if(owner.active)return llvm::json::Object{{"op",op},{"errno",-EOWNERDEAD},{"reason","recovery_required"}};
   auto position=command.getInteger("history");
   if(!position||*position<0||uint64_t(*position)>history.size())return llvm::json::Object{{"op",op},{"errno",-EINVAL}};
   bool current=uint64_t(*position)==history.size();
   auto result=workload.offer_view(current?owner.current:history[*position].descriptor);
   if(result.getBoolean("acknowledged").value_or(false)){
    auto &bindings=current?selected:history[*position].bindings;llvm::json::Array exports;
    for(auto &[name,index]:bindings)exports.push_back(llvm::json::Object{{"function",name},{"candidate",int64_t(index)},{"version",int64_t(version(index))}});
    result["offered_view"]=llvm::json::Object{{"history",*position},{"bindings",std::move(exports)}};
   }
   return result;
  }
  if((op=="exec"||op=="spawn")&&command.get("rollback_on_failure")&&(op!="exec"||!command.getBoolean("rollback_on_failure")))
   return llvm::json::Object{{"op",op},{"errno",-EINVAL},{"reason","rollback_requires_synchronous_exec"}};
  if(op=="exec"||op=="spawn"){
   if(owner.active)return llvm::json::Object{{"op",op},{"errno",-EOWNERDEAD},{"reason","recovery_required"},{"recovery_pending",true},{"selection_known",false}};
   std::vector<int> descriptors;llvm::json::Array inherited;
   if(command.get("inherit_views")){
    auto *positions=command.getArray("inherit_views");
    if(!positions||positions->empty())return llvm::json::Object{{"op",op},{"errno",-EINVAL}};
    for(auto &value:*positions){
     auto position=value.getAsInteger();
     if(!position||*position<0||uint64_t(*position)>history.size())
      return llvm::json::Object{{"op",op},{"errno",-EINVAL}};
     bool current=uint64_t(*position)==history.size();
     auto &bindings=current?selected:history[*position].bindings;
     descriptors.push_back(current?owner.current:history[*position].descriptor);
     llvm::json::Array exports;
     for(auto &[name,index]:bindings)exports.push_back(llvm::json::Object{{"function",name},{"candidate",int64_t(index)},{"version",int64_t(version(index))}});
     inherited.push_back(llvm::json::Object{{"history",*position},{"bindings",std::move(exports)}});
    }
   }
   auto result=workload.start(command,output,op=="spawn",command.get("inherit_views")?&descriptors:nullptr);
   if(result.get("pid")&&!descriptors.empty())result["inherited_views"]=std::move(inherited);
   // The workload owns all descendants until drain. Only then restore the
   // preceding immutable view at the existing native bpf selection boundary.
   // A failed restoration remains an ordinary pending journal, never success.
   if(command.getBoolean("rollback_on_failure").value_or(false)&&result.getInteger("errno").value_or(0)){
    if(result.get("pid")&&!result.getBoolean("children_drained").value_or(false))
     result["failure_rollback"]=llvm::json::Object{{"op","rollback"},{"errno",-EBUSY},{"reason","workload_not_drained"}};
    else{
     llvm::json::Object rollback{{"op","rollback"}};
     // Reuse the ordinary cold transport control for restoration diagnostics.
     // Its real permission failure must retain the pending owner and both leases.
     if(auto mode=command.getString("selection_transport"))rollback["selection_transport"]=mode->str();
     else if(command.get("selection_transport"))rollback["selection_transport"]=false;
     result["failure_rollback"]=execute(rollback);
    }
   }
   return result;
  }
  bool recovering=op=="rollback"&&owner.active;
  RtSelectionTransport transport(command,manager_path.c_str(),manager,output+"/transport"+std::to_string(++serial));
  error=transport.error;
  if(error){}
  else if(op=="rollback"){
   if(owner.active)error=timed_selection(transport.control,"recover",[&]{return rt_task_view_trial_finish(&owner,transport.control,0);});
   else if(history.empty())error=-ENOENT;
   else{auto &saved=history.back();error=timed_selection(transport.control,"resident_select",[&]{return rt_task_view_owner_choose(&owner,transport.control,saved.descriptor);});if(!error){selected=saved.bindings;if(saved.descriptor>=0)::close(saved.descriptor);history.pop_back();}}
  }else if(op=="commit"){
   if(owner.active)error=-EOWNERDEAD;
   else{
    // Acceptance drops this controller's undo capabilities only. The current
    // selection, exported views and running tasks keep independent leases.
    for(auto &saved:history)if(saved.descriptor>=0)::close(saved.descriptor);
    history.clear();
   }
  }else if(op=="status"){}
  else if(op=="retire")error=retire(command,outcomes,retired,detached);
  else if(op=="link"||op=="unlink"||op=="link_all"){
   if(owner.active)error=-EOWNERDEAD;
   else{
    RtCommandCatalog offered(command,catalog);
    if(offered.error)error=offered.error;
    if(op=="unlink"&&command.get("catalog"))error=-EINVAL;
    auto *resident=command.getObject("candidates");
    if(command.get("candidates")&&(!resident||op!="link"||command.get("catalog")))error=-EINVAL;
    std::vector<std::string> names;std::set<std::string> seen;
    if(op=="link_all"){for(auto &v:*offered.rows)if(auto *r=v.getAsObject())if(auto n=r->getString("function"))names.push_back(n->str());}
    else if(auto *list=command.getArray("functions")){for(auto &v:*list){auto n=v.getAsString();if(!n){error=-EINVAL;break;}names.push_back(n->str());}}else error=-EINVAL;
    bool require_all=false;if(!error)error=rt_complete_selection(command,op,require_all);
    auto next=selected;
    if(!error)for(auto &name:names){
     if(!seen.insert(name).second){outcomes.push_back(llvm::json::Object{{"function",name},{"reason","duplicate_request"},{"stage","selection"},{"errno",0},{"applied",false}});continue;}
     if(op=="unlink"){
      if(btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC)<=0){partial=true;outcomes.push_back(llvm::json::Object{{"function",name},{"reason","missing_native_entry"},{"stage","native_entry"},{"errno",-ENOENT},{"applied",false}});continue;}
      bool changed=next.erase(name);outcomes.push_back(llvm::json::Object{{"function",name},{"reason",changed?"unlinked":"not_owned"},{"stage","selection"},{"errno",0},{"applied",bool(changed)}});}
     else{
      size_t position=0;llvm::json::Object r;
      if(resident){
       auto index=resident->getInteger(name);
       if(!index||*index<0||uint64_t(*index)>=candidates.size()||candidates[*index].program.fd<0||candidates[*index].native_id!=btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC))
        r=llvm::json::Object{{"function",name},{"reason","invalid_resident_candidate"},{"stage","selection"},{"errno",-EINVAL},{"applied",false}};
       else{position=*index;r=llvm::json::Object{{"function",name},{"reason","ready"},{"stage","resident"},{"errno",0},{"applied",false}};}
      }else r=prepare(name,*offered.rows,offered.supplied(),position);
      if(r.getInteger("errno").value_or(-EINVAL)){partial=true;}else{auto previous=next.find(name);bool changed=previous==next.end()||previous->second!=position;bool replaced=previous!=next.end()&&changed;next[name]=position;r["reason"]=replaced?"replaced":changed?"linked":"already_linked";r["candidate"]=int64_t(position);r["applied"]=changed;}outcomes.push_back(std::move(r));}
    }
    if(!error&&require_all&&partial){
     error=-ECANCELED;
     for(auto &v:outcomes)if(auto *r=v.getAsObject())if(r->getBoolean("applied").value_or(false)){
      (*r)["applied"]=false;(*r)["reason"]="component_incomplete";
      (*r)["errno"]=-ECANCELED;
     }
    }
    if(!error&&next!=selected){
     int previous=owner.current<0?-1:fcntl(owner.current,F_DUPFD_CLOEXEC,0);
     if(owner.current>=0&&previous<0)error=-errno;
     else{error=publish(next,transport.control);if(!error){history.push_back({previous,selected});selected=std::move(next);}else if(previous>=0)::close(previous);}
    }
    if(error)for(auto &v:outcomes)if(auto *r=v.getAsObject()){if(r->getBoolean("applied").value_or(false)){(*r)["applied"]=false;(*r)["reason"]=reason(error);(*r)["errno"]=error;(*r)["stage"]="publication";}}
   }
  }else error=-EINVAL;
  if(error&&outcomes.empty()&&command.get("catalog")&&(op=="link"||op=="link_all"))outcomes=rt_catalog_request_refusals(command,error);
  llvm::json::Array counts;
  if(!error&&op=="status"&&command.get("counts")){
   auto enabled=command.getBoolean("counts");
   if(!enabled)error=-EINVAL;else if(*enabled)error=observer.counts_snapshot(counts);
  }
  llvm::json::Array active,bindings;for(auto &[name,index]:selected){active.push_back(name);bindings.push_back(llvm::json::Object{{"function",name},{"candidate",int64_t(index)},{"version",int64_t(version(index))}});}
  if(!error&&op=="status"&&command.get("lifetimes")&&!command.getBoolean("lifetimes"))error=-EINVAL;
  unsigned wait_ms=0;std::set<size_t> wait_for;bool limited=command.get("lifetime_candidates");
  if(!error&&limited){
   auto *list=command.getArray("lifetime_candidates");
   if(op!="status"||!command.getBoolean("lifetimes").value_or(false)||!list)error=-EINVAL;
   else for(auto &item:*list){auto index=item.getAsInteger();
    if(!index||*index<0||uint64_t(*index)>=candidates.size()){error=-EINVAL;break;}
    wait_for.insert(size_t(*index));
   }
  }
  if(!error&&op=="status"&&command.get("lifetime_wait_ms")){
   auto value=command.getInteger("lifetime_wait_ms");
   if(!command.getBoolean("lifetimes").value_or(false)||!value||*value<0||*value>5000)error=-EINVAL;
   else wait_ms=unsigned(*value);
  }
  auto result=llvm::json::Object{{"op",op},{"scope","task"},{"errno",error},{"reason",owner.active?"recovery_required":error?"runtime_refusal":partial?"partial":"complete"},
   {"recovery_pending",bool(owner.active)},{"selection_known",!owner.active},{"recovered_pending",recovering&&!error},{"history_depth",int64_t(history.size())},{"partial",partial&&!error},{"active",std::move(active)},{"bindings",std::move(bindings)},{"functions",std::move(outcomes)}};
  if(!error&&op=="status"&&command.getBoolean("counts").value_or(false))result["counts"]=std::move(counts);
  if(!error&&op=="status"&&command.getBoolean("lifetimes").value_or(false)){unsigned polls=0;result["programs"]=lifetimes(wait_ms,polls,limited?&wait_for:nullptr);result["lifetime_polls"]=int64_t(polls);}
  if(op=="retire"){result["retired"]=std::move(retired);result["detached_observers"]=int64_t(detached);}
  return result;
 }
 int finish(){int drained=workload.finish();int rc=owner.active?rt_task_view_trial_finish(&owner,manager.object,0):0;if(!rc)rc=rt_task_view_owner_close(&owner,manager.object);if(observing)observer.finish();for(auto &s:history)if(s.descriptor>=0)::close(s.descriptor);for(auto &c:candidates)close(c.program);close(manager);return rc?rc:drained;}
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
