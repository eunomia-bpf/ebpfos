// SPDX-License-Identifier: GPL-2.0-only
// One arithmetic family; genuine native symbol bits, not kernel execution.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/Module.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Support/FileSystem.h"
#include <optional>
#include <map>
#include <functional>
using namespace llvm;
static Function *function(Value *v){return dyn_cast<Function>(v->stripPointerCastsAndAliases());}
#include "encoded_references.h"
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 LLVMContext context;Module module("encoded-native-reference-arithmetic",context);
 module.setTargetTriple("x86_64-unknown-linux-gnu");module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
 auto *word=Type::getInt64Ty(context);auto *i32=Type::getInt32Ty(context);
 auto leaf=[&](StringRef name,uint64_t result){
  auto *f=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,name,module);
  IRBuilder<> b(BasicBlock::Create(context,"entry",f));b.CreateRet(b.getInt64(result));return f;};
 auto *left=leaf("native_left",7),*right=leaf("native_right",11);
 std::map<Function *,Function *> getters;
 for(auto *target:{left,right}) {
  auto *g=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,"get_"+target->getName(),module);
  IRBuilder<> b(BasicBlock::Create(context,"entry",g));b.CreateRet(b.CreatePtrToInt(target,word));getters[target]=g;
 }
 SmallVector<Constant *,8> expressions{
  ConstantExpr::getPtrToInt(left,word),ConstantExpr::getPtrToInt(left,i32),
  ConstantExpr::getSub(ConstantExpr::getPtrToInt(left,word),ConstantExpr::getPtrToInt(right,word)),
  ConstantExpr::getTrunc(ConstantExpr::getSub(ConstantExpr::getPtrToInt(left,word),ConstantExpr::getPtrToInt(right,word)),i32),
  ConstantExpr::getSub(ConstantInt::get(word,0),ConstantExpr::getPtrToInt(left,word)),
  ConstantExpr::getTrunc(ConstantExpr::getSub(ConstantExpr::getPtrToInt(left,word),ConstantInt::get(word,12345)),i32)};
 unsigned checks=0;
 auto check=[&](bool okay){++checks;if(!okay){errs()<<"failed control "<<checks<<'\n';std::exit(1);}};
 for(unsigned n=0;n<expressions.size();++n)for(unsigned phiCase=0;phiCase<2;++phiCase) {
  unsigned id=n*2+phiCase;
  auto *original=Function::Create(FunctionType::get(word,{word},false),GlobalValue::ExternalLinkage,"before_"+Twine(id),module);
  IRBuilder<> b(BasicBlock::Create(context,"entry",original));Value *bits=expressions[n];
  if(phiCase) {
   auto *other=BasicBlock::Create(context,"other",original),*join=BasicBlock::Create(context,"join",original);
   auto *select=b.CreateSwitch(b.CreateTrunc(original->getArg(0),i32),other,2);
   select->addCase(b.getInt32(0),join);select->addCase(b.getInt32(1),join);
   auto *entry=b.GetInsertBlock();b.SetInsertPoint(other);b.CreateBr(join);b.SetInsertPoint(join);
   auto *phi=b.CreatePHI(bits->getType(),3);phi->addIncoming(bits,entry);phi->addIncoming(bits,entry);phi->addIncoming(bits,other);bits=phi;
  }
  b.CreateRet(b.CreateXor(original->getArg(0),b.CreateZExtOrTrunc(bits,word)));
  ValueToValueMapTy mapping;auto *candidate=CloneFunction(original,mapping);candidate->setName("after_"+Twine(id));
  SmallVector<EncodedFunctionReference,8> plans;
  for(auto &block:*candidate)for(auto &inst:block)for(auto &use:inst.operands())
   if(auto plan=EncodedFunctionReference::get(use))plans.push_back(*plan);
  check(plans.size()==(phiCase ? 2U:1U));
  for(auto &plan:plans)check(plan.replace(getters));
  check(!verifyFunction(*candidate,&errs()));
 }
 // A two-symbol expression is atomic when the second getter is unavailable.
 auto *negative=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,"missing",module);
 IRBuilder<> b(BasicBlock::Create(context,"entry",negative));auto *ret=b.CreateRet(expressions[2]);
 auto plan=EncodedFunctionReference::get(ret->getOperandUse(0));check(bool(plan));
 auto count=negative->getInstructionCount();auto partial=getters;partial.erase(right);
 check(!plan->replace(partial) && ret->getOperand(0)==expressions[2] && negative->getInstructionCount()==count);
 // Reject a malformed getter and leave the complete source expression intact.
 auto wrong=getters;
 auto *bad=Function::Create(FunctionType::get(i32,false),GlobalValue::ExternalLinkage,"bad_getter",module);
 wrong[left]=bad;check(!plan->replace(wrong) && negative->getInstructionCount()==count);
 auto *data=new GlobalVariable(module,word,false,GlobalValue::ExternalLinkage,nullptr,"native_data");
 ret->setOperand(0,ConstantExpr::getPtrToInt(data,word));check(!EncodedFunctionReference::get(ret->getOperandUse(0)));
 ret->setOperand(0,expressions[0]);
 auto layout=module.getDataLayout();module.setDataLayout("e-p:32:32-i64:64");check(!EncodedFunctionReference::get(ret->getOperandUse(0)));module.setDataLayout(layout);
 auto *assembly=InlineAsm::get(FunctionType::get(Type::getVoidTy(context),{word},false),"","i",true);
 b.SetInsertPoint(ret);auto *call=b.CreateCall(assembly,{expressions[0]});check(!EncodedFunctionReference::get(call->getArgOperandUse(0)));
 // The rejected immediate has been checked as IR; it is not a portable
 // x86 PIC operand and is outside the executable arithmetic family.
 call->eraseFromParent();
 auto *consumer=Function::Create(FunctionType::get(Type::getVoidTy(context),{word},false),GlobalValue::ExternalLinkage,"consume",module);
 OperandBundleDef bundle("source.control",SmallVector<Value *,1>{b.getInt32(1)});
 auto *bundled=CallInst::Create(consumer->getFunctionType(),consumer,{expressions[0]},{bundle},"",ret);
 check(!EncodedFunctionReference::get(bundled->getArgOperandUse(0)));bundled->eraseFromParent();
 // No-wrap flags are copied, rather than silently changing source poison.
 auto *flagged=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,"flagged",module);
 b.SetInsertPoint(BasicBlock::Create(context,"entry",flagged));
 auto *flags=ConstantExpr::getSub(ConstantExpr::getPtrToInt(left,word),ConstantExpr::getPtrToInt(right,word),true,true);
 auto *end=b.CreateRet(flags);auto flaggedPlan=EncodedFunctionReference::get(end->getOperandUse(0));
 check(flaggedPlan && flaggedPlan->replace(getters));
 auto *difference=dyn_cast<BinaryOperator>(end->getOperand(0));
 check(difference && difference->hasNoUnsignedWrap() && difference->hasNoSignedWrap());
 check(!verifyModule(module,&errs()));
 std::error_code error;raw_fd_ostream out(argv[1],error);if(error)return 2;WriteBitcodeToFile(module,out);
 outs()<<"families=12 controls="<<checks<<"\n";
}
