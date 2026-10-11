// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "../component_link/parameter_debug.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"

namespace ebpfos {
// A finite choice of source argument or fixed symbol addresses is a scalar result ABI.
// Decode at every direct caller using the same actual arguments/symbol offsets;
// never convert the selector to an address or infer a pointee from its bits.
inline unsigned lowerFiniteSymbolResults(llvm::Module &module) {
  using namespace llvm;
  const auto &layout=module.getDataLayout();
  if(layout.getPointerSizeInBits(0)!=64 || layout.isNonIntegralAddressSpace(0))return 0;
  SmallVector<Function *,16> functions;
  for(Function &function:module)functions.push_back(&function);
  unsigned changed=0;
  for(Function *old:functions) {
    auto *scope=old->getSubprogram();
    if(old->isDeclaration() || old->isInterposable() || old->isVarArg() ||
        // LLVM's private fast convention already excludes native C/assembly
        // entry points. Their callers need a separate result-ABI adaptation;
        // an empty LLVM use list is not evidence that assembly never calls them.
        old->getCallingConv()!=CallingConv::Fast ||
        old->hasFnAttribute(Attribute::Naked) || old->hasFnAttribute(Attribute::AllocSize) ||
        !old->getReturnType()->isPointerTy() || old->getReturnType()->getPointerAddressSpace() ||
        old->isUsedByMetadata() || !scope || !scope->getType() ||
        scope->getType()->getTypeArray().size()!=old->arg_size()+1)continue;
    if(!component_link::parameterTypeMatches(
        dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[0]),old->getReturnType(),layout))continue;
    SmallVector<CallInst *,8> calls;
    bool closed=true;
    for(Use &use:old->uses()) {
      auto *call=dyn_cast<CallInst>(use.getUser());
      if(!call || !call->isCallee(&use) || call->getCalledFunction()!=old ||
          call->getFunctionType()!=old->getFunctionType() || call->isMustTailCall() ||
          call->getCallingConv()!=old->getCallingConv() || call->getMetadata("ebpfos.binding") ||
          call->hasOperandBundles()) {closed=false;break;}
      calls.push_back(call);
    }
    if(!closed || any_of(instructions(old),[](Instruction &instruction) {
          auto *call=dyn_cast<CallBase>(&instruction);return call && call->isMustTailCall();
        }))continue;
    SmallVector<ReturnInst *,8> returns;
    SmallVector<Value *,16> symbols;
    SmallPtrSet<Value *,32> seen;
    auto inspect=[&](auto &&self,Value *value)->bool {
      if(!seen.insert(value).second)return true;
      if(auto *argument=dyn_cast<Argument>(value)) {
        // Decode the original actual argument at the caller. This does not
        // rebuild an address or add trust, extent, nullability or write facts.
        // Byval/sret and other special input storage have separate ABIs.
        if(argument->getParent()!=old || !argument->getType()->isPointerTy() ||
            argument->getType()->getPointerAddressSpace() || argument->hasByValAttr() ||
            argument->hasStructRetAttr() || argument->hasInAllocaAttr() ||
            argument->hasPreallocatedAttr() || any_of(calls,[&](CallInst *call) {
              unsigned index=argument->getArgNo();
              return call->paramHasAttr(index,Attribute::ByVal) ||
                  call->paramHasAttr(index,Attribute::StructRet) ||
                  call->paramHasAttr(index,Attribute::InAlloca) ||
                  call->paramHasAttr(index,Attribute::Preallocated);
            }))return false;
        if(!is_contained(symbols,value))symbols.push_back(value);
        return true;
      }
      if(auto *constant=dyn_cast<Constant>(value)) {
        if(!isa<ConstantPointerNull>(constant)) {
          APInt offset(64,0);
          auto *root=dyn_cast<GlobalVariable>(constant->stripAndAccumulateConstantOffsets(layout,offset,false));
          // Selecting a fixed address does not inspect or freeze its contents.
          // Mutable objects keep the same storage and caller reads/writes;
          // runtime pointer loads still cannot become selector leaves.
          if(!root || !root->hasInitializer() || root->isInterposable() ||
              root->isThreadLocal() || root->getAddressSpace() ||
              root->getMetadata("ebpfos.percpu.symbol") || root->getSection().contains(".data..percpu") ||
              root->getName().empty() || !root->getValueType()->isSized())return false;
          auto size=layout.getTypeAllocSize(root->getValueType());
          if(size.isScalable() || offset.isNegative() || offset.ugt(size.getFixedValue()))return false;
        }
        if(!is_contained(symbols,constant))symbols.push_back(constant);
        return true;
      }
      if(auto *phi=dyn_cast<PHINode>(value))
        return all_of(phi->incoming_values(),[&](Value *input) {return self(self,input);});
      if(auto *select=dyn_cast<SelectInst>(value))
        return self(self,select->getTrueValue()) && self(self,select->getFalseValue());
      return false;
    };
    for(Instruction &instruction:instructions(old))
      if(auto *ret=dyn_cast<ReturnInst>(&instruction)) {
        returns.push_back(ret);closed&=inspect(inspect,ret->getReturnValue());
      }
    // A PHI cycle must have at least one real finite leaf. Keep large sets on
    // their original ABI; this compile-time bound does not cap source execution.
    if(!closed || returns.empty() || symbols.empty() || symbols.size()>128)continue;
    auto *word=Type::getInt32Ty(module.getContext());
    DenseMap<Value *,Value *> encoded;
    for(unsigned i=0;i<symbols.size();++i)encoded[symbols[i]]=ConstantInt::get(word,i);
    auto emit=[&](auto &&self,Value *value)->Value * {
      if(auto found=encoded.find(value);found!=encoded.end())return found->second;
      auto *instruction=cast<Instruction>(value);
      if(auto *phi=dyn_cast<PHINode>(instruction)) {
        auto *code=PHINode::Create(word,phi->getNumIncomingValues(),"symbol.result",phi);
        encoded[value]=code;
        for(unsigned i=0;i<phi->getNumIncomingValues();++i)
          code->addIncoming(self(self,phi->getIncomingValue(i)),phi->getIncomingBlock(i));
        return code;
      }
      auto *select=cast<SelectInst>(instruction);IRBuilder<> builder(select);
      builder.SetCurrentDebugLocation(select->getDebugLoc());
      return encoded[value]=builder.CreateSelect(select->getCondition(),
          self(self,select->getTrueValue()),self(self,select->getFalseValue()),"symbol.result");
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
    SmallVector<std::pair<unsigned,MDNode *>,8> metadata;old->getAllMetadata(metadata);
    for(auto [kind,node]:metadata)next->setMetadata(kind,node);
    if(!next->getMetadata("ebpfos.source.value-abi"))
      next->setMetadata("ebpfos.source.value-abi",MDNode::get(module.getContext(),{scope->getType()}));
    // The decoder order is part of the separately extracted call ABI. Symbol
    // indices, names and byte offsets survive extraction without retaining an
    // otherwise unused global just for metadata.
    std::string convention;raw_string_ostream descriptor(convention);
    for(Value *symbol:symbols) {
      if(auto *argument=dyn_cast<Argument>(symbol)) {
        descriptor<<"A"<<argument->getArgNo()<<';';continue;
      }
      if(isa<ConstantPointerNull>(symbol)) {descriptor<<"N;";continue;}
      APInt offset(64,0);
      auto *root=cast<GlobalVariable>(cast<Constant>(symbol)->stripAndAccumulateConstantOffsets(layout,offset,false));
      descriptor<<root->getName().size()<<':'<<root->getName()<<':'<<offset.getZExtValue()<<';';
    }
    next->addFnAttr("ebpfos.symbol.results",descriptor.str());
    next->takeName(old);next->splice(next->begin(),old);
    for(Argument &argument:old->args()) {
      auto *replacement=next->getArg(argument.getArgNo());replacement->takeName(&argument);
      argument.replaceAllUsesWith(replacement);
    }
    for(unsigned i=0;i<returns.size();++i) {
      IRBuilder<> builder(returns[i]);builder.SetCurrentDebugLocation(returns[i]->getDebugLoc());
      builder.CreateRet(results[i]);returns[i]->eraseFromParent();
    }
    DIBuilder debug(module,true);auto signature=scope->getType()->getTypeArray();
    SmallVector<Metadata *,8> types(signature.begin(),signature.end());
    types[0]=debug.createBasicType("__ebpfos_symbol_result",32,dwarf::DW_ATE_unsigned);
    auto *revised=MDNode::replaceWithDistinct(scope->clone());rebaseDebugSubprogram(*next,revised);
    revised->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(types)));
    old->setSubprogram(nullptr);debug.finalize();
    for(CallInst *call:calls) {
      IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
      SmallVector<Value *,8> values(call->args());
      auto *replacement=builder.CreateCall(next,values,"symbol.result");
      replacement->setCallingConv(call->getCallingConv());
      replacement->setAttributes(attributes(call->getAttributes()));replacement->copyMetadata(*call);
      // Every result decodes to the same source constant or actual argument.
      // No range promise or arbitrary integer-address conversion is required.
      auto decode=[&](Value *symbol)->Value * {
        if(auto *argument=dyn_cast<Argument>(symbol))return values[argument->getArgNo()];
        return symbol;
      };
      Value *pointer=decode(symbols[0]);
      for(unsigned i=1;i<symbols.size();++i)
        pointer=builder.CreateSelect(builder.CreateICmpEQ(replacement,builder.getInt32(i)),
            decode(symbols[i]),pointer,"symbol.view");
      call->replaceAllUsesWith(pointer);call->eraseFromParent();
    }
    assert(old->use_empty());old->eraseFromParent();++changed;
    errs()<<"FINITE_SYMBOL_RESULT_ABI "<<next->getName()<<" choices="<<symbols.size()<<'\n';
  }
  return changed;
}
} // namespace ebpfos
