// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_entry_convention.h"
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Transforms/Utils/Cloning.h>
namespace ebpfos::native_set {
// Arguments whose values never affect a constant body need no inferred
// transport. Still require the actual image's C signature and scalar result.
inline const llvm::ReturnInst *constantNativeBody(const llvm::Function &function) {
 using namespace llvm;
 if (function.size()!=1) return nullptr;
 const ReturnInst *result=nullptr;
 for (auto &instruction:function.front()) {
  if (isa<DbgInfoIntrinsic>(instruction)) continue;
  auto *ret=dyn_cast<ReturnInst>(&instruction);
  if (!ret || result) return nullptr;
  if (ret->getReturnValue() && !isa<ConstantInt>(ret->getReturnValue())) return nullptr;
  result=ret;
 }
 return result;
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
 ValueToValueMapTy map;auto *copy=CloneFunction(&source,map);
 if (!copy->getParent()) source.getParent()->getFunctionList().push_back(copy);
 bool equal=false;
 {
  LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager calls;ModuleAnalysisManager modules;
  PassBuilder builder;builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(calls);
  builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);
  builder.crossRegisterProxies(loops,functions,calls,modules);FunctionPassManager passes;
  if (auto error=builder.parsePassPipeline(passes,"sroa,mem2reg,instcombine,simplifycfg,dce")) consumeError(std::move(error));
  else {
   passes.run(*copy,functions);
   if (auto *candidate=constantNativeBody(*copy)) {
    auto *a=dyn_cast_or_null<ConstantInt>(ret->getReturnValue());
    auto *b=dyn_cast_or_null<ConstantInt>(candidate->getReturnValue());
    equal=(!a&&!b)||(a&&b&&a->getValue()==b->getValue());
   }
  }
 }
 copy->eraseFromParent();return equal;
}
}
