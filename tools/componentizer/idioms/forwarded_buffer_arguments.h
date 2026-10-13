// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "buffer_size_arguments.h"
#include "../component_link/parameter_debug.h"
#include "../debug_linkage.h"
#include "llvm/IR/DIBuilder.h"

namespace ebpfos {
// A forwarding body supplies no new extent. Its independently checked entry
// retains exactly the buffer/count relation required at every real call.
inline bool forwardedParameterTag(llvm::Function &function,unsigned index,
                                  llvm::StringRef requested) {
  using namespace llvm;
  auto *scope=function.getSubprogram();if(!scope)return false;
  bool observed=false,valid=true;
  auto inspect=[&](DILocalVariable *variable) {
    if(variable->getScope()!=scope || variable->getArg()!=index+1)return;
    bool found=false;
    if(auto *annotations=variable->getAnnotations().get())
      for(const MDOperand &operand:annotations->operands()) {
        auto *pair=dyn_cast_or_null<MDNode>(operand.get());
        auto *kind=pair && pair->getNumOperands()==2?dyn_cast<MDString>(pair->getOperand(0)):nullptr;
        auto *value=kind?dyn_cast<MDString>(pair->getOperand(1)):nullptr;
        found|=kind && value && kind->getString()=="btf_decl_tag" && value->getString()==requested;
      }
    observed=true;valid&=found;
  };
  for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
  for(Instruction &instruction:instructions(function)) {
    if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(debug->getVariable());
    for(DPValue &debug:instruction.getDbgValueRange())inspect(debug.getVariable());
  }
  return observed && valid;
}
inline llvm::Function *checkedForwardingCallee(llvm::CallBase &call,llvm::Use &use) {
  using namespace llvm;
  auto *callee=call.getCalledFunction();
  if(!isa<CallInst>(call) || !callee || callee->isIntrinsic() ||
      call.isMustTailCall() || call.hasOperandBundles() || !call.isArgOperand(&use) ||
      call.getFunctionType()!=callee->getFunctionType() ||
      call.getCallingConv()!=callee->getCallingConv())return nullptr;
  // Only matching-image native imports may be declarations. An ordinary
  // definition remains compiled code and its body is verified independently.
  if(callee->isDeclaration() && (callee->getSection()!=".ksyms" ||
      !callee->getMetadata("ebpfos.native.entry")))return nullptr;
  return callee;
}
struct ForwardedBuffer { llvm::Argument *count=nullptr;bool readonly=true; };
inline std::optional<ForwardedBuffer> forwardedBuffer(llvm::Argument &argument) {
  using namespace llvm;
  ForwardedBuffer result;bool observed=false;
  for(Use &use:argument.uses()) {
    if(isa<DbgVariableIntrinsic>(use.getUser()))continue;
    auto *call=dyn_cast<CallBase>(use.getUser());
    auto *callee=call?checkedForwardingCallee(*call,use):nullptr;
    if(!callee)return std::nullopt;
    unsigned index=call->getArgOperandNo(&use);auto pairs=bufferSizeArguments(*callee);
    auto found=pairs.find(index);if(found==pairs.end() || found->second>=call->arg_size())return std::nullopt;
    auto *count=dyn_cast<Argument>(call->getArgOperand(found->second));
    if(!count || count->getParent()!=argument.getParent() || !count->getType()->isIntegerTy(64) ||
        (result.count && result.count!=count))return std::nullopt;
    result.count=count;result.readonly&=forwardedParameterTag(*callee,index,"arg:readonly");observed=true;
  }
  return observed?std::optional<ForwardedBuffer>(result):std::nullopt;
}
inline bool forwardedAddress(llvm::Argument &argument,llvm::SmallPtrSetImpl<llvm::Argument *> &active) {
  using namespace llvm;
  if(!active.insert(&argument).second)return false;
  struct Pop { SmallPtrSetImpl<Argument *> &active;Argument *argument;~Pop(){active.erase(argument);} } pop{active,&argument};
  bool observed=false;
  for(Use &use:argument.uses()) {
    if(isa<DbgVariableIntrinsic>(use.getUser()))continue;
    auto *call=dyn_cast<CallBase>(use.getUser());
    auto *callee=call?checkedForwardingCallee(*call,use):nullptr;
    if(!callee)return false;
    unsigned index=call->getArgOperandNo(&use);
    if(!forwardedParameterTag(*callee,index,"arg:address") &&
        (callee->isDeclaration() || !forwardedAddress(*callee->getArg(index),active)))return false;
    observed=true;
  }
  return observed;
}
inline bool forwardedAddress(llvm::Argument &argument) {
  llvm::SmallPtrSet<llvm::Argument *,16> active;return forwardedAddress(argument,active);
}
// Whole-value source bindings identify the actual physical count even when
// another C parameter was split into registers. Never use logical ordinal N
// as physical ordinal N in that situation.
inline llvm::DILocalVariable *forwardedWholeSource(llvm::Argument &argument) {
  using namespace llvm;
  auto *scope=argument.getParent()->getSubprogram();if(!scope || !scope->getType())return nullptr;
  auto signature=scope->getType()->getTypeArray();DILocalVariable *source=nullptr;bool conflict=false;
  auto inspect=[&](DILocalVariable *variable,DIExpression *expression,Value *value) {
    if(value!=&argument || expression->getNumElements() || variable->getScope()!=scope ||
        !variable->getArg() || variable->getArg()>=signature.size() ||
        variable->getType()!=signature[variable->getArg()])return;
    if(source && source!=variable)conflict=true;source=variable;
  };
  for(Instruction &instruction:instructions(argument.getParent())) {
    if(auto *debug=dyn_cast<DbgValueInst>(&instruction);debug && debug->getNumVariableLocationOps()==1)
      inspect(debug->getVariable(),debug->getExpression(),debug->getValue());
    for(DPValue &debug:instruction.getDbgValueRange())
      if(debug.isDbgValue() && debug.getNumVariableLocationOps()==1)
        inspect(debug.getVariable(),debug.getExpression(),debug.getVariableLocationOp(0));
  }
  return conflict?nullptr:source;
}
inline bool unsignedForwardedCount(llvm::DIType *type) {
  using namespace llvm;
  SmallPtrSet<DIType *,8> seen;
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
    if(!seen.insert(type).second || !derived->getAnnotations().empty() ||
        derived->getTag()!=dwarf::DW_TAG_typedef)return false;
    type=derived->getBaseType();
  }
  auto *basic=dyn_cast_or_null<DIBasicType>(type);
  return basic && basic->getSizeInBits()==64 && basic->getEncoding()==dwarf::DW_ATE_unsigned;
}
inline unsigned describeForwardedBufferArguments(llvm::Module &module) {
  using namespace llvm;
  if(module.getDataLayout().getPointerSizeInBits(0)!=64)return 0;
  unsigned changed=0;
  bool again=true;
  while(again) {
    again=false;
    for(Function &function:module) {
      auto *scope=function.getSubprogram();
      if(function.isDeclaration() || function.isVarArg() || !scope || !scope->getType() ||
          !scope->getAnnotations().empty() || !bufferSizeArguments(function).empty())continue;
      DenseMap<unsigned,ForwardedBuffer> buffers;
      DenseMap<unsigned,DILocalVariable *> sources;
      SmallPtrSet<Argument *,4> addresses;
      bool valid=true;
      for(Argument &argument:function.args()) {
        auto *source=forwardedWholeSource(argument);if(source)sources[argument.getArgNo()]=source;
        if(!argument.getType()->isPointerTy())continue;
        if(argument.getType()->getPointerAddressSpace() || argument.hasByValAttr() ||
            argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
            argument.hasPreallocatedAttr() || argument.hasAttribute(Attribute::ByRef)) {valid=false;break;}
        if(auto pair=forwardedBuffer(argument)) {
          bool readonly=false,user=false;
          if(!source || !byteBufferSource(source->getType(),readonly,user) || user ||
              (readonly && !pair->readonly)) {valid=false;break;}
          buffers[argument.getArgNo()]=*pair;
        } else if(!argument.hasNonNullAttr() && forwardedAddress(argument))addresses.insert(&argument);
        else {valid=false;break;}
      }
      if(!valid || buffers.empty())continue;
      for(auto &[index,pair]:buffers) {
        auto *source=sources.lookup(pair.count->getArgNo());
        if(!source || !unsignedForwardedCount(source->getType()))valid=false;
      }
      // Preserve explicit source preconditions; do not erase unknown pointer
      // qualifiers, ownership tags or other argument contracts during projection.
      for(auto &[index,variable]:sources)
        if(auto *annotations=variable->getAnnotations().get())
          for(const MDOperand &operand:annotations->operands()) {
            auto *pair=dyn_cast_or_null<MDNode>(operand.get());
            auto *kind=pair && pair->getNumOperands()==2?dyn_cast<MDString>(pair->getOperand(0)):nullptr;
            auto *value=kind?dyn_cast<MDString>(pair->getOperand(1)):nullptr;
            if(!kind || !value || kind->getString()!="btf_decl_tag" ||
                !((value->getString()=="arg:nonnull" && buffers.count(index)) ||
                  (value->getString()=="arg:address" && addresses.contains(function.getArg(index)))))valid=false;
          }
      if(!valid)continue;
      auto signature=scope->getType()->getTypeArray();
      if(!signature.size() || (!function.getReturnType()->isVoidTy() &&
          !component_link::parameterTypeMatches(signature[0],function.getReturnType(),module.getDataLayout())))continue;
      // Scalar-only address consumers require a value register, not a user or
      // kernel pointer capability. Keep the source union/type in value-abi;
      // the physical integer description cannot be used for a memory access.
      SmallVector<Metadata *,8> types{signature[0]};
      DIBuilder debug(module,true);
      for(Argument &argument:function.args()) {
        auto *source=sources.lookup(argument.getArgNo());DIType *type=source?source->getType():nullptr;
        if(addresses.contains(&argument))type=debug.createBasicType("__ebpfos_forwarded_address",64,dwarf::DW_ATE_unsigned);
        else if(!type && argument.getType()->isIntegerTy() && argument.getType()->getIntegerBitWidth()<=64)
          type=debug.createBasicType("__ebpfos_bits"+std::to_string(argument.getType()->getIntegerBitWidth()),
              argument.getType()->isIntegerTy(1)?8:argument.getType()->getIntegerBitWidth(),dwarf::DW_ATE_unsigned);
        else if(!type || !component_link::parameterTypeMatches(type,argument.getType(),module.getDataLayout()))valid=false;
        types.push_back(type);
      }
      if(!valid) {debug.finalize();continue;}
      if(!function.getMetadata("ebpfos.source.value-abi"))
        function.setMetadata("ebpfos.source.value-abi",MDNode::get(module.getContext(),{scope->getType()}));
      auto *revised=MDNode::replaceWithDistinct(scope->clone());rebaseDebugSubprogram(function,revised);scope=revised;
      DenseMap<DILocalVariable *,DILocalVariable *> locals;
      auto local=[&](DILocalVariable *variable) {
        if(variable->getScope()!=scope || !variable->getArg())return variable;
        auto [found,inserted]=locals.try_emplace(variable,nullptr);
        if(inserted)found->second=DILocalVariable::get(module.getContext(),scope,variable->getName(),
            variable->getFile(),variable->getLine(),variable->getType(),0,variable->getFlags(),variable->getAlignInBits(),variable->getAnnotations());
        return found->second;
      };
      SmallVector<Metadata *,8> retained;
      for(DINode *node:scope->getRetainedNodes())retained.push_back(isa<DILocalVariable>(node)?local(cast<DILocalVariable>(node)):node);
      for(Instruction &instruction:instructions(function)) {
        if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(local(value->getVariable()));
        for(DPValue &value:instruction.getDbgValueRange())value.setVariable(local(value.getVariable()));
      }
      auto tag=[&](StringRef text) {return MDTuple::get(module.getContext(),{MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),text)});};
      for(Argument &argument:function.args()) {
        unsigned index=argument.getArgNo();SmallVector<Metadata *,4> tags;
        if(auto found=buffers.find(index);found!=buffers.end()) {
          if(auto *source=sources.lookup(index);source && source->getAnnotations().get())
            for(const MDOperand &operand:source->getAnnotations()->operands())tags.push_back(operand.get());
          if(argument.hasNonNullAttr() && !forwardedParameterTag(function,index,"arg:nonnull"))
            tags.push_back(tag("arg:nonnull"));
          tags.push_back(tag("arg:sz:"+std::to_string(found->second.count->getArgNo())));
          if(found->second.readonly)tags.push_back(tag("arg:readonly"));
        }
        retained.push_back(DILocalVariable::get(module.getContext(),scope,"forwarded_arg"+std::to_string(index),
            scope->getFile(),scope->getLine(),cast<DIType>(types[index+1]),index+1,DINode::FlagArtificial,0,
            tags.empty()?nullptr:MDTuple::get(module.getContext(),tags)));
      }
      scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(types)));
      scope->replaceRetainedNodes(debug.getOrCreateArray(retained));debug.finalize();
      changed+=buffers.size();again=true;
      errs()<<"FORWARDED_BUFFER_ARGUMENTS "<<function.getName()<<" buffers="<<buffers.size()<<" addresses="<<addresses.size()<<'\n';
    }
  }
  return changed;
}
} // namespace ebpfos
