// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "../component_link/parameter_debug.h"
#include "finite_result_globals.h"
#include "finite_data_addresses.h"
#include "scalar_source_bits.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"

namespace ebpfos {
// A native boundary keeps its original pointer result. Reverse only the
// compiler's single argument/NULL result encoding: the old scalar is always
// zero, so every caller keeps exactly its existing decoder and observations.
// This restores an ABI; the native prototype still checks every argument and
// supplies the result's actual type/lifetime. No scalar is cast to a pointer.
inline llvm::Function *restoreSingleSymbolResult(llvm::Function &old,bool compiledConstant=false) {
  using namespace llvm;
  auto contract=old.getFnAttribute("ebpfos.symbol.results");
  if(!contract.isStringAttribute() || !old.getReturnType()->isIntegerTy(32) ||
      old.isVarArg() || old.hasAddressTaken() || old.getAddressSpace())return nullptr;
  auto ordinary=[](AttributeList attributes) {
    for(unsigned i:attributes.indexes())for(Attribute attribute:attributes.getAttributes(i))
      if(attribute.hasAttribute(Attribute::ByVal) || attribute.hasAttribute(Attribute::ByRef) ||
          attribute.hasAttribute(Attribute::StructRet) || attribute.hasAttribute(Attribute::InAlloca) ||
          attribute.hasAttribute(Attribute::Preallocated) || attribute.hasAttribute(Attribute::InReg))return false;
    return true;
  };
  if(!ordinary(old.getAttributes()) ||
      (old.getCallingConv()!=CallingConv::C && old.getCallingConv()!=CallingConv::Fast))return nullptr;
  StringRef code=contract.getValueAsString();bool null=code=="N;";unsigned argument=0;
  Constant *fixed=nullptr;
  if(!null && !code.starts_with("A")) {
    if(!compiledConstant || !Triple(old.getParent()->getTargetTriple()).isBPF() ||
        old.getSection()==".ksyms" || old.getMetadata("ebpfos.native.entry"))return nullptr;
    auto [length,tail]=code.split(':');uint64_t bytes=0,offset=0;
    if(tail.data()==nullptr || length.getAsInteger(10,bytes) || !bytes || bytes>=tail.size())return nullptr;
    StringRef name=tail.take_front(bytes);tail=tail.drop_front(bytes);
    if(!tail.consume_front(":" ) || !tail.consume_back(";") || tail.contains(';') ||
        tail.getAsInteger(10,offset))return nullptr;
    auto *global=old.getParent()->getGlobalVariable(name,true);
    if(!global || !compiledFiniteResultGlobal(*global) || !global->getValueType()->isSized())return nullptr;
    auto extent=old.getParent()->getDataLayout().getTypeAllocSize(global->getValueType());
    if(extent.isScalable() || offset>extent.getFixedValue())return nullptr;
    fixed=ConstantExpr::getInBoundsGetElementPtr(Type::getInt8Ty(old.getContext()),global,
        ConstantInt::get(Type::getInt64Ty(old.getContext()),offset));
  } else if(!null) {
    if(!code.consume_front("A") || !code.consume_back(";") ||
        code.getAsInteger(10,argument) || argument>=old.arg_size() ||
        !old.getArg(argument)->getType()->isPointerTy() ||
        old.getArg(argument)->getType()->getPointerAddressSpace())return nullptr;
  }
  auto *original=old.getMetadata("ebpfos.source.value-abi");
  auto *signature=original && original->getNumOperands()==1 ?
      dyn_cast_or_null<DISubroutineType>(original->getOperand(0)) : nullptr;
  if(!signature || signature->getTypeArray().size()!=old.arg_size()+1)return nullptr;
  auto *result=dyn_cast_or_null<DIType>(signature->getTypeArray()[0]);
  SmallPtrSet<DIType *,8> seen;
  while(auto *type=dyn_cast_or_null<DIDerivedType>(result)) {
    if(!seen.insert(type).second || !type->getAnnotations().empty())return nullptr;
    unsigned tag=type->getTag();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    result=type->getBaseType();
  }
  auto *pointer=dyn_cast_or_null<DIDerivedType>(result);
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      pointer->getSizeInBits()!=64 || pointer->getDWARFAddressSpace() ||
      !pointer->getAnnotations().empty())return nullptr;
  // Restore only the result description when compiled inputs still use
  // their proved physical transport. Input restoration is a separate proof.
  if(compiledConstant) {
    auto *scope=old.getSubprogram();
    if(!scope || !scope->getType() || scope->getType()->getTypeArray().size()!=old.arg_size()+1)return nullptr;
    auto inputs=scope->getType()->getTypeArray();SmallVector<Metadata *,8> types(inputs.begin(),inputs.end());
    types[0]=signature->getTypeArray()[0];
    signature=DISubroutineType::get(old.getContext(),scope->getType()->getFlags(),
        scope->getType()->getCC(),MDTuple::get(old.getContext(),types));
  }
  SmallVector<CallInst *,8> calls;
  for(User *user:old.users()) {
    auto *call=dyn_cast<CallInst>(user);
    if(!call || call->getCalledFunction()!=&old || call->hasOperandBundles() ||
        call->isMustTailCall() || call->getFunctionType()!=old.getFunctionType() ||
        call->getCallingConv()!=old.getCallingConv() || !ordinary(call->getAttributes()))return nullptr;
    calls.push_back(call);
  }
  SmallVector<ReturnInst *,8> returns;
  for(Instruction &instruction:instructions(old))if(auto *ret=dyn_cast<ReturnInst>(&instruction)) {
    auto *value=dyn_cast_or_null<ConstantInt>(ret->getReturnValue());
    if(!value || !value->isZero())return nullptr;
    returns.push_back(ret);
  }
  if(!old.isDeclaration() && returns.empty())return nullptr;
  auto &module=*old.getParent();auto &context=module.getContext();
  auto attributes=[&](AttributeList original) {
    SmallVector<AttributeSet,8> parameters;
    for(unsigned i=0;i<old.arg_size();++i)parameters.push_back(original.getParamAttrs(i));
    return AttributeList::get(context,original.getFnAttrs(),AttributeSet(),parameters);
  };
  SmallVector<Type *,8> parameters;
  for(Argument &arg:old.args())parameters.push_back(arg.getType());
  auto *next=Function::Create(FunctionType::get(PointerType::get(context,0),parameters,false),
      old.getLinkage(),old.getAddressSpace(),"",&module);
  next->copyAttributesFrom(&old);
  // The encoded integer's range/extension attributes describe neither a
  // native pointer nor its ownership. Native import supplies its real result.
  next->setAttributes(attributes(old.getAttributes()));
  SmallVector<std::pair<unsigned,MDNode *>,8> metadata;old.getAllMetadata(metadata);
  for(auto [kind,node]:metadata)next->setMetadata(kind,node);
  next->removeFnAttr("ebpfos.symbol.results");next->takeName(&old);
  next->splice(next->begin(),&old);
  for(Argument &arg:old.args()) {
    auto *replacement=next->getArg(arg.getArgNo());replacement->takeName(&arg);
    arg.replaceAllUsesWith(replacement);
  }
  if(auto *scope=next->getSubprogram()) {
    auto *revised=MDNode::replaceWithDistinct(scope->clone());
    rebaseDebugSubprogram(*next,revised);revised->replaceType(signature);
  }
  for(ReturnInst *ret:returns) {
    IRBuilder<> builder(ret);builder.SetCurrentDebugLocation(ret->getDebugLoc());
    builder.CreateRet(null ? static_cast<Value *>(ConstantPointerNull::get(builder.getPtrTy())) :
        fixed ? static_cast<Value *>(fixed) : next->getArg(argument));ret->eraseFromParent();
  }
  for(CallInst *call:calls) {
    IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
    SmallVector<Value *,8> values(call->args());auto *replacement=builder.CreateCall(next,values);
    replacement->setCallingConv(call->getCallingConv());
    replacement->setAttributes(attributes(call->getAttributes()));replacement->copyMetadata(*call);
    replacement->setMetadata(LLVMContext::MD_range,nullptr);
    replacement->setTailCallKind(call->getTailCallKind());
    call->replaceAllUsesWith(builder.getInt32(0));call->eraseFromParent();
  }
  old.setSubprogram(nullptr);old.eraseFromParent();
  errs()<<(compiledConstant?"COMPILED_SINGLE_SYMBOL_RESULT ":"NATIVE_SINGLE_SYMBOL_RESULT ")<<next->getName()<<'\n';return next;
}
// A finite choice of source argument or fixed symbol addresses is a scalar result ABI.
// Decode at every direct caller using the same actual arguments/symbol offsets;
// never convert the selector to an address or infer a pointee from its bits.
inline unsigned lowerFiniteSymbolResults(llvm::Module &module,bool compiledArguments=false) {
  using namespace llvm;
  const auto &layout=module.getDataLayout();
  if(layout.getPointerSizeInBits(0)!=64 || layout.isNonIntegralAddressSpace(0))return 0;
  SmallVector<Function *,16> functions;
  for(Function &function:module)functions.push_back(&function);
  unsigned changed=0;
  for(Function *old:functions) {
    auto *scope=old->getSubprogram();
    // At the compiled BPF ABI boundary, direct C calls also transport a
    // finite argument/NULL/data-symbol choice. Source/native preparation keeps its
    // existing fastcc restriction. Address-bearing interfaces remain fixed.
    bool compiled=compiledArguments && Triple(module.getTargetTriple()).isBPF() &&
        old->getCallingConv()==CallingConv::C;
    if(compiledArguments && !compiled)continue;
    if(old->isDeclaration() || old->isInterposable() || old->isVarArg() ||
        // LLVM's private fast convention already excludes native C/assembly
        // entry points. Their callers need a separate result-ABI adaptation;
        // an empty LLVM use list is not evidence that assembly never calls them.
        (old->getCallingConv()!=CallingConv::Fast && !compiled) ||
        (compiled && (old->getSection()==".ksyms" ||
                      old->hasFnAttribute("ebpfos.source.callable-registers") ||
                      old->getMetadata("ebpfos.native.entry"))) ||
        old->hasFnAttribute(Attribute::Naked) || old->hasFnAttribute(Attribute::AllocSize) ||
        !old->getReturnType()->isPointerTy() || old->getReturnType()->getPointerAddressSpace() ||
        old->isUsedByMetadata() || !scope || !scope->getType() ||
        scope->getType()->getTypeArray().size()!=old->arg_size()+1)continue;
    auto *resultSignature=scope->getType();
    if(compiled)
      if(auto *original=old->getMetadata("ebpfos.source.value-abi");original && original->getNumOperands()==1)
        resultSignature=dyn_cast_or_null<DISubroutineType>(original->getOperand(0));
    if(!resultSignature || !resultSignature->getTypeArray().size() ||
        !::component_link::parameterTypeMatches(
        dyn_cast_or_null<DIType>(resultSignature->getTypeArray()[0]),old->getReturnType(),layout))continue;
    // An erased address formal may still have source-ABI users in another
    // unit's function table. Its existing input restoration does not restore
    // this result convention too. Keep such interfaces on their source result
    // ABI until both adaptations can be composed for address-bearing callers.
    bool symbolInputs=resultSignature->getTypeArray().size()==old->arg_size()+1;
    bool scalarPacket=compiled && old->hasFnAttribute("ebpfos.scalar-tail") &&
        resultSignature->getTypeArray().size()>1;
    if(scalarPacket)
      for(unsigned i=1;i<resultSignature->getTypeArray().size();++i) {
        auto width=scalarSourceWidth(dyn_cast_or_null<DIType>(resultSignature->getTypeArray()[i]));
        scalarPacket&=width && width<=64;
      }
    bool erasedInputs=false;
    if(compiled && symbolInputs)
      for(Argument &argument:old->args()) {
        auto *source=dyn_cast_or_null<DIType>(resultSignature->getTypeArray()[argument.getArgNo()+1]);
        while(auto *derived=dyn_cast_or_null<DIDerivedType>(source)) {
          unsigned tag=derived->getTag();
          if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
              tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
          source=derived->getBaseType();
        }
        // Scalar widening preserves the register's role. Pointer erasure or
        // promotion changes the callable input interface and needs restoration.
        bool sameRole=source && ((source->getTag()==dwarf::DW_TAG_pointer_type)==argument.getType()->isPointerTy());
        // A compiler-erased input is an unused register, not address bits.
        // A fixed-data/NULL selector is independent of that register. The
        // importer composes its existing unused-input and result proofs.
        auto physical=scope->getType()->getTypeArray();
        auto *erased=physical.size()==old->arg_size()+1 ?
            dyn_cast_or_null<DIBasicType>(physical[argument.getArgNo()+1]) : nullptr;
        auto *pointer=dyn_cast_or_null<DIDerivedType>(source);
        bool unused=!sameRole && pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
            pointer->getSizeInBits()==64 && !pointer->getDWARFAddressSpace() &&
            argument.getType()->isIntegerTy(64) && erased &&
            erased->getName()=="__ebpfos_unused_argument" && erased->getSizeInBits()==64 &&
            erased->getEncoding()==dwarf::DW_ATE_unsigned &&
            all_of(argument.users(),[](User *user){return isa<DbgInfoIntrinsic>(user);});
        symbolInputs&=sameRole || unused;erasedInputs|=unused;
      }
    // A packet carrying only source scalars changes their transport, not
    // their address role. The ordinary importer still checks its exact layout.
    symbolInputs|=scalarPacket;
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
    DenseMap<Value *,FiniteDataAddresses> dataChoices;
    DenseMap<Value *,Value *> equivalentSymbols;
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
          if(compiled && (!symbolInputs || !compiledFiniteResultGlobal(*root)))return false;
          auto size=layout.getTypeAllocSize(root->getValueType());
          if(size.isScalable() || offset.isNegative() || offset.ugt(size.getFixedValue()))return false;
        }
        // Different typed constant GEPs can denote the same original data
        // address. One source identity needs one selector, independent of its
        // LLVM spelling. Keep distinct data objects and offsets distinct.
        APInt offset(64,0);Value *root=constant->stripAndAccumulateConstantOffsets(layout,offset,false);
        for(Value *symbol:symbols)if(auto *other=dyn_cast<Constant>(symbol)) {
          APInt previous(64,0);
          if(other->stripAndAccumulateConstantOffsets(layout,previous,false)==root && previous==offset) {
            equivalentSymbols[constant]=symbol;return true;
          }
        }
        symbols.push_back(constant);return true;
      }
      if(auto *phi=dyn_cast<PHINode>(value))
        return all_of(phi->incoming_values(),[&](Value *input) {return self(self,input);});
      if(auto *select=dyn_cast<SelectInst>(value))
        return self(self,select->getTrueValue()) && self(self,select->getFalseValue());
      if(auto *instruction=dyn_cast<Instruction>(value))
        if(auto plan=finiteDataAddresses(*instruction)) {
          if(!all_of(plan->values,[&](Constant *item){return self(self,item);}))return false;
          dataChoices[value]=std::move(*plan);return true;
        }
      return false;
    };
    for(Instruction &instruction:instructions(old))
      if(auto *ret=dyn_cast<ReturnInst>(&instruction)) {
        returns.push_back(ret);closed&=inspect(inspect,ret->getReturnValue());
      }
    // A PHI cycle must have at least one real finite leaf. Keep large sets on
    // their original ABI; this compile-time bound does not cap source execution.
    if(!closed || returns.empty() || symbols.empty() || symbols.size()>MaxFiniteSymbolChoices ||
        (erasedInputs && any_of(symbols,[](Value *symbol){return isa<Argument>(symbol);})))continue;
    auto *word=Type::getInt32Ty(module.getContext());
    DenseMap<Value *,Value *> encoded;
    for(unsigned i=0;i<symbols.size();++i)encoded[symbols[i]]=ConstantInt::get(word,i);
    auto emit=[&](auto &&self,Value *value)->Value * {
      if(auto found=encoded.find(value);found!=encoded.end())return found->second;
      if(auto found=equivalentSymbols.find(value);found!=equivalentSymbols.end())
        return encoded[value]=self(self,found->second);
      auto *instruction=cast<Instruction>(value);
      if(auto found=dataChoices.find(value);found!=dataChoices.end()) {
        auto &plan=found->second;IRBuilder<> builder(instruction);
        builder.SetCurrentDebugLocation(instruction->getDebugLoc());
        Value *result=self(self,plan.values[0]);
        for(unsigned n=1;n<plan.values.size();++n)
          result=builder.CreateSelect(builder.CreateICmpEQ(plan.index,
              ConstantInt::get(plan.index->getType(),plan.first+n)),self(self,plan.values[n]),result,"data.result");
        return encoded[value]=result;
      }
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
    projectImmutableDataPointerLoads(*old);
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
