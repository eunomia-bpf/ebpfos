// SPDX-License-Identifier: GPL-2.0-only
// Inspect stored/observed values after actual constant callback lowering.
#include "../static_calls/pass.cpp"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
  auto *target=module->getFunction("target");auto *saved=module->getNamedGlobal("saved");
  if(!target || !saved)return 2;
  auto source=parseIRFile(argv[2],diagnostic,context);if(!source)return 2;
  auto *flow=source->getFunction("singleton_flow");if(!flow)return 2;
  unsigned sourceLoads=0;
  for(auto &instruction:instructions(flow))if(auto *call=dyn_cast<CallBase>(&instruction))
    if(auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()))
      sourceLoads+=callee->getName()=="store_and_invoke" && call->arg_size()==2 &&
        isa<LoadInst>(call->getArgOperand(0));
  auto *privateSource=source->getFunction("private_saved_and_invoke");if(!privateSource)return 2;
  Flow originalInputs;
  {
    Analysis before(*source,argv[3],false);
    if(!before.closedInputs(privateSource))return 1;
    originalInputs=before.flow(privateSource->getArg(0));
    if(!originalInputs.unknown.empty() || originalInputs.targets.size()!=2)return 1;
  }
  CallbackSpecialize specialization;specialization.run(*source,argv[3]);
  Analysis after(*source,argv[3],false);
  auto &restored=after.flow(privateSource->getArg(0));
  if(!after.callers[privateSource].empty() || after.effectCallers[privateSource].size()!=2 ||
     !after.closedInputs(privateSource) || restored.targets!=originalInputs.targets ||
     restored.unknown!=originalInputs.unknown || restored.null!=originalInputs.null)return 1;
  auto *open=source->getFunction("optional_invoke");
  if(!open || after.closedInputs(open) || !after.flow(open->getArg(0)).unknown.count("parameter_flow"))return 1;
  // Physical calls and source effects are separate. The reduced call's x
  // maps to the original second argument, while fn comes from its bound value.
  for(auto *call:after.effectCallers[privateSource]) {
    if(!isa<Function>(after.actualArgument(call,privateSource->getArg(0))) ||
       after.actualArgument(call,privateSource->getArg(1))!=call->getArgOperand(0))return 1;
  }
  outs()<<"Redirected private registration inputs retained; public inputs stay open; reduced actual positions preserved: pass\n";
  unsigned stores=0,nullStores=0,observations=0;
  for(auto &function:*module)for(auto &instruction:instructions(function)) {
    if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      stores+=store->getValueOperand()->stripPointerCastsAndAliases()==target &&
        store->getPointerOperand()->stripPointerCastsAndAliases()==saved;
      nullStores+=isa<ConstantPointerNull>(store->getValueOperand()) &&
        store->getPointerOperand()->stripPointerCastsAndAliases()==saved;
    }
    if(auto *cast=dyn_cast<PtrToIntInst>(&instruction))
      observations+=cast->getOperand(0)->stripPointerCastsAndAliases()==target;
    for(auto &operand:instruction.operands())if(auto *expression=dyn_cast<ConstantExpr>(operand))
      observations+=expression->getOpcode()==Instruction::PtrToInt &&
        expression->getOperand(0)->stripPointerCastsAndAliases()==target;
  }
  outs()<<json::Value(json::Object{{"code_pointer_stores",stores},{"null_pointer_stores",nullStores},
    {"code_address_observations",observations},{"source_loaded_callback",sourceLoads}})<<'\n';
  return stores && nullStores && observations && sourceLoads ? 0 : 1;
}
