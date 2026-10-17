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
 std::string name,file,digest;unsigned line=0;bool maySleep=false,ambiguous=false;
 std::set<std::string> calls;json::Array obligations;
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
 if(argc<8){errs()<<"usage: native-context-contracts NATIVE_IR IMAGE_BTF REGISTRY COMPILED_IR OUTPUT_DEF REPORT SOURCE_JSON...\n";return 2;}
 std::map<std::string,Source> sources;
 for(int i=7;i<argc;++i) {
  auto input=readJSON(argv[i]);
  for(auto &value:*input.getAsArray()) {
   auto *o=value.getAsObject();if(!o || !o->getString("function") || !o->getString("file") || !o->getInteger("line"))return 3;
   auto name=o->getString("function")->str();auto &s=sources[name];
   auto digest=o->getString("source_md5");if(!digest)return 3;
   if(!s.name.empty() && (s.digest!=*digest || s.line!=*o->getInteger("line")))s.ambiguous=true;
   s.name=name;s.file=o->getString("file")->str();s.line=*o->getInteger("line");
   s.digest=digest->str();
   if(auto *calls=o->getArray("calls"))for(auto &call:*calls)if(auto n=call.getAsString())s.calls.insert(n->str());
   if(auto *effects=o->getArray("effects"))for(auto &effect:*effects)if(auto *e=effect.getAsObject()) {
    if(e->getString("effect")=="may_sleep")s.maySleep=true;
    else s.obligations.push_back(json::Object(*e));
   }
   if(auto *annotations=o->getArray("annotations"))for(auto &a:*annotations)if(auto tag=a.getAsString();tag && tag->starts_with("context_"))
    s.obligations.push_back(json::Object{{"effect","source_context_annotation"},{"annotation",tag->str()},{"enforced",false}});
  }
 }
 bool changed=true;
 while(changed) {
  changed=false;
  for(auto &[name,s]:sources)if(!s.ambiguous && !s.maySleep)
   for(auto &callee:s.calls)if(auto found=sources.find(callee);found!=sources.end() && !found->second.ambiguous && found->second.maySleep) {
    s.maySleep=true;changed=true;break;
   }
 }
 LLVMContext context;SMDiagnostic error;auto native=parseIRFile(argv[1],error,context);
 if(!native){error.print(argv[0],errs());return 3;}
 ebpfos::BTF image(argv[2]);if(!image.data)return 3;
 auto registry=read(argv[3],false);std::set<Function *> maySleep;
 auto marked=[&](DISubprogram *scope) {
  if(!scope || !scope->getFile())return false;
  auto found=sources.find(scope->getName().str());if(found==sources.end())return false;
  auto &s=found->second;auto checksum=scope->getFile()->getChecksum();
  return !s.ambiguous && s.maySleep && s.line==scope->getLine() &&
      checksum && checksum->Kind==DIFile::CSK_MD5 && checksum->Value==s.digest;
 };
 for(Function &f:*native)if(!f.isDeclaration()) {
  bool positive=marked(f.getSubprogram());
  // ABI adapters retain their inlined original debug scopes. This preserves
  // an original context duty through body cloning without name-based aliases.
  for(auto &block:f)for(auto &i:block)if(auto location=i.getDebugLoc())
   positive |= marked(location->getScope()->getSubprogram());
  if(positive)maySleep.insert(&f);
 }
 changed=true;
 while(changed) {
  changed=false;
  for(Function &f:*native)if(!f.isDeclaration() && !maySleep.count(&f))
   for(auto &block:f)for(auto &i:block)if(auto *call=dyn_cast<CallBase>(&i))
    if(auto *callee=call->getCalledFunction();callee && maySleep.count(callee)) {
     maySleep.insert(&f);changed=true;
    }
 }
 LLVMContext compiledContext;auto compiled=parseIRFile(argv[4],error,compiledContext);
 if(!compiled){error.print(argv[0],errs());return 3;}
 std::map<std::string,unsigned> sites;
 for(Function &f:*compiled)for(auto &block:f)for(auto &i:block)
  if(auto *call=dyn_cast<CallInst>(&i);call && checkedNativeCall(*call)) {
   auto *record=call->getMetadata("ebpfos.native.entry");
   ++sites[cast<MDString>(record->getOperand(1))->getString().str()];
  }
 json::Array entries,linked,unmodeled;unsigned added=0;std::set<std::string> sleepableNames;
 for(auto &[name,row]:registry.entries) {
  auto *f=native->getFunction(name);bool positive=f && maySleep.count(f);
  auto ids=image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)continue;
  auto *p=image.type(image.type(ids[0])->type);
  if(!p || !btf_is_func_proto(p) || (f && (f->isVarArg() || f->arg_size()!=btf_vlen(p))))continue;
  bool existing=StringRef(row.arguments.back()).contains("KF_SLEEPABLE");
  if(positive || existing)sleepableNames.insert(name);
  if(positive && !existing) {
   row.arguments.back()+=" | KF_SLEEPABLE";++added;
   entries.push_back(json::Object{{"function",name},{"add_sleepable",true},{"native_btf_id",ids[0]}});
  }
  if(sites.count(name))linked.push_back(json::Object{{"function",name},{"static_call_sites",sites[name]},
      {"sleepability",positive?"source_may_sleep":existing?"existing_sleepable":"unproven"}});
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
 // Emit every original directive; only positive sleepability flags change.
 std::ofstream output(argv[5]);if(!output)return 4;
 for(auto row:registry.directives) {
  if(row.macro=="NATIVE_FUNCTION" || row.macro=="NATIVE_INLINE_FUNCTION" || row.macro=="NATIVE_STATIC_CALL")
   row.arguments.back()=registry.entries.at(row.arguments[1]).arguments.back();
  output<<row.macro<<'(';for(unsigned i=0;i<row.arguments.size();++i){if(i)output<<", ";
   bool literal=i==2 && (row.macro=="NATIVE_ARG" || row.macro=="NATIVE_POINTEE_TAG");
   output<<quoted(row.arguments[i],literal);
  }output<<")\n";
 }
 for(auto &[name,s]:sources)if(!s.obligations.empty())unmodeled.push_back(json::Object{{"function",name},{"file",s.file},
     {"line",s.line},{"obligations",std::move(s.obligations)},{"enforced",false}});
 std::error_code ec;raw_fd_ostream report(argv[6],ec);if(ec)return 4;
 report<<json::Value(json::Object{{"added_sleepable",added},{"functions",std::move(entries)},
     {"linked_boundaries",std::move(linked)},{"compiled_contexts",std::move(compiledContexts)},
     {"unmodeled_source_obligations",std::move(unmodeled)}})<<'\n';
 outs()<<"added_sleepable="<<added<<'\n';
}
