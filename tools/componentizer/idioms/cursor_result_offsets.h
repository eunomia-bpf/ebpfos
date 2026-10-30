// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_byte_arguments.h"
#include "../debug_linkage.h"
#include "../abi/native_pointer_results.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"

namespace ebpfos {
// A closed direct-call writer returning a view of one input object can return
// its byte offset instead. Callers reconstruct the original pointer from that
// same actual argument. Compute the offset from source indices and control
// flow, never by subtracting pointer registers. This is a physical call ABI;
// logical source types, memory operations, and pointer identity are retained.
// Every body and caller still requires stock verification. In particular no
// range is assumed for an independently verified callee's scalar result.
inline unsigned lowerCursorResultOffsets(llvm::Module &module) {
  using namespace llvm;
  if (nativePointerResults(module)) return 0;
  const auto &layout=module.getDataLayout();
  if(layout.getPointerSizeInBits(0)!=64 || layout.getIndexSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0))return 0;
  SmallVector<Function *,16> functions;
  for(Function &function:module)functions.push_back(&function);
  unsigned changed=0;
  for(Function *old:functions) {
    if(old->isDeclaration() || old->isInterposable() || old->isVarArg() ||
        !old->getReturnType()->isPointerTy() || old->getReturnType()->getPointerAddressSpace() ||
        old->isUsedByMetadata())continue;
    auto *scope=old->getSubprogram();
    if(!scope || !scope->getType() || scope->getType()->getTypeArray().size()!=old->arg_size()+1)continue;
    SmallVector<CallInst *,8> calls;
    bool closed=true;
    for(Use &use:old->uses()) {
      auto *call=dyn_cast<CallInst>(use.getUser());
      if(!call || !call->isCallee(&use) || call->getCalledFunction()!=old ||
          call->getFunctionType()!=old->getFunctionType() || call->hasOperandBundles() ||
          call->isMustTailCall()) {closed=false;break;}
      calls.push_back(call);
    }
    if(!closed)continue;
    SmallVector<ReturnInst *,8> returns;
    for(Instruction &instruction:instructions(old))
      if(auto *ret=dyn_cast<ReturnInst>(&instruction))returns.push_back(ret);
    if(returns.empty())continue;
    Argument *root=nullptr;uint64_t bytes=0;
    for(Argument &argument:old->args()) {
      auto extent=writableByteExtent(argument,scalarArgumentSource(argument));
      if(!extent)continue;
      bool same=llvm::all_of(returns,[&](ReturnInst *ret) {
        auto offset=joinedWriterOffsets(ret->getReturnValue(),argument,layout);
        return offset && offset->low>=0 && uint64_t(offset->high)<=extent;
      });
      if(same) {root=&argument;bytes=extent;break;}
    }
    if(!root)continue;
    // Mirrors precisely the graph accepted by joinedWriterOffsets, including
    // loop PHIs. Memoize a PHI before following its backedges.
    DenseMap<Value *,Value *> offsets;
    auto *word=Type::getInt64Ty(module.getContext());
    offsets[root]=ConstantInt::get(word,0);
    auto emit=[&](auto &&self,Value *value)->Value * {
      if(auto found=offsets.find(value);found!=offsets.end())return found->second;
      auto *instruction=cast<Instruction>(value);
      if(auto *phi=dyn_cast<PHINode>(instruction)) {
        auto *offset=PHINode::Create(word,phi->getNumIncomingValues(),"cursor.offset",phi);
        offsets[value]=offset;
        for(unsigned i=0;i<phi->getNumIncomingValues();++i)
          offset->addIncoming(self(self,phi->getIncomingValue(i)),phi->getIncomingBlock(i));
        return offset;
      }
      IRBuilder<> builder(instruction);builder.SetCurrentDebugLocation(instruction->getDebugLoc());
      Value *offset=nullptr;
      if(auto *gep=dyn_cast<GetElementPtrInst>(instruction)) {
        MapVector<Value *,APInt> indices;APInt constant(64,0);
        bool collected=gep->collectOffset(layout,64,indices,constant);
        assert(collected && "previously analyzed cursor GEP");(void)collected;
        offset=builder.CreateAdd(self(self,gep->getPointerOperand()),ConstantInt::get(word,constant));
        for(auto &[index,scale]:indices)
          offset=builder.CreateAdd(offset,builder.CreateMul(builder.CreateSExtOrTrunc(index,word),
              ConstantInt::get(word,scale)),"cursor.offset");
      } else if(auto *cast=dyn_cast<BitCastInst>(instruction))offset=self(self,cast->getOperand(0));
      else {
        auto *select=llvm::cast<SelectInst>(instruction);
        offset=builder.CreateSelect(select->getCondition(),self(self,select->getTrueValue()),
            self(self,select->getFalseValue()),"cursor.offset");
      }
      offsets[value]=offset;return offset;
    };
    SmallVector<Value *,8> results;
    for(ReturnInst *ret:returns)results.push_back(emit(emit,ret->getReturnValue()));
    auto attributes=[&](AttributeList original) {
      SmallVector<AttributeSet,8> parameters;
      for(unsigned i=0;i<old->arg_size();++i) {
        AttrBuilder parameter(module.getContext(),original.getParamAttrs(i));
        parameter.removeAttribute(Attribute::Returned);
        parameters.push_back(AttributeSet::get(module.getContext(),parameter));
      }
      AttrBuilder result(module.getContext());
      if(original.hasRetAttr(Attribute::NoUndef))result.addAttribute(Attribute::NoUndef);
      return AttributeList::get(module.getContext(),original.getFnAttrs(),
          AttributeSet::get(module.getContext(),result),parameters);
    };
    SmallVector<Type *,8> parameters;
    for(Argument &argument:old->args())parameters.push_back(argument.getType());
    auto *next=Function::Create(FunctionType::get(word,parameters,false),old->getLinkage(),
        old->getAddressSpace(),"",&module);
    next->copyAttributesFrom(old);next->setAttributes(attributes(old->getAttributes()));
    SmallVector<std::pair<unsigned,MDNode *>,8> metadata;
    old->getAllMetadata(metadata);
    for(auto [kind,node]:metadata)next->setMetadata(kind,node);
    if(!next->getMetadata("ebpfos.source.value-abi"))
      next->setMetadata("ebpfos.source.value-abi",MDNode::get(module.getContext(),{scope->getType()}));
    unsigned index=root->getArgNo();
    next->addFnAttr("ebpfos.cursor.result",std::to_string(index));
    next->takeName(old);next->splice(next->begin(),old);
    for(Argument &argument:old->args()) {
      auto *replacement=next->getArg(argument.getArgNo());replacement->takeName(&argument);
      argument.replaceAllUsesWith(replacement);
    }
    for(unsigned i=0;i<returns.size();++i) {
      IRBuilder<> builder(returns[i]);builder.SetCurrentDebugLocation(returns[i]->getDebugLoc());
      builder.CreateRet(results[i]);returns[i]->eraseFromParent();
    }
    DIBuilder debug(module,true);
    auto signature=scope->getType()->getTypeArray();
    SmallVector<Metadata *,8> types(signature.begin(),signature.end());
    types[0]=debug.createBasicType("__ebpfos_cursor_offset",64,dwarf::DW_ATE_unsigned);
    auto *revised=MDNode::replaceWithDistinct(scope->clone());
    rebaseDebugSubprogram(*next,revised);
    revised->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(types)));
    old->setSubprogram(nullptr);debug.finalize();
    for(CallInst *call:calls) {
      IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
      SmallVector<Value *,8> values(call->args());
      auto *replacement=builder.CreateCall(next,values,"cursor.result");
      replacement->setCallingConv(call->getCallingConv());
      replacement->setAttributes(attributes(call->getAttributes()));
      replacement->setDebugLoc(call->getDebugLoc());
      replacement->copyMetadata(*call);
      Value *pointer=builder.CreateGEP(builder.getInt8Ty(),values[index],replacement,"cursor.view");
      call->replaceAllUsesWith(pointer);call->eraseFromParent();
    }
    assert(old->use_empty());old->eraseFromParent();++changed;
    errs()<<"CURSOR_RESULT_ABI "<<next->getName()<<" argument="<<index<<" bytes="<<bytes<<'\n';
  }
  return changed;
}
} // namespace ebpfos
