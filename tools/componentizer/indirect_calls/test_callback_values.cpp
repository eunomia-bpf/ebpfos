// SPDX-License-Identifier: GPL-2.0-only
// Inspect stored/observed values after actual constant callback lowering.
#include "../static_calls/pass.cpp"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=6)return 2;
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
  auto arrays=parseIRFile(argv[4],diagnostic,context);if(!arrays)return 2;
  auto *array=arrays->getNamedGlobal("array_caller.ops");if(!array)return 2;
  // A compiler-generated automatic array may lack a native VAR symbol.
  // Remove the symbol match, keeping its actual/formal BTF contract intact.
  array->setName("optimized_callback_array_without_var");
  auto *erased=arrays->getNamedGlobal("array_erased.ops");if(!erased)return 2;
  erased->setName("erased_callback_array_without_var");
  auto *mutableArray=arrays->getNamedGlobal("mutable_array");if(!mutableArray)return 2;
  mutableArray->setName("mutable_callback_array_without_var");
  {
    Analysis before(*arrays,argv[5],false);
    auto table=before.callbackTables.find(array);
    if(table==before.callbackTables.end() || table->second.variable || !table->second.readonly ||
       !table->second.values.unknown.empty() || table->second.values.targets.size()!=2 ||
       before.callbackTables.count(erased) || before.callbackTables.count(mutableArray))return 1;
  }
  // Conflicting native receiver contracts cannot type an optimized object.
  auto *arrayCaller=arrays->getFunction("array_caller");
  auto *incompatible=arrays->getFunction("incompatible_array");if(!incompatible)return 2;
  IRBuilder<> builder(&*arrayCaller->getEntryBlock().getFirstInsertionPt());
  auto *conflict=builder.CreateCall(incompatible,{array,builder.getInt32(0),
    ConstantPointerNull::get(PointerType::get(context,0))});
  {
    Analysis before(*arrays,argv[5],false);if(before.callbackTables.count(array))return 1;
  }
  conflict->eraseFromParent();
  setenv("EBPFOS_STATIC_CALL_BTF",argv[5],1);ModuleAnalysisManager manager;
  IndirectLower lower;lower.run(*arrays,manager);if(verifyModule(*arrays,&errs()))return 1;
  Function *arrayClone=nullptr;
  for(auto &i:instructions(arrayCaller))if(auto *call=dyn_cast<CallBase>(&i))
    if(auto *callee=function(call->getCalledOperand());callee && callee->hasFnAttribute("ebpfos.specialization.source"))
      arrayClone=callee;
  if(!arrayClone || arrayClone->arg_size()!=2 || !arrayClone->getMetadata("ebpfos.specialization.inputs") ||
     !arrayClone->getMetadata("ebpfos.specialization.objects"))return 1;
  unsigned arrayLoads=0,identityComparisons=0;Function *dispatch=nullptr;
  for(auto &i:instructions(arrayClone)) {
    if(auto *call=dyn_cast<CallBase>(&i)) {
      auto *callee=function(call->getCalledOperand());if(!callee && !call->isInlineAsm())return 1;
      if(callee && callee->getName().starts_with("__ebpfos_dispatch"))dispatch=callee;
    }
    arrayLoads+=isa<LoadInst>(i);
    if(auto *compare=dyn_cast<ICmpInst>(&i))for(auto &operand:compare->operands())
      if(auto *expression=dyn_cast<ConstantExpr>(operand);expression && expression->getOpcode()==Instruction::IntToPtr)
        ++identityComparisons;
  }
  std::set<std::string> arrayTargets;
  if(dispatch)for(auto &i:instructions(dispatch))if(auto *call=dyn_cast<CallBase>(&i))
    if(auto *callee=function(call->getCalledOperand());callee && !callee->isIntrinsic())arrayTargets.insert(callee->getName().str());
  if(!arrayLoads || !identityComparisons || arrayTargets!=std::set<std::string>{"target","other"})return 1;
  outs()<<"Immutable array without BTF VAR: native element contract, both dispatch targets, source loads/comparisons and owners retained; mutable/erased inputs refused: pass\n";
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
