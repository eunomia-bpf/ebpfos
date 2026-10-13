// SPDX-License-Identifier: GPL-2.0-only
#include "initializer_references.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc<5)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=getLazyIRFileModule(argv[2],diagnostic,context);if(!module)return 2;
  if(auto error=module->materializeMetadata()) {errs()<<toString(std::move(error));return 2;}
  std::set<std::string> names;json::Array rows;
  for(int n=4;n<argc;++n) {
    auto *function=module->getFunction(argv[n]);if(!function)return 2;
    if(auto error=function->materialize()) {errs()<<toString(std::move(error));return 2;}
    names.insert(argv[n]);
    unsigned markers=0;
    for(auto &global:module->globals())
      if(global.hasInitializer() && global.getInitializer()->stripPointerCasts()==function &&
         ebpfos::native_set::retentionOnlyAddressability(global))++markers;
    rows.push_back(json::Object{{"function",function->getName()},
                               {"retention_only_markers",markers}});
  }
  auto removed=ebpfos::native_set::discardNativeAddressability(*module,argv[1],names);
  if(removed || !any_of(*module,[](auto &f){return f.isMaterializable();}))return 1;
  outs()<<formatv("{0:2}\n",json::Value(json::Object{
      {"selected",std::move(rows)}, {"lazy_source_removed",removed}}));
  if(StringRef(argv[3])=="control") {
    // Only the small generic test input is completed, never a canonical image.
    if(auto error=module->materializeAll()) {errs()<<toString(std::move(error));return 2;}
    SmallVector<std::pair<Instruction *,SmallVector<Value *,8>>,16> before;
    for(auto &function:*module)for(auto &instruction:instructions(function)) {
      SmallVector<Value *,8> operands;
      for(auto &operand:instruction.operands())operands.push_back(operand.get());
      before.push_back({&instruction,operands});
    }
    if(ebpfos::native_set::discardNativeAddressability(*module,argv[1],names)!=1)return 1;
    unsigned index=0;
    for(auto &function:*module)for(auto &instruction:instructions(function)) {
      if(index>=before.size() || before[index].first!=&instruction)return 1;
      auto &operands=before[index++].second;
      if(operands.size()!=instruction.getNumOperands())return 1;
      for(unsigned n=0;n<operands.size();++n)if(operands[n]!=instruction.getOperand(n))return 1;
    }
    if(index!=before.size() || verifyModule(*module,&errs()))return 1;
    outs()<<"lazy_then_complete_retention_cleanup PASS\n";
  }
  return 0;
}
