// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic inventory of checked imports in a selected original cohort.
#include "tools/componentizer/native_set/call_witness.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include <fstream>
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3)return 2;std::ifstream file(argv[2]);std::set<std::string> roots;
 std::string line;while(std::getline(file,line))roots.insert(line);
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);if(!module)return 3;
 unsigned present=0;
 for(Function &function:*module)if(roots.count(function.getName().str())) {
  if(function.isDeclaration())return 4;++present;json::Array checked,remaining;
  for(Instruction &instruction:instructions(function))if(auto *call=dyn_cast<CallBase>(&instruction)) {
   auto *callee=call->getCalledFunction();if(!callee || callee->isIntrinsic())continue;
   auto *record=ebpfos::native_set::checkedNativeCall(*call);
   if(record)checked.push_back(cast<MDString>(record->getOperand(1))->getString().str());
   else remaining.push_back(callee->getName().str());
  }
  outs()<<json::Value(json::Object{{"function",function.getName().str()},
      {"checked",std::move(checked)},{"remaining",std::move(remaining)}})<<'\n';
 }
 return present==roots.size()?0:5;
}
