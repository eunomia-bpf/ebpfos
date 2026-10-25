// SPDX-License-Identifier: GPL-2.0-only
// Cold on-demand symbol linking. Ordinary source calls execute no controller.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <fstream>
#include <vector>
#include <string>
#include <cstring>
#include <unistd.h>
#include <fcntl.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <signal.h>
#include <set>
#include <map>
#include <tuple>
#include <memory>
#include <cerrno>
#include <algorithm>
#include <climits>
#include <new>
#include "function_entries.h"
#include "ondemand_observe.h"
#include "workload_processes.h"
#include "../../tools/componentizer/idioms/field_authority.h"
struct Fields {const btf *types;ebpfos_field_authority *authority;};
static int fields(bpf_program *program,bpf_prog_load_opts *opts,long cookie){
 auto &f=*reinterpret_cast<Fields*>(cookie);
 if(bpf_program__type(program)==BPF_PROG_TYPE_TRACING)opts->prog_flags&=~BPF_F_SLEEPABLE;
 return ebpfos_field_authority_prepare(f.types,opts,f.authority);
}
struct Loaded {bpf_object *object=nullptr;int fd=-1,rc=-1;};
// The publication domain determines the verifier context. A syscall-context
// load never authorizes a native-entry binding; that service checks its own
// accepted program type and callable contract again before publication.
enum class LoadContext { native_entry, syscall };
static Loaded load_attempt(const char *path,const char *target,const char *table,
 std::vector<char> &log,unsigned level,LoadContext context,const char *request_map=nullptr,unsigned request_flags=0){
 Fields f{};Loaded out;int handler=-1;
 if(table){out.rc=ebpfos_field_authority_open(table,&f.authority);if(out.rc)return out;
  LIBBPF_OPTS(libbpf_prog_handler_opts,h,.cookie=reinterpret_cast<long>(&f),.prog_prepare_load_fn=fields);
  handler=libbpf_register_prog_handler("syscall",
   context==LoadContext::syscall?BPF_PROG_TYPE_SYSCALL:BPF_PROG_TYPE_TRACING,
   context==LoadContext::syscall?static_cast<bpf_attach_type>(0):BPF_TRACE_REPLACE,&h);
  if(handler<0){out.rc=handler;ebpfos_field_authority_close(f.authority);return out;}}
 // Leave BTF diagnostics to libbpf's own buffer. A truncated optional BTF
 // load can otherwise become an unrelated prepare-load EINVAL. The retry
 // below owns only program logs, whose actual load result it can inspect.
 LIBBPF_OPTS(bpf_object_open_opts,o);
 out.object=bpf_object__open_file(path,&o);out.rc=libbpf_get_error(out.object);
 if(!out.rc){f.types=bpf_object__btf(out.object);bpf_program *p;bpf_map *m;
  bpf_object__for_each_map(m,out.object)if(bpf_map__is_internal(m))bpf_map__set_map_flags(m,bpf_map__map_flags(m)&~BPF_F_MMAPABLE);
  if(request_map){
   m=bpf_object__find_map_by_name(out.object,request_map);
   out.rc=m?bpf_map__set_map_flags(m,bpf_map__map_flags(m)|request_flags):-ENOENT;
   if(out.rc){if(handler>=0)libbpf_unregister_prog_handler(handler);ebpfos_field_authority_close(f.authority);return out;}
  }
  bpf_object__for_each_program(p,out.object){
   out.rc=bpf_program__set_log_buf(p,log.data(),log.size());if(out.rc)break;
   out.rc=bpf_program__set_log_level(p,level);if(out.rc)break;
   if(target&&context==LoadContext::native_entry)out.rc=bpf_program__set_attach_target(p,0,target);
   else out.rc=bpf_program__set_flags(p,BPF_F_SLEEPABLE);if(out.rc)break;
  }
  if(!out.rc)out.rc=bpf_object__load(out.object);
  if(!out.rc)out.fd=bpf_program__fd(bpf_object__next_program(out.object,nullptr));
 }
 if(handler>=0)libbpf_unregister_prog_handler(handler);ebpfos_field_authority_close(f.authority);return out;
}
static void close(Loaded &p){if(p.object&&!libbpf_get_error(p.object))bpf_object__close(p.object);else if(p.fd>=0)::close(p.fd);p={};}
static bool retain_program(Loaded &p){
 if(p.fd<0||!p.object)return true;
 // The loaded kernel program owns its BTF/maps and subprograms. Cold ELF/BTF
 // lookup is complete; retain only the program descriptor through rollback.
 int fd=fcntl(p.fd,F_DUPFD_CLOEXEC,0);if(fd<0)return false;
 bpf_object__close(p.object);p.object=nullptr;p.fd=fd;return true;
}
static Loaded load(const char *path,const char *target,const char *table,
 const std::string &prefix,size_t log_bytes=16<<20,LoadContext context=LoadContext::native_entry,
 const char *request_map=nullptr,unsigned request_flags=0){
 // Successful large cohorts need concise stock logs; rejection diagnostics
 // retain their actual checked path without serializing every accepted state.
 unsigned level=1,attempt=0;std::ofstream attempts(prefix+".load-attempts.csv");
 attempts<<"attempt,log_level,log_capacity,log_bytes,load_rc,program_fd,retry\n";
 for(;;){
  std::vector<char> log;
  try{log.resize(log_bytes);}catch(const std::bad_alloc &){Loaded out;out.rc=-ENOMEM;return out;}
  // A retry reopens both the object and its authority binding. Never reuse
  // partial maps/programs from a failed load or change verifier semantics.
  Loaded out=load_attempt(path,target,table,log,level,context,request_map,request_flags);
  size_t bytes=log.empty()?0:strnlen(log.data(),log.size());
  // Stock verification can rewind the log after a checked subprogram. Its
  // final text may be shorter than the earlier high-water mark that caused
  // ENOSPC. BTF/map failures leave this program-only buffer empty.
  bool log_shortage=out.rc==-ENOSPC && bytes!=0;
  // Verbose state dumps can exhaust the user buffer even when verification
  // finishes. Preserve that failure, then request the stock level-1 log.
  // If that too fills, grow only the diagnostic buffer up to the syscall's
  // own size limit. No proof budget, program bytes or admission check changes.
  size_t maximum=UINT_MAX>>2;
  bool retry=log_shortage && (level==2 || log.size()<maximum);
  {std::ofstream output(prefix+".verifier",std::ios::binary);
   output.write(log.data(),bytes);}
  if(retry && rename((prefix+".verifier").c_str(),
      (prefix+".attempt"+std::to_string(attempt)+".verifier").c_str()))retry=false;
  attempts<<attempt<<','<<level<<','<<log.size()<<','<<bytes<<','<<out.rc<<','<<out.fd<<','<<retry<<'\n';attempts.flush();
  if(!retry)return out;
  close(out);++attempt;
  if(level==2)level=1;else log_bytes=std::min(log_bytes*2,maximum);
 }
}
static int request(Loaded &manager,rt_entry_request &r,std::ofstream &journal,const std::string &step){
 unsigned key=0;int map=bpf_object__find_map_fd_by_name(manager.object,"requests");
 if(bpf_map_update_elem(map,&key,&r,BPF_ANY))return -1;
 LIBBPF_OPTS(bpf_test_run_opts,o);int rc=bpf_prog_test_run_opts(manager.fd,&o);
 if(!rc)rc=bpf_map_lookup_elem(map,&key,&r);
 journal<<step<<','<<rc<<','<<r.result<<','<<r.state<<','<<r.descriptor<<','<<r.recovery<<'\n';journal.flush();return rc?rc:r.result;
}
static unsigned long long target(Loaded &p,unsigned id,const std::string &prefix){
 bpf_prog_info counts{};unsigned size=sizeof(counts);if(bpf_obj_get_info_by_fd(p.fd,&counts,&size))return 0;
 std::vector<bpf_func_info> functions(counts.nr_func_info);std::vector<__u64> addresses(counts.nr_jited_ksyms);std::vector<__u32> lengths(counts.nr_jited_func_lens);std::vector<char> jit(counts.jited_prog_len);
 bpf_prog_info info{};info.nr_func_info=functions.size();info.func_info_rec_size=sizeof(bpf_func_info);info.func_info=(__u64)functions.data();info.nr_jited_ksyms=addresses.size();info.jited_ksyms=(__u64)addresses.data();info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(__u64)lengths.data();info.jited_prog_len=jit.size();info.jited_prog_insns=(__u64)jit.data();size=sizeof(info);
 if(bpf_obj_get_info_by_fd(p.fd,&info,&size))return 0;
 std::ofstream(prefix+".jit",std::ios::binary).write(jit.data(),jit.size());
 std::ofstream symbols(prefix+".exports.csv");symbols<<"function,btf_id,address,jit_offset,jit_bytes\n";unsigned offset=0;unsigned long long selected=0;
 for(unsigned i=0;i<functions.size()&&i<addresses.size()&&i<lengths.size();++i){
  auto *type=btf__type_by_id(bpf_object__btf(p.object),functions[i].type_id);
  if(type)symbols<<btf__name_by_offset(bpf_object__btf(p.object),type->name_off)<<','<<functions[i].type_id<<','<<addresses[i]<<','<<offset<<','<<lengths[i]<<'\n';
  if(functions[i].type_id==id)selected=addresses[i];offset+=lengths[i];
 }return selected;
}
struct Binding {unsigned fd=0,id=0;unsigned long long target=0;std::string object,table,dump;};
struct Candidate {std::string name,module;Loaded first,second;ebpfos_function_entry entry;unsigned long long ip,first_target,second_target,before[2];Binding bindings[2];unsigned wave=0;bool linked=false,retained_first=false,retained_second=false;};
static bool code(Loaded &manager,rt_entry_request &r,std::ofstream &journal,
 std::ofstream &patches,Candidate &c,int version,const std::string &phase){
 r.operation=5;r.probe_address=c.ip;int rc=request(manager,r,journal,phase+"-"+c.name);
 if(rc||r.probe_result)return false;
 unsigned long long words[]={r.probe_first,r.probe_second};bool match;
 auto *bytes=reinterpret_cast<unsigned char*>(words);int displacement;memcpy(&displacement,bytes+1,4);
 auto expected=version==1?c.first_target:version==2?c.second_target:0;
 if(!version)match=!memcmp(words,c.before,sizeof(words));
 else match=bytes[0]==0xe9 && c.ip+5+(long long)displacement==expected;
 patches<<phase<<','<<c.module<<','<<c.name<<','<<version<<','<<c.ip<<','<<words[0]<<','<<words[1]<<','<<expected<<','<<match<<','<<(version?c.bindings[version-1].dump:"")<<'\n';patches.flush();return match;
}
struct Wave {Loaded manager;rt_entry_request request{};std::vector<size_t> members;unsigned version=0;bool rebound=false;};
static bool exists(const std::string &path){return !path.empty()&&!access(path.c_str(),F_OK);}
static void marker(const char *path,unsigned value){
 std::string temporary=std::string(path)+".tmp";{std::ofstream out(temporary);out<<value<<'\n';}rename(temporary.c_str(),path);
}
#include "../../runtime/link/host/function_candidate.h"
#include "function_link_service.h"
#include "../../runtime/link/host/task_link_service.h"
int main(int argc,char **argv){
 if(argc>=5&&!strcmp(argv[3],"commands")){
  if(argc>6&&!strcmp(argv[6],"task"))return rt_task_link_service(argv[1],argv[2],argv[4],argv[5]);
  return rt_function_link_service(argv[1],argv[2],argv[4],argc>5?argv[5]:"/output");
 }
 if(argc<4)return 2;bool native=!strcmp(argv[3],"native"),failure=!strcmp(argv[3],"failure"),count_only=false;
 unsigned batch=RT_ENTRY_CAPACITY;std::string complete,sample_plan,sample_object;
 for(int i=4;i<argc;++i){std::string arg=argv[i];
  if(arg.rfind("--batch-size=",0)==0){char *end;auto value=strtoul(arg.c_str()+13,&end,10);if(*end||!value||value>RT_ENTRY_CAPACITY)return 2;batch=value;}
  else if(arg.rfind("--complete=",0)==0)complete=arg.substr(11);
  else if(arg.rfind("--sample-plan=",0)==0)sample_plan=arg.substr(14);
  else if(arg.rfind("--sample-observer=",0)==0)sample_object=arg.substr(18);
  else if(arg=="--count-only")count_only=true;else return 2;
 }
 // Loading independent objects needs descriptors only on this cold path.
 // PID1's inherited soft limit can be lower than the existing hard limit.
 struct rlimit limit{};if(getrlimit(RLIMIT_NOFILE,&limit))return 2;
 auto previous=limit.rlim_cur;
 // Userspace transport descriptors are independent of verifier budgets.
 auto needed=rlim_t(RT_ENTRY_CAPACITY)*8+1024;
 limit.rlim_max=std::max(limit.rlim_max,needed);limit.rlim_cur=limit.rlim_max;
 if(setrlimit(RLIMIT_NOFILE,&limit))return 2;
 std::ofstream("/output/fd-limits.csv")<<"soft_before,soft_after,hard\n"<<previous<<','<<limit.rlim_cur<<','<<limit.rlim_max<<'\n';
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 2;
 std::ofstream lifecycle("/output/workload-lifecycle.csv");lifecycle<<"event,pid,wait_status,error\n";
 auto process_record=[&](const char *event,pid_t pid,int status,int error){lifecycle<<event<<','<<pid<<','<<status<<','<<error<<'\n';lifecycle.flush();};
 int subreaper=rt_workload_subreaper();process_record("subreaper",getpid(),0,subreaper);
 if(subreaper)return 2;
 std::ofstream journal("/output/journal.csv");journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";
 std::ofstream outcomes("/output/functions.csv");outcomes<<"module,function,load_first,load_second,cold_link,eligible,linked,per_call_median_ns,per_call_tail_ns,retained_first,offered_cold_link,retained_second,first_only_cold_link,second_only_cold_link\n";
 std::ofstream versions("/output/versions.csv");versions<<"module,function,first_object,second_object,first_fields,second_fields,first_btf_id,second_btf_id,distinct_objects\n";
 std::ofstream patches("/output/entry-bytes.csv");patches<<"phase,module,function,version,trace_address,word0,word1,target,matched,dump_prefix\n";
 std::ofstream updates("/output/updates.csv");updates<<"attempt,wave,function,object,fields,load_rc,cold_rc,prepare_rc,switch_rc,from,to,applied,before_publish\n";
 std::ofstream progress("/output/progress.csv");progress<<"wave,new_functions,total_functions,active_waves\n";
 Loaded resolver;rt_entry_request probe{};std::vector<Candidate> ready;std::vector<std::unique_ptr<Wave>> waves;
 std::map<std::string,size_t> resident;std::set<std::tuple<std::string,std::string,std::string,std::string,std::string>> attempted;std::vector<size_t> pending;
 std::vector<Loaded> generations;
 struct Offer {size_t index;Binding binding;unsigned attempt;bool before_publish;};std::vector<Offer> offered;
 unsigned update_attempts=0,update_admitted=0,update_load_failures=0,update_cold_failures=0,updates_applied=0;
 unsigned admitted=0,load_failures=0,cold_failures=0,offered_cold_failures=0,duplicates=0;int errors=0;bool child_reaped=false;int status=0;
 unlink("/tmp/rt-stop");unlink("/tmp/rt-final-block");marker("/tmp/rt-active",0);
 RtObserver observer;if(!observer.open(sample_plan,sample_object,count_only))return 2;
 std::ofstream("/output/sample-attachments.csv")<<"function,version,slot,rc\n";
 if(native)observer.native();
 pid_t child=fork();if(child<0)return 2;
 if(!child){setpgid(0,0);execl("/bin/busybox","busybox","sh","-c",
  "i=0; while [ ! -e /tmp/rt-stop ]; do phase=$(cat /tmp/rt-active); echo RT_WORK_BLOCK_BEGIN $i $phase; /bin/busybox sh /workload; rc=$?; echo RT_WORK_BLOCK_END $i $phase $rc; [ $rc = 0 ] || exit $rc; [ $phase != 0 ] && echo $phase > /tmp/rt-final-block; i=$((i+1)); done > /output/workload.log 2>&1",(char*)nullptr);_exit(127);}
 setpgid(child,child);
 auto alive=[&](){if(child_reaped)return false;pid_t rc=waitpid(child,&status,WNOHANG);if(rc==child){child_reaped=true;return false;}if(rc<0&&errno!=EINTR){child_reaped=true;return false;}return true;};
 auto active_count=[&](){unsigned total=0;for(auto &w:waves)if(w->version)total+=w->members.size();return total;};
 auto inspect=[&](Wave &wave,const std::string &phase){for(auto index:wave.members)errors+=!code(wave.manager,wave.request,journal,patches,ready[index],wave.version,phase);};
 auto inspect_old=[&](const std::string &phase){for(auto &wave:waves)inspect(*wave,phase);};
 auto publish=[&](){
  if(pending.empty())return;
  unsigned ordinal=waves.size();std::string label="wave"+std::to_string(ordinal);auto wave=std::make_unique<Wave>();wave->members.swap(pending);
  wave->manager=load(argv[2],nullptr,nullptr,"/output/"+label+"-manager");if(wave->manager.fd<0){++errors;return;}
  auto &r=wave->request;r.count=wave->members.size();
  for(unsigned i=0;i<r.count;++i)r.entries[i]=ready[wave->members[i]].entry;
  unsigned saved=r.entries[r.count-1].compiled_function;r.entries[r.count-1].compiled_function=0;
  int bad=request(wave->manager,r,journal,label+"-invalid");if(bad>=0||r.state!=-1||r.descriptor>=0)++errors;
  // An invalid later wave must leave all earlier bindings unchanged.
  inspect_old(label+"-refusal-preserves-old");r.entries[r.count-1].compiled_function=saved;
  if(errors||request(wave->manager,r,journal,label+"-open")){++errors;close(wave->manager);return;}
  for(auto index:wave->members){auto &c=ready[index];r.operation=5;r.probe_address=c.ip;
   if(request(wave->manager,r,journal,label+"-native-"+c.name)||r.probe_result){++errors;continue;}
   c.before[0]=r.probe_first;c.before[1]=r.probe_second;
  }
  r.operation=1;r.from=0;r.to=1;
  int rc=errors?-1:rt_link_transition(wave->manager,r,0,1,journal,label+"-publish");
  if(rc){++errors;r.operation=4;request(wave->manager,r,journal,label+"-activation-rollback");}
  else{wave->version=1;inspect(*wave,label+"-first");for(auto index:wave->members){ready[index].linked=true;ready[index].wave=ordinal;}}
  waves.push_back(std::move(wave));inspect_old(label+"-all-active");
  progress<<ordinal<<','<<waves.back()->members.size()<<','<<active_count()<<','<<waves.size()<<'\n';progress.flush();
  marker("/output/rt-linked",active_count());
 };
 // Stage all accepted upgrades for each existing journal, then make one
 // ordinary direct-target switch. No resident is removed or reloaded just
 // because a later offered graph fails admission or callable checks.
 auto publish_updates=[&](){
  std::map<unsigned,std::vector<Offer *>> groups;
  for(auto &offer:offered)groups[ready[offer.index].wave].push_back(&offer);
  for(auto &[ordinal,changes]:groups){
   auto &wave=*waves[ordinal];auto &r=wave.request;unsigned from=wave.version,to=3-from;
   std::string label="wave"+std::to_string(ordinal)+"-arrival"+std::to_string(changes.front()->attempt);
   std::vector<Binding> next;
   for(auto index:wave.members){
    Binding binding=ready[index].bindings[from-1];
    for(auto *offer:changes)if(offer->index==index)binding=offer->binding;
    next.push_back(binding);
   }
   r.operation=6;r.from=from;r.count=next.size();
   for(unsigned i=0;i<r.count;++i)r.entries[i]={ready[wave.members[i]].entry.native_function,next[i].id,next[i].fd,next[i].fd};
   r.from=to;
   if(request(wave.manager,r,journal,label+"-stale")!=-ESTALE||r.state!=int(from))++errors;
   inspect_old(label+"-stale-preserves-active");r.operation=6;r.from=from;
   unsigned saved=r.entries[r.count-1].compiled_function;r.entries[r.count-1].compiled_function=0;
   int bad=request(wave.manager,r,journal,label+"-invalid");
   if(bad>=0||r.state!=int(from))++errors;
   inspect_old(label+"-refusal-preserves-active");r.entries[r.count-1].compiled_function=saved;
   r.operation=6;int prepared=errors?-1:request(wave.manager,r,journal,label+"-prepare");
   if(!prepared&&r.state!=int(from)){++errors;prepared=-1;}
   inspect_old(label+"-prepared-preserves-active");
   int switched=-1;
   if(!prepared&&!errors){
    wave.rebound=true;
    for(unsigned i=0;i<next.size();++i){auto &c=ready[wave.members[i]];c.bindings[to-1]=next[i];
     if(to==1)c.first_target=next[i].target;else c.second_target=next[i].target;
    }
    r.operation=1;r.from=from;r.to=to;switched=rt_link_transition(wave.manager,r,from,to,journal,label+"-switch");
    if(r.state==1||r.state==2)wave.version=r.state;else ++errors;
    if(switched)++errors;else updates_applied+=changes.size();
    inspect_old(label+"-all-active");
   }
   for(auto *offer:changes){auto &c=ready[offer->index];updates<<offer->attempt<<','<<ordinal<<','<<c.name<<','<<offer->binding.object<<','<<offer->binding.table<<",0,0,"<<prepared<<','<<switched<<','<<from<<','<<to<<','<<(!prepared&&!switched)<<','<<offer->before_publish<<'\n';}
   updates.flush();if(prepared)++errors;
  }
  offered.clear();
 };
 if(!native){resolver=load(argv[2],nullptr,nullptr,"/output/resolver");if(resolver.fd<0)++errors;
  bool done=false;
  while(!errors&&!done&&alive()){
   auto input=llvm::MemoryBuffer::getFile(argv[1]);if(!input){++errors;break;}auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed||!parsed->getAsArray()){++errors;break;}
   // Read completion before the snapshot. Producers publish the final snapshot
   // before completion, so observing completion must include that final file.
   bool finished=complete.empty()||exists(complete);
   if(finished&&!complete.empty()){input=llvm::MemoryBuffer::getFile(argv[1]);if(!input){++errors;break;}parsed=llvm::json::parse((*input)->getBuffer());if(!parsed||!parsed->getAsArray()){++errors;break;}}
   for(auto &item:*parsed->getAsArray()){
    auto *row=item.getAsObject();if(!row||row->getString("status")!="emitted")continue;
    auto name=row->getString("function"),module=row->getString("module"),object=row->getString("object"),table=row->getString("fields");
    if(!name||!module||!object||!table){++errors;break;}
    auto nextObject=row->getString("next_object"),nextTable=row->getString("next_fields");
    if((row->get("next_object")||row->get("next_fields"))&&(!nextObject||!nextTable)){++errors;break;}
    std::string secondObject=nextObject?nextObject->str():object->str(),secondTable=nextTable?nextTable->str():table->str();
    // Acknowledge each distinct offer even when its selected graph is
    // already active. Feeders count offers, not only newly loaded graphs.
    if(!attempted.insert({name->str(),object->str(),table->str(),secondObject,secondTable}).second)continue;
    auto existing=resident.find(name->str());
    if(existing!=resident.end()){
     auto &c=ready[existing->second];bool beforePublish=!c.linked;
     // A later offer can arrive before its first graph fills the pending
     // batch. Verify it now; its journal ordinal is assigned at publication.
     // Skipping it loses both the replacement and the producer's receipt.
     auto &active=c.bindings[beforePublish?0:waves[c.wave]->version-1];
     if(active.object==secondObject&&active.table==secondTable){++duplicates;continue;}
     unsigned attempt=++update_attempts;std::string prefix=c.name+"-arrival"+std::to_string(attempt);
     Loaded update=load(secondObject.c_str(),c.name.c_str(),secondTable.c_str(),"/output/"+prefix);
     int rc=update.rc;unsigned id=0;unsigned long long address=0;
     if(rc)++update_load_failures;
     else{
      int found=btf__find_by_name_kind(bpf_object__btf(update.object),c.name.c_str(),BTF_KIND_FUNC);if(found>0)id=found;
      probe={};probe.count=1;probe.entries[0]={c.entry.native_function,id,unsigned(update.fd),unsigned(update.fd)};
      rc=id?request(resolver,probe,journal,"resolve-"+prefix):-ENOENT;
      if(!rc){address=target(update,id,"/output/"+prefix);probe.operation=3;rc=request(resolver,probe,journal,"release-cold-"+prefix);if(!address&&!rc)rc=-2;}
      // Only an issued resolver request can leave an uncertain cold lease.
      else if(id && probe.descriptor>=0)++errors;
      if(rc)++update_cold_failures;
     }
     if(rc){updates<<attempt<<','<<(beforePublish?-1:int(c.wave))<<','<<c.name<<','<<secondObject<<','<<secondTable<<','<<update.rc<<','<<rc<<",,,,,0,"<<beforePublish<<'\n';updates.flush();close(update);}
     else if(!retain_program(update)){close(update);++errors;}
     else{++update_admitted;generations.push_back(update);offered.push_back({existing->second,{unsigned(update.fd),id,address,secondObject,secondTable,prefix},attempt,beforePublish});}
     continue;
    }
    Candidate c{};c.name=name->str();c.module=module->str();std::string prefix="/output/"+c.name;
    c.first=load(object->str().c_str(),c.name.c_str(),table->str().c_str(),prefix+"-first");c.second=load(secondObject.c_str(),c.name.c_str(),secondTable.c_str(),prefix+"-second");
    // A rejected offered version must not discard the independently admitted
    // resident. Keep its immutable graph for both journal generations. This
    // still goes through the ordinary cold native-entry/ABI check below.
    // No rejected graph receives a callable binding.
    if(c.first.rc||c.second.rc)++load_failures;
    Loaded *graphs[]={&c.first,&c.second};
    std::string objects[]={object->str(),secondObject},tables[]={table->str(),secondTable};
    std::string dumps[]={c.name+"-first",c.name+"-second"};
    unsigned left=c.first.rc?1:0,right=c.second.rc?0:1;
    int rc=graphs[left]->rc;
    std::string offeredCold,firstOnlyCold,secondOnlyCold;
    if(!rc){++admitted;int nid=btf__find_by_name_kind(types,c.name.c_str(),BTF_KIND_FUNC);
     bool coldClean=true;
     auto exported=[&](unsigned slot){return btf__find_by_name_kind(bpf_object__btf(graphs[slot]->object),c.name.c_str(),BTF_KIND_FUNC);};
     auto resolve=[&](const std::string &suffix){
      int id=exported(left),nextId=exported(right);
      // A loaded object need not contain this export. No request or lease
      // exists until both actual function IDs have resolved.
      if(nid<=0||id<=0||nextId<=0)return -ENOENT;
      c.entry={unsigned(nid),unsigned(id),unsigned(graphs[left]->fd),unsigned(graphs[right]->fd)};probe={};probe.count=1;probe.entries[0]=c.entry;
      int result=request(resolver,probe,journal,"resolve-"+suffix+c.name);
      // Refuse further selection on an uncertain transport or lease. A
      // failed release must never be hidden by a retry with another graph.
      if(result){coldClean=probe.descriptor<0;return result;}
      c.first_target=target(*graphs[left],id,"/output/"+dumps[left]);
      c.second_target=left==right?c.first_target:target(*graphs[right],nextId,"/output/"+dumps[right]);probe.operation=3;
      result=request(resolver,probe,journal,"release-cold-"+suffix+c.name);
      if(result){coldClean=false;return result;}
      return c.first_target&&c.second_target?0:-ENOENT;
     };
     rc=resolve("");
     if(!c.second.rc){offeredCold=std::to_string(rc);if(rc)++offered_cold_failures;}
     if(left==right)(left?secondOnlyCold:firstOnlyCold)=std::to_string(rc);
     // Each admitted graph gets its own unchanged native-entry/ABI/context
     // check. A refusal of one graph cannot discard the independently
     // callable other graph, in either direction.
     if(rc&&left!=right&&coldClean){
      left=right=0;rc=resolve("resident-");firstOnlyCold=std::to_string(rc);
      if(rc&&coldClean){left=right=1;rc=resolve("offered-");secondOnlyCold=std::to_string(rc);}
     }
     if(!coldClean)++errors;
     c.retained_first=!rc&&left==right&&left==0;
     c.retained_second=!rc&&left==right&&left==1;
     int id=exported(left),nextId=exported(right);
     c.bindings[0]={unsigned(graphs[left]->fd),unsigned(id),c.first_target,objects[left],tables[left],dumps[left]};
     c.bindings[1]={unsigned(graphs[right]->fd),unsigned(nextId),c.second_target,objects[right],tables[right],dumps[right]};
     versions<<c.module<<','<<c.name<<','<<objects[left]<<','<<objects[right]<<','<<tables[left]<<','<<tables[right]<<','<<id<<','<<nextId<<','<<(objects[left]!=objects[right])<<'\n';versions.flush();
     if(rc){
      ++cold_failures;
      // Readback is an observation, never a binding. Unavailable exports
      // have no matching JIT body to report under this requested name.
      for(unsigned slot=0;slot<2;++slot)if(!graphs[slot]->rc){int found=exported(slot);
       if(found>0)target(*graphs[slot],found,"/output/"+dumps[slot]);}
     }
    }
    outcomes<<c.module<<','<<c.name<<','<<c.first.rc<<','<<c.second.rc<<','<<rc<<','<<(!rc)<<",0,,,"<<c.retained_first<<','<<offeredCold<<','<<c.retained_second<<','<<firstOnlyCold<<','<<secondOnlyCold<<'\n';outcomes.flush();
    if(rc){close(c.first);close(c.second);continue;}
    auto *site=row->getObject("site");if(!site||!site->getInteger("trace_address")){close(c.first);close(c.second);++errors;break;}c.ip=*site->getInteger("trace_address");
    if(!retain_program(c.first)||!retain_program(c.second)){close(c.first);close(c.second);++errors;break;}
    c.entry.first=graphs[left]->fd;c.entry.second=graphs[right]->fd;
    c.bindings[0].fd=graphs[left]->fd;c.bindings[1].fd=graphs[right]->fd;
    observer.attach(c.entry.first,c.name,1);if(c.entry.second!=c.entry.first)observer.attach(c.entry.second,c.name,2);
    resident[c.name]=ready.size();pending.push_back(ready.size());ready.push_back(c);
    if(pending.size()>=batch)publish();
    if(errors||!alive())break;
   }
   // This switch point publishes every newly verified completion currently
   // available; it does not wait for the rest of a module or a later snapshot.
   // Assign every pending entry to its journal before resolving queued
   // replacements. This also covers a final batch smaller than capacity.
   if(!errors&&alive())publish();if(!errors&&alive())publish_updates();marker("/output/rt-processed",attempted.size());done=finished;
   if(!done&&!errors)usleep(10000);
  }
  if(!alive())++errors;if(ready.empty())++errors;
 }
 btf__free(types);
 if(!native&&!errors){for(unsigned i=0;i<waves.size();++i){auto &w=*waves[i];
   if(w.rebound){w.request.operation=2;errors+=request(w.manager,w.request,journal,"wave"+std::to_string(i)+"-final-state")!=0;continue;}
   w.request.operation=1;w.request.from=w.version;w.request.to=2;
   if(rt_link_transition(w.manager,w.request,w.version,2,journal,"wave"+std::to_string(i)+"-update")){++errors;break;}w.version=2;inspect(w,"wave"+std::to_string(i)+"-second");}
  inspect_old("all-updated");
 }
 std::ofstream selected("/output/selected.csv");selected<<"module,function,object,fields,active_generation,dump_prefix\n";
 if(!native)for(auto &c:ready){if(!c.linked||c.wave>=waves.size())continue;unsigned version=waves[c.wave]->version;if(version){auto &b=c.bindings[version-1];selected<<c.module<<','<<c.name<<','<<b.object<<','<<b.table<<','<<version<<','<<b.dump<<'\n';}}
 unsigned peak=active_count();
 // A small publication wave can finish before its first oracle block.
 // Observe a complete active block before injecting workload failure too;
 // otherwise rollback succeeds but no completed differential is available.
 if(!errors&&(!failure||peak)){marker("/tmp/rt-active",native?1:peak);
  while(!exists("/tmp/rt-final-block")&&alive())usleep(10000);
  if(!exists("/tmp/rt-final-block"))++errors;
 }
 if(failure||errors)kill(-child,SIGTERM);else marker("/tmp/rt-stop",1);
 if(!child_reaped){pid_t rc;do{rc=waitpid(child,&status,0);}while(rc<0&&errno==EINTR);child_reaped=rc==child;if(!child_reaped)++errors;}
 process_record("leader-reaped",child,status,child_reaped?0:ECHILD);
 auto drained=rt_workload_drain(child,failure||errors,process_record);
 if(!drained.complete){
  // Keep executable references on an unproven drain. The outer owned-guest
  // timeout records a failed run and destroys the VM; it cannot credit this
  // as completed work or leave a running guest with reclaimed programs.
  process_record("retirement-withheld",0,0,drained.error);
  for(;;)pause();
 }
 bool workload_ok=child_reaped&&WIFEXITED(status)&&!WEXITSTATUS(status)&&!drained.failed;
 observer.finish();
 process_record("bindings-restore",0,0,0);
 unsigned rollback_count=0;
 for(size_t i=waves.size();i-->0;){auto &w=*waves[i];w.request.operation=4;
  int rc=request(w.manager,w.request,journal,"wave"+std::to_string(i)+(workload_ok?"-restore-native":"-workload-failure-rollback"));if(rc)++errors;else w.version=0;
  inspect(w,"wave"+std::to_string(i)+"-restored");rollback_count+=w.members.size();
  w.request.operation=3;errors+=request(w.manager,w.request,journal,"wave"+std::to_string(i)+"-close")!=0;
  for(size_t j=0;j<i;++j)inspect(*waves[j],"wave"+std::to_string(i)+"-rollback-preserves-earlier");
 }
 std::ofstream linked("/output/linked.csv");linked<<"module,function,linked,first_target,second_target,trace_address\n";
 std::map<std::string,unsigned> modules;unsigned linked_count=0,retained_count=0,retained_second_count=0;
 for(auto &c:ready){linked<<c.module<<','<<c.name<<','<<c.linked<<','<<c.first_target<<','<<c.second_target<<','<<c.ip<<'\n';if(c.linked){++linked_count;++modules[c.module];retained_count+=c.retained_first;retained_second_count+=c.retained_second;}}
 std::ofstream module_counts("/output/modules.csv");module_counts<<"module,linked_in_place\n";for(auto &item:modules)module_counts<<item.first<<','<<item.second<<'\n';
 std::ofstream("/output/summary.json")<<"{\"linked_in_place\":"<<linked_count<<",\"kernel_sched\":"<<modules["kernel/sched"]<<",\"peak_active\":"<<peak<<",\"waves\":"<<waves.size()<<",\"admitted\":"<<admitted<<",\"load_failures\":"<<load_failures<<",\"retained_residents\":"<<retained_count<<",\"retained_seconds\":"<<retained_second_count<<",\"cold_failures\":"<<cold_failures<<",\"offered_cold_failures\":"<<offered_cold_failures<<",\"duplicate_observations\":"<<duplicates<<",\"rolled_back\":"<<rollback_count<<",\"errors\":"<<errors<<",\"workload_ok\":"<<(workload_ok?"true":"false")<<",\"injected_failure\":"<<(failure?"true":"false")<<",\"update_attempts\":"<<update_attempts<<",\"update_admitted\":"<<update_admitted<<",\"update_load_failures\":"<<update_load_failures<<",\"update_cold_failures\":"<<update_cold_failures<<",\"updates_applied\":"<<updates_applied<<",\"new_timing_samples\":"<<observer.count<<"}\n";
 process_record("programs-release",0,0,0);
 for(auto &w:waves)close(w->manager);for(auto &c:ready){close(c.first);close(c.second);}for(auto &p:generations)close(p);close(resolver);
 process_record("programs-released",0,0,0);
 return errors||(!failure&&!workload_ok)?1:0;
}
