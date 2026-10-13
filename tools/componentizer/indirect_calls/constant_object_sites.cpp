// SPDX-License-Identifier: GPL-2.0-only
// Read-only candidate census; an underlying object is not a closed value flow.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <set>
using namespace llvm;
static bool callableInitializer(const Constant *value,SmallPtrSetImpl<const Constant *> &seen) {
  if(!seen.insert(value).second)return false;
  if(isa<Function>(value->stripPointerCastsAndAliases()))return true;
  if(isa<GlobalValue>(value))return false;
  for(auto &operand:value->operands())if(auto *constant=dyn_cast<Constant>(operand))
    if(callableInitializer(constant,seen))return true;
  return false;
}
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print("constant-object-sites",errs());return 1;}
  json::Array rows;
  for(auto &caller:*module)for(auto &instruction:instructions(caller)) {
    auto *call=dyn_cast<CallInst>(&instruction);
    auto *callee=call ? dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()) : nullptr;
    if(!callee || callee->isDeclaration() || call->hasOperandBundles())continue;
    for(unsigned index=0;index<call->arg_size();++index) {
      auto *actual=call->getArgOperand(index);
      if(!actual->getType()->isPointerTy() || isa<GlobalValue>(actual->stripPointerCastsAndAliases()))continue;
      SmallVector<const Value *,8> objects;getUnderlyingObjects(actual,objects);
      bool complete=!objects.empty();json::Array names;
      for(auto *object:objects) {
        auto *global=dyn_cast<GlobalVariable>(object);
        if(!global || !global->isConstant() || !global->hasDefinitiveInitializer() ||
           global->isExternallyInitialized() || global->isThreadLocal()) {complete=false;break;}
        SmallPtrSet<const Constant *,32> seen;
        if(!callableInitializer(global->getInitializer(),seen)) {complete=false;break;}
        names.push_back(global->getName());
      }
      if(!complete)continue;
      rows.push_back(json::Object{{"caller",caller.getName()},{"callee",callee->getName()},
        {"argument",index},{"opcode",isa<Instruction>(actual) ? cast<Instruction>(actual)->getOpcodeName() : "constant"},
        {"objects",std::move(names)},{"closed",false}});
    }
  }
  outs()<<formatv("{0:2}\n",json::Value(std::move(rows)));
}
