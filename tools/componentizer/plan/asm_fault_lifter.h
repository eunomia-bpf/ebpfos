// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "asm_object_assembler.h"
#include "koperation_emitter.h"
#include "llvm/IR/CFG.h"

namespace asm_lifter {
// A source register result can be unbound when Linux recovers before its MOV
// writes that register. Accept this only when the caller cannot observe it on
// that recovery edge. PHI uses are observations on their incoming edges.
inline bool resultObservedFrom(CallBrInst &source,BasicBlock *destination) {
  SmallVector<BasicBlock *> pending{destination};SmallPtrSet<BasicBlock *,32> reachable;
  while (!pending.empty()) {
    auto *block=pending.pop_back_val();
    if (block==source.getParent() || !reachable.insert(block).second) continue;
    for (auto *next:successors(block)) pending.push_back(next);
  }
  for (Use &use:source.uses()) {
    auto *instruction=dyn_cast<Instruction>(use.getUser());if (!instruction) return true;
    if (isa<DbgInfoIntrinsic>(instruction)) continue;
    auto *phi=dyn_cast<PHINode>(instruction);
    if (phi && phi->getParent()==destination &&
        phi->getIncomingBlock(use.getOperandNo())==source.getParent()) return true;
    if (reachable.contains(phi?phi->getIncomingBlock(use.getOperandNo()):instruction->getParent())) return true;
  }
  return false;
}

inline bool liftFaultLoad(CallBase *source,InlineAsm *assembly) {
  auto *branch=dyn_cast<CallBrInst>(source);
  if ((!branch && !isa<CallInst>(source)) || !source->getType()->isIntegerTy() || !assembly->hasSideEffects() ||
      assembly->getDialect()!=InlineAsm::AD_ATT || assembly->canThrow() ||
      source->getNumOperandBundles()) return false;
  InlineBindings binding;
  if (!binding.bind(*source,*assembly) || binding.abi.outputs.size()!=1 ||
      !binding.abi.conditionOutputs.empty()) return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(),binding.operands,expanded,true)) return false;
  auto assembled=assembleTemplate(".text\n__fault_load:\n"+expanded+
      "\n.text\n__fault_load_end:\nretq\n"+[&] {
        std::string labels;
        for (unsigned i=1;i<=binding.labels;++i)
          labels+="__inline_mc_exit_"+std::to_string(i)+":\nretq\n";
        return labels;
      }());
  if (!assembled) {consumeError(assembled.takeError());return false;}
  auto &object=*assembled->getBinary();
  std::optional<SectionLocation> start,end;
  std::map<unsigned,SectionLocation> exits;
  for (auto symbol:object.symbols()) {
    auto section=symbol.getSection();if (!section) {consumeError(section.takeError());return false;}
    if (*section==object.section_end()) continue;
    SectionLocation location{**section,cantFail(symbol.getAddress())-(*section)->getAddress()};
    StringRef name=cantFail(symbol.getName());
    if (name=="__fault_load") start=location;
    if (name=="__fault_load_end") end=location;
    if (name.consume_front("__inline_mc_exit_")) {
      unsigned index;if (name.getAsInteger(10,index)) return false;
      exits.emplace(index,location);
    }
  }
  if (!start || !end || start->section!=end->section || end->offset<=start->offset) return false;
  auto records=readLinuxSections(object);
  if (!records) {consumeError(records.takeError());return false;}
  if (records->size()!=1 || records->front().kind!="__ex_table" ||
      !(records->front().original==*start)) return false;
  unsigned exception=records->front().data;
  if ((branch && exception!=3) || (!branch &&
      (exception!=20 || !(records->front().replacement==*end)))) return false;
  unsigned recovery=0;
  for (const auto &[index,location]:exits)
    if (location==records->front().replacement) recovery=index;
  if (branch && (!recovery || recovery>binding.labels)) return false;
  ObjectDecoder decoder;
  auto decoded=decodeFunctionRange(object,*start,end->offset-start->offset,0,
      *start,end->offset-start->offset,decoder);
  if (!decoded) {consumeError(decoded.takeError());return false;}
  if (decoded->size()!=1 || decoded->front().hasRelocation) return false;
  const MCInst &instruction=decoded->front().inst;
  StringRef opcode=decoder.opcodes->getName(instruction.getOpcode());
  auto load=faultLoadOpcode(opcode);
  unsigned width=load.registerBits;
  if (!width || source->getType()->getIntegerBitWidth()!=width ||
      (instruction.getFlags() && !(width==16 && instruction.getFlags()==decoder.operandSizePrefix)) ||
      instruction.getNumOperands()!=6) return false;
  if (exception==20 && opcode!="MOV64rm") return false;
  auto destination=machineRegister(decoder.registers->getName(instruction.getOperand(0).getReg()));
  auto output=machineRegister(binding.abi.outputs.front());
  if (!destination || !output || destination->index!=output->index ||
      destination->bits!=width || output->bits!=width || destination->shift) return false;
  auto incoming=[&](unsigned reg)->Value * {
    auto wanted=machineRegister(decoder.registers->getName(reg));if (!wanted) return nullptr;
    for (unsigned index=0;index<binding.abi.inputs.size();++index)
      if (auto actual=machineRegister(binding.abi.inputs[index]);actual &&
          actual->index==wanted->index && actual->bits==wanted->bits && !actual->shift)
        return binding.arguments[index];
    return nullptr;
  };
  if (!instruction.getOperand(1).isReg() || !instruction.getOperand(2).isImm() ||
      !instruction.getOperand(3).isReg() || !instruction.getOperand(4).isImm() ||
      !instruction.getOperand(5).isReg() || instruction.getOperand(5).getReg()) return false;
  Value *base=incoming(instruction.getOperand(1).getReg());
  Value *index=instruction.getOperand(3).getReg()?incoming(instruction.getOperand(3).getReg()):nullptr;
  if (!base || (instruction.getOperand(3).getReg() && !index)) return false;
  auto addressWord=[](Value *value) {return value &&
      ((value->getType()->isPointerTy() && !value->getType()->getPointerAddressSpace()) ||
       value->getType()->isIntegerTy(64));};
  if (!addressWord(base) || (index && !addressWord(index))) return false;
  if (!base->getType()->isPointerTy() ||
      (index && !index->getType()->isIntegerTy(64))) return false;
  int64_t scale=instruction.getOperand(2).getImm();
  if (scale!=1 && scale!=2 && scale!=4 && scale!=8) return false;
  Value *previous=incoming(instruction.getOperand(0).getReg());
  if (branch && resultObservedFrom(*branch,branch->getIndirectDest(recovery-1)) &&
      (!previous || previous->getType()!=source->getType())) return false;
  unsigned descriptor=koperation_data::descriptorId(*source->getModule(),
      load.descriptor);
  if (!descriptor) return false;
  IRBuilder<> builder(source);builder.SetCurrentDebugLocation(source->getDebugLoc());
  auto integer=[&](Value *value)->Value * {return value->getType()->isPointerTy()?
      builder.CreatePtrToInt(value,builder.getInt64Ty()):value;};
  Value *offset=builder.getInt64(instruction.getOperand(4).getImm());
  if (index) offset=builder.CreateAdd(offset,builder.CreateMul(integer(index),builder.getInt64(scale)));
  Value *address=builder.CreateGEP(builder.getInt8Ty(),base,offset);
  IRBuilder<> entry(&*source->getFunction()->getEntryBlock().getFirstInsertionPt());
  auto *status=entry.CreateAlloca(builder.getInt32Ty(),nullptr,"asm.fault");
  builder.CreateStore(builder.getInt32(0),status);
  Value *value=koperation_data::emitKoperation(builder,descriptor,(uint64_t(descriptor)<<8)|exception,
      {builder.getInt64(0),address,status},64,true);
  ebpfos::describeKoperationMemory(*cast<CallInst>(cast<ExtractValueInst>(value)->getAggregateOperand()),
      1,load.memoryBits/8,false);
  if (!branch) {source->replaceAllUsesWith(value);source->eraseFromParent();return true;}
  Value *fault=builder.CreateICmpNE(builder.CreateLoad(builder.getInt32Ty(),status),builder.getInt32(0));
  value=builder.CreateTruncOrBitCast(value,source->getType());
  if (previous) value=builder.CreateSelect(fault,previous,value);
  source->replaceAllUsesWith(value);
  auto *choice=builder.CreateSwitch(builder.CreateSelect(fault,builder.getInt32(recovery),builder.getInt32(0)),
      branch->getDefaultDest(),binding.labels);
  for (unsigned label=0;label<binding.labels;++label)
    choice->addCase(builder.getInt32(label+1),branch->getIndirectDest(label));
  branch->eraseFromParent();return true;
}
} // namespace asm_lifter
