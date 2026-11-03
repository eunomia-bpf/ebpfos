// SPDX-License-Identifier: GPL-2.0-only
// Host diagnostic; executable equivalence is not an in-place kernel proof.
#include "../../tools/componentizer/btf/source_return_types.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
using namespace llvm;
static std::string executable(Module &module) {
  auto copy = CloneModule(module); StripDebugInfo(*copy);
  for (auto it=copy->begin();it!=copy->end();) { auto &f=*it++; if(f.isDeclaration() && f.use_empty() && f.getName().starts_with("llvm.dbg.")) f.eraseFromParent(); }
  copy->setModuleIdentifier("fixture"); copy->setSourceFileName("fixture.c");
  std::string result; raw_string_ostream stream(result); copy->print(stream, nullptr);
  return result;
}
int main(int argc,char **argv) {
  if(argc != 2)return 2;
  LLVMContext context; SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print(argv[0],errs());return 1;}
  auto before=executable(*module);
  SmallVector<std::pair<DISubprogram *, Metadata *>> retained;
  for (auto &function:*module)
    if(auto *scope=function.getSubprogram())
      for(auto *node:scope->getRetainedNodes()) retained.emplace_back(scope,node);
  unsigned count=ebpfos::carrySourceReturnTypes(*module);
  errs()<<"carried="<<count<<" unchanged="<<(before == executable(*module))<<"\n";
  if(count != 1 || verifyModule(*module,&errs()) || before != executable(*module) ||
     ebpfos::carrySourceReturnTypes(*module) != 0) return 1;
  for(auto [scope,node]:retained) {
    bool found=false;for(auto *current:scope->getRetainedNodes()) found |= current==node;
    if(!found)return 1;
  }
  for(auto &function:*module)
    for(auto &instruction:instructions(function))
      if(auto *value=dyn_cast<DbgValueInst>(&instruction))
        if(value->getVariable()->getName()=="ebpfos.return") {
          if(function.getName()!="source_return" || !value->getVariable()->isArtificial() ||
             value->getVariable()->getArg()!=0) return 1;
        }
  outs()<<"actual struct-pointer call result carried once; executable instructions, attributes, guards and stores unchanged; idempotent; null, union and scalar returns excluded\n";
}
