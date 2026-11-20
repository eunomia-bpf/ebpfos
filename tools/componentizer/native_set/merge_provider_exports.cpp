// SPDX-License-Identifier: GPL-2.0-only
// Merge generated exports using the owning unit's existing code and storage.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
#include <map>
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=5) {
    errs()<<"usage: merge-provider-exports OWNING_UNIT PROVIDER_UNIT EXPORT_NAMES OUTPUT_BC\n";return 2;
  }
  LLVMContext context;SMDiagnostic diagnostic;
  auto base=parseIRFile(argv[1],diagnostic,context),provider=parseIRFile(argv[2],diagnostic,context);
  if(!base || !provider){diagnostic.print(argv[0],errs());return 1;}
  std::ifstream input(argv[3]);if(!input)return 1;
  std::set<std::string> selected;std::string line;
  while(std::getline(input,line))if(!line.empty())selected.insert(line);
  std::set<Function *> dependencies;
  std::map<GlobalVariable *,GlobalVariable *> storage;
  std::set<Constant *> visited;
  auto inspect=[&](auto &&inspect,Constant *value)->void {
    if(!visited.insert(value).second)return;
    if(auto *f=dyn_cast<Function>(value)) {
      if(selected.count(f->getName().str()) || f->isIntrinsic())return;
      if(auto *original=base->getFunction(f->getName()))dependencies.insert(original);
      return;
    }
    if(auto *g=dyn_cast<GlobalVariable>(value)) {
      auto *original=base->getGlobalVariable(g->getName(),true);
      // LLVM uniques literal initializers in this shared context. Reuse an
      // existing address-insignificant byte array if its symbol was renamed.
      if(!original && g->hasInitializer() && g->isConstant() && g->hasGlobalUnnamedAddr())
        for(auto &candidate:base->globals())
          if(candidate.hasInitializer() && candidate.isConstant() && candidate.hasGlobalUnnamedAddr() &&
              candidate.getInitializer()==g->getInitializer()){original=&candidate;break;}
      if(original)storage[g]=original;
      return;
    }
    if(isa<GlobalValue>(value) || isa<BlockAddress>(value))return;
    for(auto &operand:value->operands())if(auto *constant=dyn_cast<Constant>(operand))inspect(inspect,constant);
  };
  for(auto &name:selected)if(auto *f=provider->getFunction(name))
    for(auto &i:instructions(f))for(auto &operand:i.operands())
      if(auto *constant=dyn_cast<Constant>(operand))inspect(inspect,constant);
  std::map<GlobalValue *,GlobalValue::LinkageTypes> linkage;
  size_t bodies=0,initializers=0;
  for(auto &f:*base)bodies+=!f.isDeclaration();
  for(auto &g:base->globals())initializers+=g.hasInitializer();
  for(auto *f:dependencies){linkage[f]=f->getLinkage();f->setLinkage(GlobalValue::ExternalLinkage);}
  for(auto &[g,original]:storage){linkage.emplace(original,original->getLinkage());original->setLinkage(GlobalValue::ExternalLinkage);}
  for(auto &f:*provider)if(!selected.count(f.getName().str())) {
    f.deleteBody();f.setLinkage(GlobalValue::ExternalLinkage);f.setComdat(nullptr);
  }
  for(auto &g:provider->globals()) {
    g.setInitializer(nullptr);g.setLinkage(GlobalValue::ExternalLinkage);g.setComdat(nullptr);
  }
  for(auto name:{"llvm.used","llvm.compiler.used"})if(auto *g=provider->getNamedGlobal(name))g->eraseFromParent();
  for(auto &[g,original]:storage)g->setName("__ebpfos_discarded_storage");
  std::map<GlobalVariable *,GlobalVariable *> declarations;
  for(auto &[g,original]:storage) {
    auto *&declaration=declarations[original];
    if(!declaration) {
      declaration=new GlobalVariable(*provider,original->getValueType(),original->isConstant(),
        GlobalValue::ExternalLinkage,nullptr,original->getName(),nullptr,original->getThreadLocalMode(),original->getAddressSpace());
      declaration->copyAttributesFrom(original);
    }
    g->replaceAllUsesWith(declaration);
  }
  for(auto &[g,original]:storage)g->eraseFromParent();
  provider->setModuleInlineAsm("");
  for(auto &alias:provider->aliases())alias.dropAllReferences();
  while(!provider->alias_empty())provider->alias_begin()->eraseFromParent();
  SmallVector<GlobalValue *> keep;
  for(auto &name:selected)if(auto *f=provider->getFunction(name)) {
    auto *entry=base->getFunction(name);
    if(!entry)entry=Function::Create(f->getFunctionType(),GlobalValue::ExternalLinkage,name,*base);
    keep.push_back(entry);
  }
  appendToCompilerUsed(*base,keep);
  if(Linker::linkModules(*base,std::move(provider),Linker::Flags::LinkOnlyNeeded))return 1;
  for(auto &[f,original]:linkage)f->setLinkage(original);
  std::error_code error;raw_fd_ostream output(argv[4],error);if(error)return 1;WriteBitcodeToFile(*base,output);
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"imported",keep.size()},
    {"original_callees",dependencies.size()},{"original_bodies_recorded",bodies},
    {"original_storage_references",storage.size()},{"original_initializers_recorded",initializers},
    {"refused",json::Array{}}}));return 0;
}
