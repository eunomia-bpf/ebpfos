// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "koperation_result.h"
#include "koperation_binding.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Support/ModRef.h"
#include <cstdio>
#include <utility>

namespace koperation_data {
using namespace llvm;
inline std::string koperationAssembly(unsigned btfId, uint64_t payload, unsigned argumentCount,
                                       bool exceptionContinuation=false) {
  unsigned char bytes[] = {
      0xb7, static_cast<unsigned char>(0x30 | (payload & 15)),
      static_cast<unsigned char>((payload >> 4) & 255),
      static_cast<unsigned char>((payload >> 12) & 255),
      static_cast<unsigned char>((payload >> 20) & 255),
      static_cast<unsigned char>((payload >> 28) & 255),
      static_cast<unsigned char>((payload >> 36) & 255),
      static_cast<unsigned char>((payload >> 44) & 255),
      0x85, 0x40, 0, 0,
      static_cast<unsigned char>(btfId & 255),
      static_cast<unsigned char>((btfId >> 8) & 255),
      static_cast<unsigned char>((btfId >> 16) & 255),
      static_cast<unsigned char>((btfId >> 24) & 255),
  };
  std::string body;
  char byte[16];
  for (unsigned i = 0; i < sizeof(bytes); ++i) {
    std::snprintf(byte, sizeof(byte), "%s0x%02x", i % 8 ? "," : ".byte ", bytes[i]);
    body += byte;
    if (i == 7) body += "\n";
  }
  if (argumentCount) {
    body += "\n# $1";
    if (argumentCount >= 2) body += " $2";
    if (argumentCount == 3) body += " $3";
  }
  if (exceptionContinuation) {
    // The branch describes post-operation state and emits no native bytes.
    unsigned label=argumentCount+1;
    body+="\n.8byte 485 | (((("+std::string("$")+"{"+std::to_string(label)+
        ":l} - . - 8) / 8) & 65535) << 16) | ("+
        std::to_string(payload&255)+" << 32)";
  }
  return body;
}

// Check the original encoding before changing a descriptor or displacement.
// Rebuilding from annotations alone would erase any disagreement.
inline std::optional<uint64_t> encodedPayload(CallBase &call, unsigned id) {
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  auto payload=ebpfos::koperationPayload(call);
  if (!id || !assembly || !payload || (*payload>>52) ||
      assembly->getAsmString()!=koperationAssembly(id,*payload,call.arg_size(),isa<CallBrInst>(call)))return {};
  return payload;
}

inline std::optional<uint64_t> encodedEffectPayload(CallInst &call, unsigned id) {
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!assembly || !assembly->hasSideEffects())return {};
  return encodedPayload(call,id);
}

// Emit the existing L1 proof-call ABI before BPF instruction selection.
inline Value *emitKoperation(IRBuilder<> &builder, unsigned btfId, uint64_t payload,
                             ArrayRef<Value *> arguments, unsigned bits,
                             bool preservesSourceDirection=false,
                             unsigned memoryBytes=0, bool memoryWrite=false,
                             bool clobbersR6=false, bool clobbersR7=false,
                             bool preservesArguments=false, bool sourcePure=false) {
  std::string body = koperationAssembly(btfId, payload, arguments.size());
  SmallVector<Type *> types;
  for (Value *argument : arguments) types.push_back(argument->getType());
  unsigned preserved=preservedRegisters(*builder.GetInsertBlock()->getModule(),btfId);
  if (preservesArguments)
    for (unsigned i=1;i<=arguments.size();++i)preserved|=1u<<i;
  Type *result = builder.getIntNTy(bits);
  SmallVector<Type *> outputs{result};
  SmallVector<unsigned> tied;
  for (unsigned i=0;i<types.size();++i) {
    tied.push_back(preserved & (1u<<(i+1)) ? 0 : outputs.size());
    if (tied.back())outputs.push_back(types[i]);
  }
  Type *returnType = outputs.size()==1 ? result : StructType::get(builder.getContext(),outputs);
  FunctionType *type = FunctionType::get(returnType, types, false);
  // Calls conservatively overwrite r1-r5. A registered instruction whose
  // proof AND native recipe preserve every input can retain those registers.
  // All other instructions keep tied outputs and explicit scratch clobbers.
  std::string constraints = "={r0}";
  for (unsigned i=0;i<types.size();++i)
    if (tied[i])constraints+=",={r"+std::to_string(i+1)+"}";
  for (unsigned i=0;i<types.size();++i)
    constraints+=tied[i] ? ","+std::to_string(tied[i]) : ",{r"+std::to_string(i+1)+"}";
  for (unsigned i = arguments.size() + 1; i <= 5; ++i)
    if (!(preserved & (1u<<i)))constraints += ",~{r" + std::to_string(i) + "}";
  if (clobbersR6 && !(preserved & (1u<<6))) constraints += ",~{r6}";
  if (clobbersR7 && !(preserved & (1u<<7))) constraints += ",~{r7}";
  // Only the original source operation can establish purity. Empty machine
  // storage effects alone do not remove ordering (for example STAC/CLAC).
  if (!sourcePure) constraints += ",~{memory}";
  InlineAsm *operation = InlineAsm::get(type, body, constraints, !sourcePure);
  CallInst *call = builder.CreateCall(operation, arguments);
  if (sourcePure) call->setMemoryEffects(MemoryEffects::none());
  ebpfos::describeKoperation(*call, btfId);
  call->setMetadata("ebpfos.koperation.payload", MDNode::get(builder.getContext(),
      ConstantAsMetadata::get(builder.getInt64(payload))));
  call->addFnAttr(Attribute::get(call->getContext(),"ebpfos.koperation.payload",std::to_string(payload)));
  if (memoryBytes) ebpfos::describeKoperationMemory(*call, 0, memoryBytes, memoryWrite);
  // This is a source-machine fact supplied by the decoded instruction's
  // lowering. BPF proof bytes cannot establish an x86 flag transfer.
  if (preservesSourceDirection)
    call->setMetadata("ebpfos.asm.preserves-df", MDNode::get(builder.getContext(), {}));
  return outputs.size()==1 ? call : builder.CreateExtractValue(call, 0);
}

// A tied register output that the native invocation preserves equals its
// input. Remove that def and reconstruct the original aggregate for every
// user, including users of the tied fields rather than just result zero.
inline void refreshPreservedArguments(CallInst &call, InlineAsm &assembly,
                                      unsigned id, unsigned preserved) {
  auto *structure=dyn_cast<StructType>(call.getType());
  auto payload=ebpfos::koperationPayload(call);
  // Only the shared raw-byte encoder has operand references confined to
  // comments. Other assembly templates keep their original operand numbers.
  if (!structure || call.isMustTailCall() || !payload ||
      assembly.getAsmString()!=koperationAssembly(id,*payload,call.arg_size()))return;
  auto parsed=assembly.ParseConstraints();
  SmallVector<StringRef,16> fields;
  StringRef(assembly.getConstraintString()).split(fields,',');
  if (fields.size()!=parsed.size())return;
  SmallVector<int,16> arguments(parsed.size(),-1);
  unsigned argument=0;
  for (unsigned i=0;i<parsed.size();++i)
    if (parsed[i].hasArg())arguments[i]=argument++;
  SmallVector<int,8> replacements(structure->getNumElements(),-1);
  SmallVector<unsigned,8> oldToNew;
  SmallVector<Type *,8> outputs;
  bool changed=false;
  for (unsigned i=0;i<structure->getNumElements();++i) {
    StringRef field=fields[i];unsigned reg=0;
    int matching=parsed[i].MatchingInput;
    if (field.consume_front("={r") && field.consume_back("}") &&
        !field.getAsInteger(10,reg) && reg>0 && reg<16 &&
        (preserved&(1u<<reg)) && matching>=0 &&
        unsigned(matching)<arguments.size() && arguments[matching]>=0 &&
        call.getArgOperand(arguments[matching])->getType()==structure->getElementType(i)) {
      replacements[i]=arguments[matching];changed=true;
    }
    oldToNew.push_back(outputs.size());
    if (replacements[i]<0)outputs.push_back(structure->getElementType(i));
  }
  if (!changed)return;
  std::string constraints;
  for (unsigned i=0;i<fields.size();++i) {
    if (i<replacements.size() && replacements[i]>=0)continue;
    std::string field=fields[i].str();unsigned output=0;
    if (parsed[i].Type==InlineAsm::isInput && !fields[i].getAsInteger(10,output)) {
      if (replacements[output]>=0)
        field=fields[output].drop_front().str(); // ={rN} -> {rN}
      else field=std::to_string(oldToNew[output]);
    }
    if (!constraints.empty())constraints+=',';
    constraints+=field;
  }
  Type *result=outputs.size()==1 ? outputs.front():StructType::get(call.getContext(),outputs);
  auto *type=FunctionType::get(result,call.getFunctionType()->params(),false);
  auto *target=InlineAsm::get(type,assembly.getAsmString(),constraints,
      assembly.hasSideEffects(),assembly.isAlignStack(),assembly.getDialect(),assembly.canThrow());
  // Clone preserves bundles, calling convention, attributes, metadata, debug
  // location and flags. Parameter types and the encoded operation stay fixed.
  auto *updated=cast<CallInst>(call.clone());
  updated->mutateFunctionType(type);updated->setCalledOperand(target);
  updated->insertBefore(&call);updated->takeName(&call);
  IRBuilder<> builder(&call);builder.SetCurrentDebugLocation(call.getDebugLoc());
  Value *original=PoisonValue::get(structure);
  for (unsigned i=0;i<replacements.size();++i) {
    Value *value=replacements[i]>=0 ? call.getArgOperand(replacements[i]):
        outputs.size()==1 ? updated:builder.CreateExtractValue(updated,oldToNew[i]);
    original=builder.CreateInsertValue(original,value,i);
  }
  call.replaceAllUsesWith(original);call.eraseFromParent();
}

// Refresh retained calls as well as fresh emissions. Exception continuations
// keep their result/edge layout; unused declared scratch defs can still go.
inline void refreshPreservedScratchRegisters(Module &module) {
  for (Function &function:module) for (BasicBlock &block:function)
    for (auto cursor=block.begin();cursor!=block.end();) {
      Instruction &instruction=*cursor++;
      auto *call=dyn_cast<CallBase>(&instruction);
      unsigned id=call ? ebpfos::koperationFunction(instruction):0;
      auto *assembly=id ? dyn_cast<InlineAsm>(call->getCalledOperand()):nullptr;
      if (!assembly)continue;
      unsigned preserved=preservedRegisters(module,id);
      if (!preserved)continue;
      SmallVector<StringRef,16> fields;
      StringRef(assembly->getConstraintString()).split(fields,',');
      std::string constraints;
      for (StringRef field:fields) {
        StringRef name=field;unsigned reg=0;
        if (name.consume_front("~{r") && name.consume_back("}") &&
            !name.getAsInteger(10,reg) && reg>0 && reg<16 &&
            (preserved & (1u<<reg)))continue;
        if (!constraints.empty())constraints+=',';
        constraints+=field;
      }
      if (constraints!=assembly->getConstraintString()) {
        assembly=InlineAsm::get(assembly->getFunctionType(),
            assembly->getAsmString(),constraints,assembly->hasSideEffects(),
            assembly->isAlignStack(),assembly->getDialect(),assembly->canThrow());
        call->setCalledOperand(assembly);
      }
      if (auto *ordinary=dyn_cast<CallInst>(call))
        refreshPreservedArguments(*ordinary,*assembly,id,preserved);
    }
}

// REP's architectural RCX is BPF r4. One assembly body retains the
// operation and its post-effect exception edge through register allocation.
inline CallBrInst *emitFaultRep(IRBuilder<> &builder, unsigned btfId,
    uint64_t payload, Value *destination, Value *source, Value *count,
    BasicBlock *normal, BasicBlock *fault) {
  auto *type=FunctionType::get(builder.getInt64Ty(),
      {destination->getType(),source->getType(),count->getType()},false);
  auto *assembly=InlineAsm::get(type,koperationAssembly(btfId,payload,3,true),
      "={r4},{r1},{r2},0,!i,~{r0},~{r1},~{r2},~{r3},~{r5},~{memory}",true);
  auto *call=builder.CreateCallBr(type,assembly,normal,{fault},
      {destination,source,count});
  ebpfos::describeKoperation(*call,btfId);
  call->setMetadata("ebpfos.koperation.payload",MDNode::get(builder.getContext(),
      ConstantAsMetadata::get(builder.getInt64(payload))));
  call->addFnAttr(Attribute::get(builder.getContext(),"ebpfos.koperation.payload",
      std::to_string(payload)));
  call->addFnAttr(Attribute::get(builder.getContext(),"bpf.asm"));
  call->setMetadata("ebpfos.asm.preserves-df",MDNode::get(builder.getContext(),{}));
  return call;
}

// Used only after the source instruction's complete memory footprint is
// known to be empty. Memory ordering remains unless the original source
// operation itself is pure; a verifier result never supplies that fact.
inline Value *emitSourceMemoryFreeKoperation(IRBuilder<> &builder, unsigned btfId,
    uint64_t payload, ArrayRef<Value *> arguments, unsigned bits,
    bool preservesSourceDirection=false, bool preservesArguments=false,
    bool sourcePure=false) {
  Value *result=emitKoperation(builder,btfId,payload,arguments,bits,
      preservesSourceDirection,0,false,false,false,preservesArguments,sourcePure);
  auto *call=isa<CallInst>(result) ? cast<CallInst>(result) :
      cast<CallInst>(cast<ExtractValueInst>(result)->getAggregateOperand());
  ebpfos::describeSourceMemoryFreeKoperation(*call);
  return result;
}

// The registered atomic32/64 ABI uses (BTF ID << 8) | recipe. Recipe 3
// is fetch-add: its native operation is LOCK XADD, returning the old word.
// The third formal is unused by this recipe but remains in the typed ABI.
inline Value *emitAtomicFetchAdd(IRBuilder<> &builder, unsigned btfId,
                                Value *memory, Value *delta) {
  unsigned bits = delta->getType()->getIntegerBitWidth();
  return emitKoperation(builder, btfId, (uint64_t(btfId) << 8) | 3,
      {memory, delta, builder.getIntN(bits, 0)}, bits, true, bits / 8, true);
}

// Recipe 2 returns the observed word, with desired and expected in the
// descriptor's original argument order. ZF is old == expected.
inline Value *emitAtomicCompare(IRBuilder<> &builder, unsigned btfId,
                                Value *memory, Value *expected, Value *desired) {
  unsigned bits = expected->getType()->getIntegerBitWidth();
  return emitKoperation(builder, btfId, (uint64_t(btfId) << 8) | 2,
      {memory, desired, expected}, bits, true, bits / 8, true);
}

// Recipe 1 implements implicitly locked memory XCHG. The unused expected
// formal stays in the existing three-argument descriptor ABI.
inline Value *emitAtomicExchange(IRBuilder<> &builder, unsigned btfId,
                                 Value *memory, Value *replacement) {
  unsigned bits = replacement->getType()->getIntegerBitWidth();
  return emitKoperation(builder, btfId, (uint64_t(btfId) << 8) | 1,
      {memory, replacement, builder.getIntN(bits, 0)}, bits, true, bits / 8, true);
}

// Recipes 4/5 return the word before an atomic increment/decrement. The
// unused scalar arguments retain the registered descriptor's ABI.
inline Value *emitAtomicIncDec(IRBuilder<> &builder, unsigned btfId,
                               Value *memory, unsigned bits, bool decrement) {
  return emitKoperation(builder, btfId,
      (uint64_t(btfId) << 8) | (decrement ? 5 : 4),
      {memory, builder.getIntN(bits, 0), builder.getIntN(bits, 0)}, bits, true, bits / 8, true);
}

// Select the exact word touched by a signed x86 register bit-string index.
// This is ordinary source address arithmetic, not an inbounds or alignment
// claim. The descriptor sees the same effective address and low six bits;
// its stock proof checks that selected word. Immediate indices have already
// been wrapped by MC and therefore leave the base unchanged.
inline std::pair<Value *, Value *> bit64Word(IRBuilder<> &builder,
                                            Value *memory, Value *index) {
  Value *word = builder.CreateAShr(index, builder.getInt64(6));
  Value *selected = builder.CreateGEP(builder.getInt64Ty(), memory, word,
                                      "bit.word");
  return {selected, builder.CreateAnd(index, builder.getInt64(63))};
}

// Bit64 recipes 2/3 return the old bit. Rebase before the proof call so its
// original eight-byte write remains visible to source ownership/ABI analysis.
// Every existing bit64 proof and native recipe leaves r1/r2 unchanged. Keep
// those inputs live, while retaining the r0 result and r3-r5 scratch clobbers.
inline Value *emitLockedBit64(IRBuilder<> &builder, unsigned btfId,
                              Value *memory, Value *index, bool reset) {
  auto [selected, bit] = bit64Word(builder, memory, index);
  return emitKoperation(builder, btfId,
      (uint64_t(btfId) << 8) | (reset ? 3 : 2),
      {selected, bit}, 64, true, 8, true, false, false, true);
}

// Bit64 recipes 4/5 perform one unlocked BTR/BTS and return zero. Recipes
// 6/7 return CF and require the separately bound local_bit64_carry descriptor.
// Recipe 8 is one unlocked BTC with CF, bound through local_btc64 only.
inline Value *emitLocalBit64(IRBuilder<> &builder, unsigned btfId,
                             Value *memory, Value *index, bool reset,
                             bool carry=false, bool toggle=false) {
  auto [selected, bit] = bit64Word(builder, memory, index);
  return emitKoperation(builder, btfId,
      (uint64_t(btfId) << 8) | (toggle?8:carry?(reset?6:7):(reset?4:5)),
      {selected, bit}, 64, true, 8, true, false, false, true);
}

} // namespace koperation_data
