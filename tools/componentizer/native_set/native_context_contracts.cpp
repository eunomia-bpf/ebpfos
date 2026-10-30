// SPDX-License-Identifier: GPL-2.0-only
// Positive source effects become stock kfunc checks. Absence of an effect is
// never a proof of atomic safety, locking, RCU protection or reference ownership.
#include "declarations.h"
#include "call_witness.h"
#include "../btf_image.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include <fstream>
using namespace llvm;using namespace ebpfos::native_set;
namespace {
struct Source {
 std::string name,file,digest;unsigned line=0;
 bool maySleep=false,requiresRcu=false,localRcu=false,ambiguous=false;
 std::set<std::string> calls;json::Array obligations;
 std::set<std::string> unprotectedRcuCalls;
};
json::Value readJSON(StringRef path) {
 auto input=MemoryBuffer::getFile(path);if(!input)report_fatal_error("missing source context inventory");
 auto parsed=json::parse((*input)->getBuffer());if(!parsed || !parsed->getAsArray())report_fatal_error("invalid source context inventory");
 return std::move(*parsed);
}
std::string quoted(StringRef value,bool literal=false) {
 if(!literal && !value.empty() && value.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_| ")==StringRef::npos)return value.str();
 std::string out="\"";for(char c:value){if(c=='\\' || c=='\"')out+='\\';out+=c;}return out+'\"';
}
}
int main(int argc,char **argv) {
 if(argc<8){errs()<<"usage: native-context-contracts NATIVE_IR IMAGE_BTF REGISTRY COMPILED_IR|- OUTPUT_DEF REPORT SOURCE_JSON... [--effects=all|sleep|rcu] [--before-export] [--source-catalog=REGISTRY]\n";return 2;}
 std::map<std::string,Source> sources;
 std::vector<std::string> sourceCatalogs;
 bool inferSleep=true,inferRcu=true,beforeExport=false;
 for(int i=7;i<argc;++i) {
  StringRef option(argv[i]);
  if(option.consume_front("--source-catalog=")) {
   sourceCatalogs.push_back(option.str());continue;
  }
  if(option=="--before-export"){beforeExport=true;continue;}
  if(option.starts_with("--effects=")) {
   auto selected=option.drop_front(10);
   if(selected!="all" && selected!="sleep" && selected!="rcu")return 2;
   inferSleep=selected!="rcu";inferRcu=selected!="sleep";continue;
  }
  auto input=readJSON(argv[i]);
  for(auto &value:*input.getAsArray()) {
   auto *o=value.getAsObject();if(!o || !o->getString("function") || !o->getString("file") || !o->getInteger("line"))return 3;
   auto name=o->getString("function")->str();auto &s=sources[name];
   auto digest=o->getString("source_md5");if(!digest)return 3;
   if(!s.name.empty() && (s.digest!=*digest || s.line!=*o->getInteger("line")))s.ambiguous=true;
   s.name=name;s.file=o->getString("file")->str();s.line=*o->getInteger("line");
   s.digest=digest->str();
   if(auto *calls=o->getArray("calls"))for(auto &call:*calls)if(auto n=call.getAsString())s.calls.insert(n->str());
   // Inventories without a call-site proof cannot use the presence of an
   // unrelated local scope to erase an entry requirement.
   std::set<std::string> protectedCalls,unprotectedCalls;
   if(auto *sites=o->getArray("rcu_call_sites"))for(auto &site:*sites)
    if(auto *call=site.getAsObject())if(auto callee=call->getString("callee")) {
     if(call->getBoolean("local_rcu_held").value_or(false))protectedCalls.insert(callee->str());
     else unprotectedCalls.insert(callee->str());
    }
   for(auto &callee:s.calls)if(!protectedCalls.count(callee) || unprotectedCalls.count(callee))
    s.unprotectedRcuCalls.insert(callee);
   s.localRcu |= s.calls.count("rcu_read_lock") || s.calls.count("rcu_read_unlock");
   if(auto *effects=o->getArray("effects"))for(auto &effect:*effects)if(auto *e=effect.getAsObject()) {
    if(e->getString("effect")=="may_sleep")s.maySleep=true;
    else if(e->getString("effect")=="requires_rcu")
     s.requiresRcu |= !e->getBoolean("local_rcu_held").value_or(false);
    else s.obligations.push_back(json::Object(*e));
   }
   if(auto *annotations=o->getArray("annotations"))for(auto &a:*annotations)if(auto tag=a.getAsString();tag && tag->starts_with("context_"))
    s.obligations.push_back(json::Object{{"effect","source_context_annotation"},{"annotation",tag->str()},{"enforced",false}});
  }
 }
 bool changed=true;
 while(changed) {
  changed=false;
  for(auto &[name,s]:sources)if(!s.ambiguous)
   for(auto &callee:s.calls)if(auto found=sources.find(callee);found!=sources.end() && !found->second.ambiguous) {
    if(!s.maySleep && found->second.maySleep){s.maySleep=true;changed=true;}
    // Compose each call's requirement, including calls before a local lock,
    // after an unlock and on an unprotected control-flow predecessor.
    if(s.unprotectedRcuCalls.count(callee) && !s.requiresRcu && found->second.requiresRcu) {
     s.requiresRcu=true;changed=true;
    }
   }
 }
 LLVMContext context;SMDiagnostic error;auto native=parseIRFile(argv[1],error,context);
 if(!native){error.print(argv[0],errs());return 3;}
 ebpfos::BTF image(argv[2]);if(!image.data)return 3;
 auto registry=read(argv[3],false);std::set<Function *> maySleep,requiresRcu;
 auto matchedSource=[&](DISubprogram *scope)->Source * {
  if(!scope || !scope->getFile())return nullptr;
  auto found=sources.find(scope->getName().str());if(found==sources.end())return nullptr;
  auto &s=found->second;auto checksum=scope->getFile()->getChecksum();
  return !s.ambiguous && s.line==scope->getLine() && checksum &&
      checksum->Kind==DIFile::CSK_MD5 && checksum->Value==s.digest?&s:nullptr;
 };
 auto marked=[&](DISubprogram *scope,bool rcu) {
  auto *s=matchedSource(scope);return s && (rcu?s->requiresRcu:s->maySleep);
 };
 for(Function &f:*native)if(!f.isDeclaration()) {
  bool positive=marked(f.getSubprogram(),false),rcu=marked(f.getSubprogram(),true);
  // ABI adapters retain their inlined original debug scopes. This preserves
  // an original context duty through body cloning without name-based aliases.
  for(auto &block:f)for(auto &i:block)if(auto location=i.getDebugLoc()) {
   positive |= marked(location->getScope()->getSubprogram(),false);
   // Inlined scope alone cannot turn an internally satisfied RCU duty into
   // a requirement at this function's entry. Use its actual source contract.
  }
  if(positive)maySleep.insert(&f);
  if(rcu)requiresRcu.insert(&f);
 }
 // A checked native export can have a different physical ABI/debug name
 // from its source function. Its selected source duties still apply. This
 // only adds checks: an alias never supplies pointer or lifetime authority.
 std::map<std::string,std::vector<Function *>> sourceFunctions;
 std::set<std::string> sleepBindings,rcuBindings,releaseBindings,acquireBindings,nullableBindings;
 auto retainCatalog=[&](const List &catalog) {
  for(auto &row:catalog.directives)
   if(row.macro=="NATIVE_FUNCTION" || row.macro=="NATIVE_INLINE_FUNCTION" ||
       row.macro=="NATIVE_ALIAS") {
    if(auto *source=native->getFunction(row.arguments[0]))
     sourceFunctions[row.arguments[1]].push_back(source);
   }
  for(auto &[name,row]:catalog.entries) {
   if(StringRef(row.arguments.back()).contains("KF_SLEEPABLE"))sleepBindings.insert(name);
   if(StringRef(row.arguments.back()).contains("KF_RCU_PROTECTED"))rcuBindings.insert(name);
   if(StringRef(row.arguments.back()).contains("KF_RELEASE"))releaseBindings.insert(name);
   if(StringRef(row.arguments.back()).contains("KF_ACQUIRE"))acquireBindings.insert(name);
   if(StringRef(row.arguments.back()).contains("KF_RET_NULL"))nullableBindings.insert(name);
  }
 };
 retainCatalog(registry);
 for(auto &path:sourceCatalogs)retainCatalog(read(path.c_str(),false));
 const auto declaredSleep=sleepBindings,declaredRcu=rcuBindings;
 // Already registered sleepability is a requirement even when extraction
 // left only a declaration or erased a configured diagnostic in its body.
 changed=true;
 while(changed) {
  changed=false;
  for(auto &[name,definitions]:sourceFunctions) {
   auto *target=native->getFunction(name);
   if(target) {
    if(maySleep.count(target))changed |= sleepBindings.insert(name).second;
    if(sleepBindings.count(name))changed |= maySleep.insert(target).second;
   }
   for(auto *source:definitions) {
    if(maySleep.count(source))changed |= sleepBindings.insert(name).second;
    if(requiresRcu.count(source))changed |= rcuBindings.insert(name).second;
    if(sleepBindings.count(name))changed |= maySleep.insert(source).second;
   }
  }
  for(Function &f:*native)if(!f.isDeclaration())
   for(auto &block:f)for(auto &i:block)if(auto *call=dyn_cast<CallBase>(&i))
    if(auto *callee=call->getCalledFunction()) {
     if(maySleep.count(callee))changed |= maySleep.insert(&f).second;
    }
 }
 // Native image construction has no compiled caller census yet. It still
 // needs the complete registration requirements, without a second IR parse.
 LLVMContext compiledContext;auto compiled=StringRef(argv[4])=="-"
     ?std::make_unique<Module>("no-compiled-census",compiledContext)
     :parseIRFile(argv[4],error,compiledContext);
 if(!compiled){error.print(argv[0],errs());return 3;}
 std::map<std::string,unsigned> sites;
 for(Function &f:*compiled)for(auto &block:f)for(auto &i:block)
  if(auto *call=dyn_cast<CallInst>(&i);call && checkedNativeCall(*call)) {
   auto *record=call->getMetadata("ebpfos.native.entry");
   ++sites[cast<MDString>(record->getOperand(1))->getString().str()];
  }
 json::Array entries,requiredContexts,linked,unmodeled,pending,pendingContracts;unsigned added=0,addedRcu=0,addedRelease=0,deferredSleep=0;
 std::set<std::string> sleepableNames;
 for(auto &[name,row]:registry.entries) {
  auto *f=native->getFunction(name);bool positive=(f && maySleep.count(f)) || sleepBindings.count(name);
  std::set<Source *> matched;
  if(f)if(auto *s=matchedSource(f->getSubprogram()))matched.insert(s);
  for(auto *source:sourceFunctions[name])
   if(auto *s=matchedSource(source->getSubprogram()))matched.insert(s);
  for(auto *s:matched)if(!s->obligations.empty())pendingContracts.push_back(json::Object{
      {"function",name},{"source_function",s->name},{"file",s->file},
      {"line",s->line},{"source_md5",s->digest},{"registration_permitted",false},
      {"obligations",json::Array(s->obligations)}});
  bool sourceRcu=rcuBindings.count(name);
  for(auto *source:sourceFunctions[name]) {
   positive |= maySleep.count(source);
   sourceRcu |= requiresRcu.count(source);
  }
  auto ids=image.find(BTF_KIND_FUNC,name);
  auto *p=ids.size()==1?image.type(image.type(ids[0])->type):nullptr;
  bool ready=p && btf_is_func_proto(p) &&
      (!f || (!f->isVarArg() && f->arg_size()==btf_vlen(p)));
  // Positive source duties precede physical ABI export. Missing linked BTF
  // cannot erase them; registration still requires the actual exported C
  // prototype and live code through its separate unchanged checks.
  if(!ready && (!beforeExport || !f || f->isDeclaration()))continue;
  if(!ready)pending.push_back(json::Object{{"function",name},
      {"registration_permitted",false},{"reason","actual C interface still required"}});
  bool existing=StringRef(row.arguments.back()).contains("KF_SLEEPABLE");
  bool rcu=(f && requiresRcu.count(f)) || sourceRcu;
  bool existingRcu=StringRef(row.arguments.back()).contains("KF_RCU_PROTECTED");
  bool newSleep=(declaredSleep.count(name) || (inferSleep && positive)) && !existing;
  bool newRcu=(declaredRcu.count(name) || (inferRcu && rcu)) && !existingRcu;
  bool existingRelease=StringRef(row.arguments.back()).contains("KF_RELEASE");
  bool newRelease=releaseBindings.count(name) && !existingRelease;
  // Recorded reference contracts belong to this exact Native boundary.
  // Retain them independently of source-effect selection; do not derive
  // acquisition from source aliases, callers or an absent source body.
  bool existingAcquire=StringRef(row.arguments.back()).contains("KF_ACQUIRE");
  bool existingNullable=StringRef(row.arguments.back()).contains("KF_RET_NULL");
  bool newAcquire=acquireBindings.count(name) && !existingAcquire;
  bool newNullable=nullableBindings.count(name) && !existingNullable;
  if(newSleep || existing)sleepableNames.insert(name);
  if(!inferSleep && positive && !existing && !declaredSleep.count(name))++deferredSleep;
  if(newSleep) {
   row.arguments.back()+=" | KF_SLEEPABLE";++added;
  }
  if(newRcu){row.arguments.back()+=" | KF_RCU_PROTECTED";++addedRcu;}
  if(newRelease){row.arguments.back()+=" | KF_RELEASE";++addedRelease;}
  if(newAcquire)row.arguments.back()+=" | KF_ACQUIRE";
  if(newNullable)row.arguments.back()+=" | KF_RET_NULL";
  if(newSleep || newRcu || newRelease || newAcquire || newNullable)entries.push_back(json::Object{{"function",name},
      {"add_sleepable",newSleep},{"add_rcu_protected",newRcu},{"add_release",newRelease},{"add_acquire",newAcquire},{"add_ret_null",newNullable},
      {"native_btf_id",ready?ids[0]:0},{"prototype_ready",ready}});
  if(existing || newSleep || existingRcu || newRcu || existingRelease || newRelease ||
     existingAcquire || newAcquire || existingNullable || newNullable)requiredContexts.push_back(json::Object{{"function",name},
      {"require_sleepable",existing || newSleep},{"require_rcu_protected",existingRcu || newRcu},
      {"require_release",existingRelease || newRelease},{"require_acquire",existingAcquire || newAcquire},
      {"require_ret_null",existingNullable || newNullable}});
  if(sites.count(name))linked.push_back(json::Object{{"function",name},{"static_call_sites",sites[name]},
      {"rcu",rcu?"source_requires_rcu":existingRcu?"existing_rcu_protected":"unproven"},
      {"sleepability",newSleep?"source_may_sleep":existing?"existing_sleepable":positive?"source_candidate_not_applied":"unproven"}});
 }
 // This is program-context selection, not a second verifier. The resulting
 // registration flags are independently enforced by the kernel at every
 // call. Report which complete compiled bodies need a sleepable program;
 // a non-sleepable entry framework must withhold those complete closures.
 std::map<Function *,std::set<std::string>> required;
 for(Function &f:*compiled)for(auto &block:f)for(auto &i:block)
  if(auto *call=dyn_cast<CallInst>(&i);call && checkedNativeCall(*call)) {
   auto *record=call->getMetadata("ebpfos.native.entry");
   auto name=cast<MDString>(record->getOperand(1))->getString().str();
   if(sleepableNames.count(name))required[&f].insert(name);
  }
 changed=true;
 while(changed) {
  changed=false;
  for(Function &f:*compiled)for(auto &block:f)for(auto &i:block)
   if(auto *call=dyn_cast<CallBase>(&i))if(auto *callee=call->getCalledFunction();callee && required.count(callee))
    for(auto &name:required[callee])changed |= required[&f].insert(name).second;
 }
 json::Array compiledContexts;
 for(auto &[function,names]:required)if(!names.empty()) {
  json::Array boundaries;for(auto &name:names)boundaries.push_back(name);
  compiledContexts.push_back(json::Object{{"function",function->getName().str()},
      {"requires_sleepable",true},{"boundaries",std::move(boundaries)}});
 }
 // Emit every original directive; only positive stock context checks change.
 std::ofstream output(argv[5]);if(!output)return 4;
 for(auto row:registry.directives) {
  if(row.macro=="NATIVE_FUNCTION" || row.macro=="NATIVE_INLINE_FUNCTION")
   row.arguments.back()=registry.entries.at(row.arguments[1]).arguments.back();
  output<<row.macro<<'(';for(unsigned i=0;i<row.arguments.size();++i){if(i)output<<", ";
   bool literal=i==2 && (row.macro=="NATIVE_ARG" || row.macro=="NATIVE_POINTEE_TAG");
   output<<quoted(row.arguments[i],literal);
  }output<<")\n";
 }
 for(auto &[name,s]:sources) {
  if(s.localRcu && s.requiresRcu)s.obligations.push_back(json::Object{{"effect","rcu_obligation_with_local_scope"},{"enforced",false}});
  if(!s.obligations.empty())unmodeled.push_back(json::Object{{"function",name},{"file",s.file},
     {"line",s.line},{"obligations",std::move(s.obligations)},{"enforced",false}});
 }
 std::error_code ec;raw_fd_ostream report(argv[6],ec);if(ec)return 4;
 report<<json::Value(json::Object{{"added_sleepable",added},{"added_rcu_protected",addedRcu},
     {"inherited_release",addedRelease},
     {"deferred_sleepable_candidates",deferredSleep},{"functions",std::move(entries)},
     {"required_contexts",std::move(requiredContexts)},
     {"linked_boundaries",std::move(linked)},{"compiled_contexts",std::move(compiledContexts)},
     {"pending_interfaces",std::move(pending)},
     {"pending_native_contracts",std::move(pendingContracts)},
     {"unmodeled_source_obligations",std::move(unmodeled)}})<<'\n';
 outs()<<"added_sleepable="<<added<<" added_rcu_protected="<<addedRcu<<'\n';
}
