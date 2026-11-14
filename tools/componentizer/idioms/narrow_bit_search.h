// SPDX-License-Identifier: GPL-2.0-only
// Recover a low-byte binary search without guessing from a function name.
#pragma once
#include "shared_scalar_calls.h"
#include "../plan/koperation_binding.h"
#include "../plan/koperation_emitter.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/EarlyCSE.h"
namespace ebpfos {
inline unsigned lowerNarrowBitSearches(llvm::Module &module) {
  using namespace llvm;
  unsigned descriptor=koperation_data::descriptorId(module,"tzcnt64");
  if(!descriptor)return 0;
  SmallVector<std::pair<Function*,unsigned>,8> work;
  for(auto &function:module) {
    if(!shared_scalar_detail::pure(&function)||function.arg_size()!=1||
       !function.getArg(0)->getType()->isIntegerTy(64)||
       !(function.getReturnType()->isIntegerTy(32)||function.getReturnType()->isIntegerTy(64)))continue;
    unsigned nodes=0;for(auto &i:instructions(function))nodes+=!isa<DbgInfoIntrinsic>(i);
    if(nodes<10||nodes>128)continue;
    // For EACH low-seven-bit assignment, leave every higher bit arbitrary.
    // KnownBits must prove the complete result constant. This covers all
    // 2^64 inputs, rather than testing128 selected full-word values.
    auto *proof=Function::Create(FunctionType::get(function.getReturnType(),{Type::getInt64Ty(module.getContext())},false),GlobalValue::PrivateLinkage,"bit_search_proof",module);
    auto *block=BasicBlock::Create(module.getContext(),"entry",proof);
    PassBuilder passes;FunctionAnalysisManager analyses;LoopAnalysisManager loops;
    CGSCCAnalysisManager calls;ModuleAnalysisManager modules;
    passes.registerFunctionAnalyses(analyses);passes.registerLoopAnalyses(loops);
    passes.registerCGSCCAnalyses(calls);passes.registerModuleAnalyses(modules);
    passes.crossRegisterProxies(loops,analyses,calls,modules);
    bool valid=true;int increment=-1;
    for(unsigned low=0;low<128&&valid;++low) {
      IRBuilder<> builder(block);ValueToValueMapTy map;
      map[function.getArg(0)]=builder.CreateOr(builder.CreateAnd(proof->getArg(0),builder.getInt64(~127ULL)),builder.getInt64(low));
      Value *result=nullptr;
      for(auto &i:function.front()) {
        if(isa<DbgInfoIntrinsic>(i))continue;
        if(auto *ret=dyn_cast<ReturnInst>(&i)){result=map.lookup(ret->getReturnValue());if(!result)result=ret->getReturnValue();continue;}
        auto *copy=i.clone();copy->insertInto(block,block->end());map[&i]=copy;
        RemapInstruction(copy,map,RF_IgnoreMissingLocals|RF_NoModuleLevelChanges);
        copy->dropPoisonGeneratingFlags();copy->dropUnknownNonDebugMetadata();copy->setDebugLoc(DebugLoc());
      }
      builder.CreateRet(result);
      FunctionPassManager simplify;simplify.addPass(InstCombinePass());simplify.addPass(EarlyCSEPass());
      simplify.run(*proof,analyses);
      result=cast<ReturnInst>(block->getTerminator())->getReturnValue();
      auto bits=computeKnownBits(result,module.getDataLayout(),32);
      analyses.invalidate(*proof,PreservedAnalyses::none());
      unsigned expected=low?llvm::countr_zero(uint32_t(low)):7;
      if(!bits.isConstant())valid=false;
      else {uint64_t actual=bits.getConstant().getZExtValue();int delta=actual==expected?0:actual==expected+1?1:-1;if(delta<0||(increment>=0&&delta!=increment))valid=false;else increment=delta;}
      // Reuse a single proof block; none of these instructions escape.
      for(auto &i:llvm::reverse(*block))i.dropAllReferences();
      while(!block->empty())block->back().eraseFromParent();
    }
    proof->eraseFromParent();
    if(valid&&increment>=0)work.push_back({&function,unsigned(increment)});
  }
  unsigned inlined=0;
  for(auto [function,increment]:work) {
    for(auto &bb:*function)bb.dropAllReferences();
    while(!function->empty())function->back().eraseFromParent();
    IRBuilder<> builder(BasicBlock::Create(module.getContext(),"entry",function));
    if(auto *scope=function->getSubprogram())builder.SetCurrentDebugLocation(DILocation::get(module.getContext(),scope->getLine(),0,scope));
    auto *word=builder.CreateFreeze(function->getArg(0));
    word=builder.CreateOr(builder.CreateAnd(word,builder.getInt64(127)),builder.getInt64(128));
    Value *count=koperation_data::emitSourceMemoryFreeKoperation(builder,descriptor,descriptor,{word},64,true);
    if(increment)count=builder.CreateAdd(count,builder.getInt64(1));
    count=builder.CreateZExtOrTrunc(count,function->getReturnType());builder.CreateRet(count);
    SmallVector<CallBase*,8> calls;
    for(auto *user:function->users())if(auto *call=dyn_cast<CallBase>(user))if(call->getCalledFunction()==function&&!call->isMustTailCall())calls.push_back(call);
    for(auto *call:calls){InlineFunctionInfo info;if(InlineFunction(*call,info).isSuccess())++inlined;}
    errs()<<"narrow_bit_search "<<function->getName()<<" increment="<<increment<<'\n';
  }
  if(!work.empty())errs()<<"narrow_bit_search_inlined "<<inlined<<'\n';
  return work.size();
}
struct SharedScalarCalls : llvm::PassInfoMixin<SharedScalarCalls> {
 llvm::PreservedAnalyses run(llvm::Module &module,llvm::ModuleAnalysisManager &) {
  unsigned changed=shareScalarCalls(module);changed+=lowerNarrowBitSearches(module);
  return changed?llvm::PreservedAnalyses::none():llvm::PreservedAnalyses::all();
 }
};
}
