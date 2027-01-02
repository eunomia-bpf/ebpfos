// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "native_entry_convention.h"
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/InstIterator.h>
#include <set>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Transforms/Utils/Cloning.h>
namespace ebpfos::native_set {
// A pure constant body can leave its result in callers despite noinline.
// ABI users still check the actual image signature and scalar result below.
inline const llvm::ReturnInst *constantNativeBody(const llvm::Function &function) {
 using namespace llvm;
 if (function.size()!=1) return nullptr;
 const ReturnInst *result=nullptr;
 for (auto &instruction:function.front()) {
  if (isa<DbgInfoIntrinsic>(instruction)) continue;
  auto *ret=dyn_cast<ReturnInst>(&instruction);
  if (!ret || result) return nullptr;
  if (ret->getReturnValue() && (!isa<Constant>(ret->getReturnValue()) ||
      isa<UndefValue>(ret->getReturnValue()) || isa<PoisonValue>(ret->getReturnValue()))) return nullptr;
  result=ret;
 }
 return result;
}
// Analyze a temporary body through the same upstream local simplification
// used for Native ABI comparison. Never change the supplied compiler input.
template<class Inspect>
inline bool inspectSimplifiedNativeBody(llvm::Function &source,Inspect inspect) {
 using namespace llvm;
 ValueToValueMapTy map;auto *copy=CloneFunction(&source,map);
 if (!copy->getParent()) source.getParent()->getFunctionList().push_back(copy);
 bool result=false;
 {
  LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager calls;ModuleAnalysisManager modules;
  PassBuilder builder;builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(calls);
  builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);
  builder.crossRegisterProxies(loops,functions,calls,modules);FunctionPassManager passes;
  if (auto error=builder.parsePassPipeline(passes,"sroa,mem2reg,instcombine<no-verify-fixpoint>,simplifycfg,dce")) consumeError(std::move(error));
  else {passes.run(*copy,functions);result=inspect(*copy);}
 }
 copy->eraseFromParent();return result;
}
// LLVM can replace a call result with a constant or an incoming argument,
// even when the call was never inlined or has disappeared completely.
inline bool copiedNativeResult(llvm::Function &function,
 std::set<const llvm::Function *> *targets=nullptr,
 const std::set<const llvm::Function *> *definitions=nullptr) {
 using namespace llvm;
 if(function.isDeclaration())return false;
 auto collect=[&](const Function &body) {
  bool indirect=false;
  for(auto &instruction:instructions(body))if(auto *call=dyn_cast<CallBase>(&instruction)) {
   auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
   if(!callee) {indirect=true;continue;}
   auto *original=callee==&body?&function:callee;
   if(targets&&(definitions?definitions->count(original):!callee->isDeclaration()))targets->insert(original);
  }
  return indirect;
 };
 auto known=[&](const Function &body) {
  if(!function.hasExactDefinition()||body.getReturnType()->isVoidTy())return false;
  const Value *value=nullptr;bool returned=false;
  for(auto &block:body)if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator())) {
   auto *candidate=ret->getReturnValue();
   if(!candidate||(!isa<Constant>(candidate)&&!isa<Argument>(candidate))||
      isa<UndefValue>(candidate)||isa<PoisonValue>(candidate))return false;
   if(returned&&value!=candidate)return false;
   returned=true;value=candidate;
  }
  return returned;
 };
 // Retain raw edges even if simplification erases a call. Conversely, a
 // constant-table load may become a direct call only in the temporary body.
 bool indirect=collect(function),result=known(function);
 if(!indirect&&(result||!function.hasExactDefinition()||function.getReturnType()->isVoidTy()))return result;
 return inspectSimplifiedNativeBody(function,[&](const Function &copy) {
  collect(copy);return result||known(copy);
 });
}
inline bool constantSignature(llvm::Function &function) {
 using namespace llvm;
 auto *scope=function.getSubprogram();auto *signature=scope?scope->getType():nullptr;
 if (!signature || function.arg_size()>6 || signature->getTypeArray().size()!=function.arg_size()+1 ||
     (signature->getCC() && signature->getCC()!=dwarf::DW_CC_normal)) return false;
 auto types=signature->getTypeArray();
 if (!NativeEntryConvention::sourceRegister(function.getReturnType(),dyn_cast_or_null<DIType>(types[0]))) return false;
 for (auto &arg:function.args())
  if (!NativeEntryConvention::sourceRegister(arg.getType(),dyn_cast_or_null<DIType>(types[arg.getArgNo()+1]))) return false;
 return true;
}
inline bool constantNativeEntry(llvm::Function &source,llvm::Module *image,llvm::StringRef name={}) {
 using namespace llvm;
 if (!image) return false;
 auto *native=image->getFunction(name.empty()?source.getName():name);
 auto *ret=native?constantNativeBody(*native):nullptr;
 if (!ret || source.getCallingConv()!=CallingConv::C || native->getCallingConv()!=CallingConv::C ||
     source.isVarArg() || source.getAddressSpace() || source.getFunctionType()!=native->getFunctionType() ||
     !constantSignature(source) || !constantSignature(*native)) return false;
 auto *type=source.getReturnType();
 if (!type->isVoidTy() && (!type->isIntegerTy() || type->getIntegerBitWidth()>64)) return false;
 Triple triple(source.getParent()->getTargetTriple());
 if (triple.getArch()!=Triple::x86_64 || !triple.isOSLinux() || source.getParent()->getDataLayout().getPointerSizeInBits()!=64) return false;
 for (auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg}) {
  if (source.hasRetAttribute(kind)!=native->hasRetAttribute(kind)) return false;
  for (unsigned i=0;i<source.arg_size();++i)
   if (source.hasParamAttribute(i,kind)!=native->hasParamAttribute(i,kind)) return false;
 }
 for (auto &arg:source.args())
  for (auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
       Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
   if (arg.hasAttribute(kind)) return false;
 return inspectSimplifiedNativeBody(source,[&](const Function &copy) {
  auto *candidate=constantNativeBody(copy);if(!candidate)return false;
  auto *a=dyn_cast_or_null<ConstantInt>(ret->getReturnValue());
  auto *b=dyn_cast_or_null<ConstantInt>(candidate->getReturnValue());
  return (!ret->getReturnValue()&&!candidate->getReturnValue())||(a&&b&&a->getValue()==b->getValue());
 });
}
}
