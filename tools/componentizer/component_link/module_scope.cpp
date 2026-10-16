// SPDX-License-Identifier: GPL-2.0-only
// Retain an entire source module, including its owned callback/data tables.
// This is source selection only, before the normal compiler and verifier.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Transforms/IPO/StripDeadPrototypes.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
#include <set>
#include <map>
using namespace llvm;
static std::set<std::string> lines(const char *path) {
  std::ifstream file(path);std::set<std::string> result;std::string line;
  while(std::getline(file,line))if(!line.empty())result.insert(line);
  if(!file.eof() || result.empty())report_fatal_error("empty/unreadable module selection");
  return result;
}
static std::string sourceUnit(const GlobalObject &object) {
  const DIFile *file=nullptr;
  if(auto *function=dyn_cast<Function>(&object)) {
    auto *sp=function->getSubprogram();if(sp && sp->getUnit())file=sp->getUnit()->getFile();
  }else if(auto *global=dyn_cast<GlobalVariable>(&object)) {
    SmallVector<DIGlobalVariableExpression *,1> nodes;global->getDebugInfo(nodes);
    if(!nodes.empty()) {
      auto *scope=nodes[0]->getVariable()->getScope();
      while(scope && !isa<DICompileUnit>(scope))scope=scope->getScope();
      if(scope)file=cast<DICompileUnit>(scope)->getFile();
    }
  }
  if(!file)return {};
  return (file->getDirectory()+"/"+file->getFilename()).str();
}
int main(int argc,char **argv) {
  bool inspect=argc>1 && StringRef(argv[1])=="--inspect";
  if(inspect){--argc;++argv;}
  if(argc!=5 && !(argc==7 && StringRef(argv[5])=="--callers")) {
    errs()<<"usage: module-scope SOURCE.bc ORIGINAL_NAMES SOURCE_UNITS OUTPUT.bc [--callers ORIGINAL.bc]\n";return 2;
  }
  auto required=lines(argv[2]),units=lines(argv[3]);LLVMContext context;SMDiagnostic error;
  auto source=parseIRFile(argv[1],error,context);
  if(!source){error.print(argv[0],errs());return 3;}
  std::unique_ptr<Module> callerSource;
  if(argc==7) {
    callerSource=parseIRFile(argv[6],error,context);
    if(!callerSource){error.print(argv[0],errs());return 3;}
  }
  auto owned=[&](const GlobalObject &object) {
    auto unit=sourceUnit(object);
    for(const auto &name:units)if(StringRef(unit).ends_with("/"+name) || unit==name)return true;
    return false;
  };
  json::Array missing,originals,entries;
  for(const auto &name:required) {
    auto *f=source->getFunction(name);
    bool present=f && !f->isDeclaration();
    originals.push_back(json::Object{{"function",name},{"source_body",present},
      {"unit",f?sourceUnit(*f):std::string()}});
    if(!present)missing.push_back(name);
    if(!present)continue;
    // Existing callers and address uses determine entry requirements; never
    // configure schedule/tick/wakeup/class callbacks by function name.
    const Function *callerFunction=callerSource?callerSource->getFunction(name):f;
    if(!callerFunction || callerFunction->isDeclaration()) {
      errs()<<"original caller graph lacks module function: "<<name<<'\n';return 5;
    }
    std::set<const User *> seen;SmallVector<const User *,16> pending;
    for(const User *user:callerFunction->users())pending.push_back(user);
    bool external=false,address=false,table=false;
    while(!pending.empty()) {
      auto *user=pending.pop_back_val();if(!seen.insert(user).second)continue;
      if(auto *call=dyn_cast<CallBase>(user)) {
        if(call->getCalledOperand()->stripPointerCasts()==callerFunction) {
          auto *caller=call->getFunction();
          external|=!required.count(caller->getName().str()) && !owned(*caller);
        }else address=true;
      }else if(auto *global=dyn_cast<GlobalVariable>(user)) {
        if(!global->getName().starts_with("llvm."))table=true;
      }else if(isa<Constant>(user)) {
        for(const User *next:user->users())pending.push_back(next);
      }else address=true;
    }
    if(external || address || table)entries.push_back(json::Object{{"function",name},
      {"outside_direct_caller",external},{"address_escape",address},{"table_reference",table}});
  }
  if(!missing.empty()) {
    outs()<<json::Value(json::Object{{"required",int64_t(required.size())},
      {"missing",std::move(missing)},{"originals",std::move(originals)},
      {"output_emitted",false}})<<'\n';return 5;
  }
  if(inspect) {
    outs()<<json::Value(json::Object{{"required",int64_t(required.size())},
      {"source_originals",int64_t(required.size())},{"originals",std::move(originals)},
      {"output_emitted",false},{"verified",false},{"activated",false}})<<'\n';return 0;
  }
  ValueToValueMapTy values;
  auto module=CloneModule(*source,values,[&](const GlobalValue *value) {
    if(auto *function=dyn_cast<Function>(value))
      return required.count(function->getName().str()) || owned(*function);
    return true;
  });
  // Keep every required original, including local tracing/init functions.
  // This list is compile-time retention, never an invocation table.
  SmallVector<GlobalValue *,32> roots;unsigned support=0,data=0;json::Array objects,supportNames;
  for(auto &f:*module)if(!f.isDeclaration()) {
    roots.push_back(&f);
    if(!required.count(f.getName().str())){++support;supportNames.push_back(f.getName().str());}
  }
  std::map<std::string,GlobalValue::LinkageTypes> linkage;
  for(auto &global:module->globals())if(!global.isDeclaration()) {
    if(owned(global)) {
      // Retain owned data for this source cut without adding a synthetic
      // executable use. Later per-CPU binding can replace its address with a
      // nonzero GEP, which is not a legal llvm.compiler.used member.
      linkage[global.getName().str()]=global.getLinkage();
      global.setLinkage(GlobalValue::ExternalLinkage);++data;
      objects.push_back(json::Object{{"name",global.getName().str()},
        {"unit",sourceUnit(global)},{"constant",global.isConstant()}});continue;
    }
    if(global.getName().starts_with("llvm."))continue;
    // Make unrelated source storage eligible for ordinary DCE, then restore
    // surviving declarations' original linkage. Never turn live Linux
    // storage into private module allocations as a compilation shortcut.
    linkage[global.getName().str()]=global.getLinkage();
    global.setLinkage(GlobalValue::InternalLinkage);
  }
  std::map<std::string,GlobalValue::LinkageTypes> aliasLinkage;
  for(auto &alias:module->aliases()) {
    auto *target=alias.getAliaseeObject();
    if(target && (owned(*target) || required.count(target->getName().str())))continue;
    // Outside aliases otherwise root unrelated image allocations. Keep an
    // alias only when an actual retained reference needs it; do not rewrite
    // such a reference or assume that a native alias has been registered.
    aliasLinkage[alias.getName().str()]=alias.getLinkage();
    alias.setLinkage(GlobalValue::InternalLinkage);
  }
  // The prepared image's used lists retain unrelated Linux registration
  // objects. A module must keep its own entries, not every image's compiler
  // retention root. Actual references from retained code/tables still keep
  // their dependencies alive through ordinary DCE.
  unsigned outsideRetention=0;
  removeFromUsedLists(*module,[&](Constant *value) {
    auto *object=dyn_cast<GlobalObject>(value->stripPointerCasts());
    bool keep=object && (required.count(object->getName().str()) || owned(*object));
    outsideRetention+=!keep;return !keep;
  });
  appendToCompilerUsed(*module,roots);
  ModuleAnalysisManager analyses;GlobalDCEPass().run(*module,analyses);
  for(auto &[name,kind]:linkage)if(auto *global=module->getNamedGlobal(name))global->setLinkage(kind);
  for(auto &[name,kind]:aliasLinkage)if(auto *alias=module->getNamedAlias(name))alias->setLinkage(kind);
  unsigned defined=0;for(auto &f:*module)defined+=!f.isDeclaration();
  if(verifyModule(*module,&errs()))return 6;
  std::error_code outputError;raw_fd_ostream output(argv[4],outputError);
  if(outputError)return 7;WriteBitcodeToFile(*module,output);
  outs()<<json::Value(json::Object{{"required",int64_t(required.size())},
    {"source_originals",int64_t(required.size())},{"source_support",support},
    {"support_functions",std::move(supportNames)},
    {"defined_functions",defined},{"owned_data",data},{"originals",std::move(originals)},
    {"outside_retention_roots_removed",outsideRetention},
    {"entry_requirements",std::move(entries)},{"owned_objects",std::move(objects)},
    {"output_emitted",true},{"verified",false},{"activated",false}})<<'\n';
}
