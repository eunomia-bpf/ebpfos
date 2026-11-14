// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "asm_user_window_opcode.h"
#include "asm_object_assembler.h"
#include "koperation_emitter.h"
#include "llvm/IR/Dominators.h"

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
      if (!opcode.empty() || !exactUserWindowTransition(item) ||
          (name!="STAC" && name!="CLAC")) return {};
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
// One opener must dominate the entire region and every close. A source loop
// may carry the same token, but no exit, nested opener or ordinary C call may
// escape its matching cleanup. Closed incoming paths cannot share that token.
inline unsigned liftUserWindows(Function &function,const MachineFeatures *features) {
  unsigned openId=koperation_data::descriptorId(*function.getParent(),"user_access_open");
  unsigned closeId=koperation_data::descriptorId(*function.getParent(),"user_access_close");
  if (!openId || !closeId) return 0;
  if (function.isDeclaration()) return 0;
  DominatorTree dominance(function);
  DenseMap<CallBase *,std::string> transitions;
  SmallVector<CallBase *> opens;
  for (auto &block:function) for (auto &instruction:block)
    if (auto *call=dyn_cast<CallBase>(&instruction)) {
      std::string opcode=userWindowOpcode(*call,features);
      if (!opcode.empty()) transitions[call]=opcode;
      if (opcode=="STAC") opens.push_back(call);
    }
  struct Region {CallBase *open;SmallVector<CallBase *> closes;};
  SmallVector<Region> regions;
  for (auto *open:opens) {
    // A matching pair inside an unmatched outer window is still nested.
    // Inspect every incoming path back to its latest transition or entry.
    SmallVector<std::pair<BasicBlock *,Instruction *>> incoming{
        {open->getParent(),open->getPrevNode()}};
    SmallPtrSet<Instruction *,32> beforeSeen;
    bool valid=true;
    while (!incoming.empty() && valid) {
      auto [block,begin]=incoming.pop_back_val();
      if (begin && !beforeSeen.insert(begin).second) continue;
      bool closed=false;
      for (auto *instruction=begin;instruction;instruction=instruction->getPrevNode())
        if (auto *call=dyn_cast<CallBase>(instruction)) {
          auto transition=transitions.find(call);
          if (transition==transitions.end()) continue;
          if (transition->second=="STAC") {valid=false;break;}
          closed=true;break;
        }
      if (valid && !closed)
        for (auto *previous:predecessors(block))
          incoming.push_back({previous,previous->getTerminator()});
    }
    if (!valid) continue;
    Region region{open,{}};
    SmallVector<Instruction *> work{open->getNextNode()};
    SmallPtrSet<Instruction *,32> seen;
    while (!work.empty() && valid) {
      Instruction *begin=work.pop_back_val();
      if (!begin || !seen.insert(begin).second) continue;
      // Also exclude an edge that re-enters the opener's block before it.
      if (!dominance.dominates(open,begin)) {valid=false;break;}
      bool closed=false;
      for (Instruction *instruction=begin;instruction;instruction=instruction->getNextNode()) {
        auto *call=dyn_cast<CallBase>(instruction);
        if (call) {
          auto transition=transitions.find(call);
          StringRef opcode=transition==transitions.end()?StringRef{}:transition->second;
          if (opcode=="STAC") {valid=false;break;}
          if (opcode=="CLAC") {
            if (!dominance.dominates(open,call)) {valid=false;break;}
            region.closes.push_back(call);closed=true;break;
          }
          if (!call->isInlineAsm() && !isa<DbgInfoIntrinsic>(call) &&
              !userWindowStackRegister(*call)) {valid=false;break;}
        }
      }
      if (!valid || closed) continue;
      auto *terminator=begin->getParent()->getTerminator();
      // Only explicit source branch/switch edges carry the token. Return,
      // unreachable and EH exits retain their original unlowered window.
      if (!isa<BranchInst>(terminator) && !isa<SwitchInst>(terminator) &&
          !isa<CallBrInst>(terminator)) {valid=false;break;}
      for (auto *next:successors(begin->getParent())) work.push_back(&next->front());
    }
    if (valid && !region.closes.empty()) regions.push_back(std::move(region));
  }
  unsigned pairs=0;
  for (auto &region:regions) {
    auto *open=region.open;
    IRBuilder<> begin(open);begin.SetCurrentDebugLocation(open->getDebugLoc());
    Value *word=koperation_data::emitSourceMemoryFreeKoperation(begin,openId,openId,{},64,true);
    Value *token=begin.CreateIntToPtr(word,begin.getPtrTy(),"user.window.owed");
    for (auto *close:region.closes) {
      IRBuilder<> end(close);end.SetCurrentDebugLocation(close->getDebugLoc());
      koperation_data::emitSourceMemoryFreeKoperation(end,closeId,closeId,{token},64,true);
      close->eraseFromParent();++pairs;
    }
    open->eraseFromParent();
  }
  return pairs;
}
} // namespace asm_lifter
