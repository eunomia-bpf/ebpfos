// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_file_binding.h"
#include "asm_register_results.h"
#include "asm_user_window.h"
#include "koperation_emitter.h"

namespace asm_lifter {
// Keep the CALL target in the bytecode relocation and its fault continuation
// in ordinary CFG. The annotation owns neither the callee nor its execution.
inline bool rebindProtectedCall(CallInst &source,Function &callee,
    const RegisterResultProjection &projection,unsigned descriptor,
    const MachineFeatures *features=nullptr) {
  auto scalar=[](Type *type) {
    return (type->isIntegerTy() && type->getIntegerBitWidth()<=64) ||
        (type->isPointerTy() && !type->getPointerAddressSpace());
  };
  auto *assembly=dyn_cast<InlineAsm>(source.getCalledOperand());
  if (!descriptor || !assembly || assembly->canThrow() || source.hasOperandBundles() ||
      source.getCallingConv()!=CallingConv::C ||
      !callee.hasFnAttribute("ebpfos.asm.requires-clear-df") ||
      callee.isDeclaration() || callee.isVarArg() ||
      callee.getCallingConv()!=CallingConv::C || callee.arg_empty() ||
      callee.arg_size()>5 || (!callee.getReturnType()->isVoidTy() &&
      !callee.getReturnType()->isIntegerTy()) ||
      (!callee.getReturnType()->isVoidTy() && !scalar(callee.getReturnType())) ||
      llvm::any_of(callee.args(),[&](Argument &arg) {return !scalar(arg.getType());}))
    return false;
  FunctionRegisterABI original;
  if (!inlineABI(source,original)) return false;
  auto *structure=dyn_cast<StructType>(source.getType());
  unsigned outputs=structure?structure->getNumElements():source.getType()->isVoidTy()?0:1;
  if (outputs!=original.outputs.size() ||
      (!projection.inputs.empty() &&
       (projection.inputs.size()!=outputs || projection.constants.size()!=outputs ||
        projection.aggregate!=bool(structure) || projection.retained.size()>1)))
    return false;
  if (projection.inputs.empty() && structure) return false;

  // Every fault result is the actual incoming physical register. Reject a
  // missing parent width instead of manufacturing its high bits.
  SmallVector<unsigned> faultInputs;
  SmallVector<Type *> outputTypes;
  for (unsigned i=0;i<outputs;++i) {
    Type *type=structure?structure->getElementType(i):source.getType();
    if (!scalar(type)) return false;
    outputTypes.push_back(type);
    unsigned match=source.arg_size();
    for (unsigned j=0;j<original.inputs.size();++j)
      if (!original.encodingInputs.count(j) && original.inputs[j]==original.outputs[i]) {
        if (match!=source.arg_size()) return false;
        match=j;
      }
    if (match==source.arg_size()) return false;
    Type *input=source.getArgOperand(match)->getType();
    if (!scalar(input)) return false;
    unsigned from=input->isPointerTy()?64:input->getIntegerBitWidth();
    unsigned to=type->isPointerTy()?64:type->getIntegerBitWidth();
    if (from<to && !original.zeroHighInputs.count(match)) return false;
    faultInputs.push_back(match);
  }
  SmallVector<Value *> originalInputs(source.arg_begin(),source.arg_end());
  SmallVector<Value *> arguments;
  if (projection.inputs.empty()) arguments=originalInputs;
  else for (unsigned index:projection.arguments) {
    if (index>=source.arg_size()) return false;
    arguments.push_back(source.getArgOperand(index));
  }
  if (arguments.size()!=callee.arg_size()) return false;
  for (unsigned i=0;i<arguments.size();++i) {
    if (arguments[i]->getType()!=callee.getFunctionType()->getParamType(i)) return false;
    for (auto attr:{Attribute::ByVal,Attribute::StructRet,Attribute::InAlloca,
        Attribute::ByRef,Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,
        Attribute::SwiftError,Attribute::InReg})
      if (callee.hasParamAttribute(i,attr)) return false;
  }
  if (projection.inputs.empty() && source.getType()!=callee.getReturnType()) return false;
  for (unsigned i=0;i<projection.inputs.size();++i) {
    if (projection.inputs[i]>=0 &&
        (unsigned(projection.inputs[i])>=source.arg_size() ||
         originalInputs[projection.inputs[i]]->getType()!=outputTypes[i])) return false;
    if (projection.constants[i] && projection.constants[i]->getType()!=outputTypes[i]) return false;
    if (projection.inputs[i]<0 && !projection.constants[i] &&
        !projection.progress.count(i) &&
        (projection.retained.empty() || projection.retained.front()!=i)) return false;
  }
  if (!projection.retained.empty() &&
      (projection.retained.front()>=outputs ||
       outputTypes[projection.retained.front()]!=callee.getReturnType())) return false;
  if (!projection.inputs.empty() && projection.retained.empty() &&
      !callee.getReturnType()->isVoidTy()) return false;
  for (auto [index,relation]:projection.progress)
    if (index>=outputs || relation.result>=outputs ||
        projection.progress.count(relation.result) ||
        relation.pointer>=source.arg_size() || relation.count>=source.arg_size() ||
        !outputTypes[index]->isPointerTy() ||
        originalInputs[relation.pointer]->getType()!=outputTypes[index] ||
        !originalInputs[relation.count]->getType()->isIntegerTy(64) ||
        !outputTypes[relation.result]->isIntegerTy(64)) return false;

  auto stack=projectedStackIdentity(source,projection);
  for (unsigned i=0;i<outputs;++i) if (original.outputs[i]=="RSP") {
    bool observed=!structure && !source.use_empty();
    if (structure) for (User *user:source.users()) {
      if (isa<DbgInfoIntrinsic>(user)) continue;
      auto *extract=dyn_cast<ExtractValueInst>(user);
      if (!extract || extract->getNumIndices()!=1) {observed=true;break;}
      if (extract->getIndices()[0]==i && !extract->use_empty()) observed=true;
    }
    if (observed && !projection.stackIdentity) return false;
    // A shared/hoisted stack read can reach a merged write after several
    // source calls. Keep that SSA transport for the merged identity proof,
    // but never pass the architectural stack address into the real callee.
    if (observed) for (Value *argument:arguments)
      if (argument==originalInputs[faultInputs[i]]) return false;
  }
  if (stack.first) {
    for (Value *argument:arguments) if (argument==stack.first) return false;
    for (Value *&input:originalInputs)
      if (input==stack.first) input=PoisonValue::get(input->getType());
  }

  // One assembly body prevents register setup or spills splitting the
  // sidecar/annotation/MAY_GOTO/CALL bundle. The i operand is the real callee.
  uint64_t payload=(uint64_t(descriptor)<<8)|3;
  unsigned char bytes[]={
      0xb7,static_cast<unsigned char>(0x30|(payload&15)),
      static_cast<unsigned char>((payload>>4)&255),static_cast<unsigned char>((payload>>12)&255),
      static_cast<unsigned char>((payload>>20)&255),static_cast<unsigned char>((payload>>28)&255),
      static_cast<unsigned char>((payload>>36)&255),static_cast<unsigned char>((payload>>44)&255),
      0x85,0x40,0,0,static_cast<unsigned char>(descriptor&255),
      static_cast<unsigned char>((descriptor>>8)&255),static_cast<unsigned char>((descriptor>>16)&255),
      static_cast<unsigned char>((descriptor>>24)&255)};
  std::string body;char byte[16];
  for (unsigned i=0;i<sizeof(bytes);++i) {
    std::snprintf(byte,sizeof(byte),"%s0x%02x",i%8?",":".byte ",bytes[i]);body+=byte;
    if (i%8==7) body+='\n';
  }
  unsigned resultCount=callee.getReturnType()->isVoidTy()?0:1;
  unsigned label=resultCount+1+arguments.size();
  // Keep the exception annotation's immediate recovery forward even when
  // LLVM merges or lays out the ordinary fault continuation before this
  // site. The local recovery stub is ordinary verifier-visible JA bytecode;
  // normal CALL return skips it and reaches the callbr default successor.
  body+=".8byte 229 | (2 << 16)\n";
  body+="call $"+std::to_string(resultCount)+"\n";
  body+=".8byte 5 | (1 << 16)\n";
  body+=".8byte 5 | ((((${"+std::to_string(label)+":l} - . - 8) / 8) & 65535) << 16)";
  std::string constraints=resultCount?"={r0},i":"i";
  SmallVector<Type *> types{callee.getType()};
  SmallVector<Value *> operands{&callee};
  for (unsigned i=0;i<arguments.size();++i) {
    constraints+=",{r"+std::to_string(i+1)+"}";
    types.push_back(arguments[i]->getType());operands.push_back(arguments[i]);
  }
  constraints+=",!i";
  if (!resultCount) constraints+=",~{r0}";
  for (unsigned i=1;i<=5;++i) constraints+=",~{r"+std::to_string(i)+"}";
  constraints+=",~{memory}";
  auto *signature=FunctionType::get(callee.getReturnType(),types,false);
  auto *operation=InlineAsm::get(signature,body,constraints,true);

  // No refusal below this point: all source/projection contracts were checked
  // before moving source instructions or changing the callee's attributes.
  // Bind an existing local AC pair before exposing CALL's two CFG successors.
  // Only a decoded callee with a proved AC transfer may cross that window.
  if (callee.hasFnAttribute("ebpfos.asm.preserves-ac"))
    liftUserWindows(*source.getFunction(),features);
  auto *entry=source.getParent();auto *owner=entry->getParent();
  auto *join=entry->splitBasicBlock(source.getIterator(),"asm.call.join");
  entry->getTerminator()->eraseFromParent();
  auto *normal=BasicBlock::Create(source.getContext(),"asm.call.normal",owner,join);
  auto *fault=BasicBlock::Create(source.getContext(),"asm.call.fault",owner,join);
  IRBuilder<> builder(entry);
  auto *call=builder.CreateCallBr(signature,operation,normal,{fault},operands);
  call->setDebugLoc(source.getDebugLoc());
  call->setMetadata("ebpfos.asm.protected-call",MDNode::get(source.getContext(),{
      ValueAsMetadata::get(&callee),ConstantAsMetadata::get(builder.getInt32(descriptor))}));
  call->setMetadata("ebpfos.asm.preserves-df",MDNode::get(source.getContext(),{}));
  builder.SetInsertPoint(normal);
  Value *success=projection.reconstruct(builder,source,call,originalInputs);
  builder.CreateBr(join);
  builder.SetInsertPoint(fault);
  Value *failure=source.getType()->isVoidTy()?nullptr:PoisonValue::get(source.getType());
  for (unsigned i=0;i<outputs;++i) {
    Value *value=originalInputs[faultInputs[i]];Type *type=outputTypes[i];
    if (value->getType()!=type) {
      if (value->getType()->isPointerTy()) value=builder.CreatePtrToInt(value,builder.getInt64Ty());
      if (type->isPointerTy()) {
        if (!value->getType()->isIntegerTy(64)) value=builder.CreateZExt(value,builder.getInt64Ty());
        value=builder.CreateIntToPtr(value,type);
      } else value=builder.CreateZExtOrTrunc(value,type);
    }
    failure=structure?builder.CreateInsertValue(failure,value,i):value;
  }
  builder.CreateBr(join);
  if (!source.getType()->isVoidTy()) {
    builder.SetInsertPoint(&source);
    auto *result=builder.CreatePHI(source.getType(),2,"asm.call.result");
    result->addIncoming(success,normal);result->addIncoming(failure,fault);
    source.replaceAllUsesWith(result);
  }
  source.eraseFromParent();
  if (stack.first) {
    stack.second->eraseFromParent();
    if (stack.first->use_empty()) stack.first->eraseFromParent();
  }
  callee.removeFnAttr(Attribute::AlwaysInline);callee.addFnAttr(Attribute::NoInline);
  return true;
}
} // namespace asm_lifter
