// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "asm_object_assembler.h"
#include "koperation_emitter.h"

namespace asm_lifter {
// Decode the configured alternative, including empty originals. Template
// spelling cannot establish whether this CPU actually executes STAC/CLAC.
inline std::string userWindowOpcode(CallBase &call,const MachineFeatures *features) {
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!isa<CallInst>(call) || !assembly || !assembly->hasSideEffects() ||
      assembly->getDialect()!=InlineAsm::AD_ATT || assembly->canThrow() ||
      !call.getType()->isVoidTy() || !call.arg_empty() || call.getNumOperandBundles()) return {};
  InlineBindings binding;
  if (!binding.bind(call,*assembly) || !binding.abi.outputs.empty()) return {};
  std::string expanded;
  if (!expand(assembly->getAsmString(),binding.operands,expanded,true)) return {};
  auto binary=assembleTemplate(".text\n.type __user_window,@function\n__user_window:\n"+
      expanded+"\n.text\n__user_window_return:\nretq\n.size __user_window,.-__user_window\n");
  if (!binary) {consumeError(binary.takeError());return {};}
  auto &object=*binary->getBinary();
  std::optional<uint64_t> wrapperReturn;
  for (auto symbol:object.symbols())
    if (cantFail(symbol.getName())=="__user_window_return")
      wrapperReturn=cantFail(symbol.getAddress());
  if (!wrapperReturn) return {};
  for (auto symbol:object.symbols()) {
    if (cantFail(symbol.getName())!="__user_window") continue;
    ObjectDecoder decoder;
    auto decoded=decodeObjectFunction(object,symbol,decoder,features);
    if (!decoded) {consumeError(decoded.takeError());return {};}
    if (decoded->empty() ||
        decoder.opcodes->getName(decoded->back().inst.getOpcode())!="RET64" ||
        decoded->back().offset!=*wrapperReturn-cantFail(symbol.getAddress())) return {};
    std::string opcode;
    for (unsigned index=0;index+1<decoded->size();++index) {
      const auto &item=(*decoded)[index];
      StringRef name=decoder.opcodes->getName(item.inst.getOpcode());
      if (name.starts_with("NOOP")) continue;
      if (!opcode.empty() || item.inst.getFlags() || item.inst.getNumOperands() ||
          item.recovery || item.hasRelocation || (name!="STAC" && name!="CLAC")) return {};
      opcode=name.str();
    }
    return opcode;
  }
  return {};
}

// These source intrinsics transport RSP around inline-assembly calls. They
// cannot change AC; their stack/call lowering remains a separate obligation.
inline bool userWindowStackRegister(const CallBase &call) {
  const auto *intrinsic=dyn_cast<IntrinsicInst>(&call);
  if (!intrinsic || (intrinsic->getIntrinsicID()!=Intrinsic::read_register &&
      intrinsic->getIntrinsicID()!=Intrinsic::write_register)) return false;
  const auto *value=dyn_cast<MetadataAsValue>(call.getArgOperand(0));
  const auto *node=value?dyn_cast<MDNode>(value->getMetadata()):nullptr;
  const auto *name=node && node->getNumOperands()==1?
      dyn_cast<MDString>(node->getOperand(0)):nullptr;
  return name && name->getString()=="rsp";
}

// The token means only that a matching CLAC is owed. It does not save entry
// flags, assert ambient AC=1, or turn any address into ordinary kernel memory.
// Keep the initial implementation local: one nonnested source basic block,
// no real C call or escaping path. Other forms retain their source assembly.
inline unsigned liftUserWindows(Function &function,const MachineFeatures *features) {
  unsigned openId=koperation_data::descriptorId(*function.getParent(),"user_access_open");
  unsigned closeId=koperation_data::descriptorId(*function.getParent(),"user_access_close");
  if (!openId || !closeId) return 0;
  SmallVector<std::pair<CallBase *,CallBase *>> pairs;
  for (auto &block:function) {
    CallBase *open=nullptr;
    bool nested=false;
    for (auto &instruction:block) {
      auto *call=dyn_cast<CallBase>(&instruction);
      if (!call) continue;
      std::string opcode=userWindowOpcode(*call,features);
      if (opcode=="STAC") {
        if (open) nested=true;
        else open=call;
      } else if (opcode=="CLAC") {
        if (open && !nested) pairs.emplace_back(open,call);
        open=nullptr;nested=false;
      } else if (open && !call->isInlineAsm() && !isa<DbgInfoIntrinsic>(call) &&
          !userWindowStackRegister(*call)) {
        // No assumption that an ordinary source C ABI preserves AC.
        open=nullptr;nested=true;
      }
    }
  }
  for (auto [open,close]:pairs) {
    IRBuilder<> begin(open);begin.SetCurrentDebugLocation(open->getDebugLoc());
    Value *word=koperation_data::emitKoperation(begin,openId,openId,{},64,true);
    Value *token=begin.CreateIntToPtr(word,begin.getPtrTy(),"user.window.owed");
    IRBuilder<> end(close);end.SetCurrentDebugLocation(close->getDebugLoc());
    koperation_data::emitKoperation(end,closeId,closeId,{token},64,true);
    open->eraseFromParent();close->eraseFromParent();
  }
  return pairs.size();
}
} // namespace asm_lifter
