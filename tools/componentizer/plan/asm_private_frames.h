// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/BitVector.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/IR/CFG.h"

namespace asm_lifter {
// A private frame is a constant allocation below the caller's stack. Entry
// stacks, saved-register slots and frame addresses escaping into other state
// are deliberately outside this model. Alignment creates a private object;
// its padding is never guessed from the native caller's address.
class PrivateFramePlan {
  struct Point {
    uint64_t object=0;int64_t offset=0;unsigned alignment=1;
    bool operator==(const Point &other) const {return object==other.object && offset==other.offset && alignment==other.alignment;}
  };
  struct State {
    Point rsp;std::optional<Point> rbp;
    std::vector<std::optional<Point>> saves;
    bool touched=false,aligned=false;
    bool operator==(const State &other) const {
      return rsp==other.rsp && rbp==other.rbp && saves==other.saves &&
          touched==other.touched && aligned==other.aligned;
    }
  };
  struct Region {uint64_t size;Align alignment;Point parent;AllocaInst *storage=nullptr;unsigned accessAlignment=0;bool indexed=false;};
  struct Address {uint64_t object;WeakTrackingVH pointer,integer,offset;};
  SmallVector<Address> addresses;
  SmallVector<StoreInst *> initializers;
  std::map<uint64_t,State> states;
  std::map<uint64_t,Region> regions;
  bool enabled=false;
  static std::optional<unsigned> bank(unsigned number,ObjectDecoder &decoder) {
    auto reg=machineRegister(decoder.registers->getName(number));
    return reg?std::optional<unsigned>(reg->index):std::nullopt;
  }
public:
  bool analyze(ArrayRef<FunctionInstruction> instructions,const FunctionRegisterABI &abi,
      Function &function,ObjectDecoder &decoder,std::string &error) {
    for (const auto &item:instructions) for (unsigned i=0;i+4<item.inst.getNumOperands();++i) {
      const auto &inst=item.inst;
      if (!inst.getOperand(i).isReg() || !inst.getOperand(i+1).isImm() ||
          !inst.getOperand(i+2).isReg() || !inst.getOperand(i+3).isImm() || !inst.getOperand(i+4).isReg()) continue;
      auto base=bank(inst.getOperand(i).getReg(),decoder);
      enabled|=base && (*base==4 || *base==5);
    }
    if (!enabled) return true;
    auto fail=[&](StringRef message) {error=message.str();return false;};
    if (!abi.directionFlagClear || function.hasFnAttribute("ebpfos.asm.register-abi"))
      return fail("architectural stack memory requires an execution-context type");
    std::map<uint64_t,unsigned> indices;
    for (unsigned i=0;i<instructions.size();++i) indices[instructions[i].offset]=i;
    std::vector<uint64_t> work{0};states[0]=State{};
    while (!work.empty()) {
      uint64_t offset=work.back();work.pop_back();unsigned i=indices.at(offset);
      State state=states.at(offset);const auto &item=instructions[i];const auto &inst=item.inst;
      StringRef opcode=decoder.opcodes->getName(inst.getOpcode());const auto &desc=decoder.opcodes->get(inst.getOpcode());
      auto point=[&](unsigned reg)->std::optional<Point> {
        auto b=bank(reg,decoder);return b && *b==4?std::optional<Point>(state.rsp):b && *b==5?state.rbp:std::nullopt;
      };
      auto set=[&](unsigned reg,std::optional<Point> value) {
        auto b=bank(reg,decoder);
        if (b && *b==4) {if (!value) return false;state.rsp=*value;}
        else if (b && *b==5) state.rbp=value;
        return true;
      };
      bool handled=false;
      if (opcode=="PUSH64r" || opcode=="POP64r") {
        if (state.rsp.object) return fail("save-stack operation overlaps an allocated local frame");
        if (opcode=="PUSH64r") {state.saves.push_back(point(inst.getOperand(0).getReg()));state.rsp.offset-=8;}
        else {
          if (state.saves.empty() || bank(inst.getOperand(0).getReg(),decoder)==std::optional<unsigned>(4))
            return fail("unsupported local-frame stack restore");
          set(inst.getOperand(0).getReg(),state.saves.back());state.saves.pop_back();state.rsp.offset+=8;
        }
        handled=true;
      } else if (opcode=="MOV64rr") {
        auto source=point(inst.getOperand(1).getReg());auto target=bank(inst.getOperand(0).getReg(),decoder);
        if (source && (!target || (*target!=4 && *target!=5)))
          return fail("native frame address escapes its private stack object");
        if (!set(inst.getOperand(0).getReg(),source)) return fail("stack replacement requires an execution-context type");
        if (target && *target==4 && !state.rsp.object) {state.touched=false;state.aligned=false;}
        handled=true;
      } else if ((opcode=="SUB64ri8" || opcode=="SUB64ri32" || opcode=="ADD64ri8" ||
                  opcode=="ADD64ri32" || opcode=="AND64ri8" || opcode=="AND64ri32") &&
                 bank(inst.getOperand(0).getReg(),decoder)==std::optional<unsigned>(4)) {
        if (inst.getNumOperands()!=3 || !inst.getOperand(2).isImm() ||
            inst.getOperand(0).getReg()!=inst.getOperand(1).getReg()) return fail("unsupported local-frame adjustment");
        int64_t amount=inst.getOperand(2).getImm();
        if (opcode.starts_with("SUB")) {
          if (amount<=0 || state.rsp.object) return fail("local frame requires a constant allocation");
          uint64_t id=offset+1;
          regions.emplace(id,Region{uint64_t(amount),Align(1),state.rsp});
          state.rsp=Point{id,0};state.touched=false;state.aligned=false;
        } else if (opcode.starts_with("AND")) {
          uint64_t alignment=uint64_t(-amount);
          if (!state.rsp.object || state.rsp.offset || state.touched || state.aligned ||
              (state.rbp && state.rbp->object==state.rsp.object) ||
              amount>=0 || !isPowerOf2_64(alignment)) return fail("local frame alignment requires an unused allocation");
          regions.at(state.rsp.object).alignment=Align(alignment);
          state.rsp.alignment=alignment;state.aligned=true;
        } else {
          state.rsp.offset+=amount;
          if (state.rsp.object && !state.aligned &&
              state.rsp.offset==int64_t(regions.at(state.rsp.object).size)) {
            state.rsp=regions.at(state.rsp.object).parent;state.touched=false;
          }
        }
        handled=true;
      }
      for (unsigned first=0;first+4<inst.getNumOperands();++first) {
        if (!inst.getOperand(first).isReg() || !inst.getOperand(first+1).isImm() ||
            !inst.getOperand(first+2).isReg() || !inst.getOperand(first+3).isImm() ||
            !inst.getOperand(first+4).isReg()) continue;
        auto base=point(inst.getOperand(first).getReg());
        if (!base) continue;
        if (!base->object) return fail("incoming or saved stack memory requires an execution-context type");
        if (desc.isCall() || opcode.starts_with("LEA")) return fail("native frame address escapes its private stack object");
        auto &region=regions.at(base->object);
        region.indexed|=bool(inst.getOperand(first+2).getReg());
        if (!region.accessAlignment || base->alignment<region.accessAlignment) region.accessAlignment=base->alignment;
        state.touched=true;
      }
      if (!handled) {
        for (unsigned d=0;d<desc.getNumDefs() && d<inst.getNumOperands();++d) {
          if (!inst.getOperand(d).isReg()) continue;
          auto b=bank(inst.getOperand(d).getReg(),decoder);
          if (b && *b==4) return fail("unsupported local-frame stack update");
          if (b && *b==5) state.rbp.reset();
        }
        // Frame pointers may participate only in the memory operands above.
        for (unsigned operand=desc.getNumDefs();operand<inst.getNumOperands();++operand) {
          if (!inst.getOperand(operand).isReg() || !point(inst.getOperand(operand).getReg())) continue;
          bool memoryBase=operand+4<inst.getNumOperands() && inst.getOperand(operand+1).isImm() &&
              inst.getOperand(operand+2).isReg() && inst.getOperand(operand+3).isImm() && inst.getOperand(operand+4).isReg();
          if (!memoryBase) return fail("native frame address is used outside a local memory operand");
        }
      }
      if (desc.isReturn()) {
        if (!(state.rsp==Point{}) || !state.saves.empty()) return fail("local frame is not restored at return");
        continue;
      }
      std::vector<uint64_t> successors;
      if (item.recovery) successors.push_back(*item.recovery);
      if (desc.isBranch()) {
        if (!item.branch) return fail("local frame has an external transfer");
        successors.push_back(*item.branch);
        if (desc.isConditionalBranch() && !item.rangeEnd && i+1<instructions.size()) successors.push_back(instructions[i+1].offset);
      } else {
        if (desc.isCall()) return fail("local frame call requires stack argument and escape analysis");
        if (!item.rangeEnd && i+1<instructions.size()) successors.push_back(instructions[i+1].offset);
      }
      for (uint64_t next:successors) {
        auto [found,added]=states.emplace(next,state);
        if (added) work.push_back(next);
        else {
          auto merged=found->second;
          // Access and alignment history constrain later adjustments; they
          // are may-facts. An untouched predecessor cannot erase a touch on
          // another edge. Stack objects, offsets and aliases must still agree.
          merged.touched|=state.touched;merged.aligned|=state.aligned;
          State comparable=state;comparable.touched=merged.touched;comparable.aligned=merged.aligned;
          if (!(merged==comparable)) return fail("inconsistent private-frame state at CFG join");
          if (!(merged==found->second)) {found->second=merged;work.push_back(next);}
        }
      }
    }
    for (auto &[id,region]:regions)
      if (region.accessAlignment) region.alignment=std::min(region.alignment,Align(region.accessAlignment));
    return true;
  }
  void allocate(IRBuilder<> &builder) {
    for (auto &[id,region]:regions) {
      region.storage=builder.CreateAlloca(ArrayType::get(builder.getInt8Ty(),region.size),nullptr,"native.local.frame");
      region.storage->setAlignment(region.alignment);
      for (uint64_t i=0;i<region.size;++i) {
        Value *unknown=builder.CreateFreeze(PoisonValue::get(builder.getInt8Ty()),"unbound.frame.byte");
        initializers.push_back(builder.CreateStore(unknown,builder.CreateGEP(builder.getInt8Ty(),region.storage,builder.getInt64(i))));
      }
    }
  }
  Value *address(IRBuilder<> &builder,ObjectDecoder &decoder,uint64_t pc,const MCInst &inst,
      unsigned first,unsigned bytes,const std::function<Value *(unsigned)> &read,std::string &error) {
    if (!enabled || !states.count(pc)) return nullptr;
    auto base=bank(inst.getOperand(first).getReg(),decoder);auto &state=states.at(pc);
    auto point=base && *base==4?std::optional<Point>(state.rsp):base && *base==5?state.rbp:std::nullopt;
    if (!point || !point->object) return nullptr;
    auto &region=regions.at(point->object);int64_t offset=point->offset+inst.getOperand(first+3).getImm();
    unsigned index=inst.getOperand(first+2).getReg();
    if (!index && (offset<0 || uint64_t(offset)>region.size || bytes>region.size-uint64_t(offset)))
      {error="local memory access exceeds its allocated frame";return nullptr;}
    Value *relative=builder.getInt64(offset);
    if (index) {
      Value *value=read(index);if (!value) return nullptr;
      relative=builder.CreateAdd(relative,builder.CreateMul(builder.CreateZExtOrTrunc(value,builder.getInt64Ty()),
          builder.getInt64(inst.getOperand(first+1).getImm())));
    }
    auto *pointer=builder.CreateGEP(builder.getInt8Ty(),region.storage,relative);
    auto *integer=builder.CreatePtrToInt(pointer,builder.getInt64Ty());
    addresses.push_back({point->object,pointer,integer,relative});
    return integer;
  }
  // Dynamic GEPs prevent scalar replacement from proving that the frozen
  // initial bytes are dead. Prove bounds and definite initialization before
  // removing those stores. No value, bound, alignment or source CFG is changed.
  bool validateIndexed(Function &function,ScalarEvolution &evolution,LazyValueInfo &ranges,
                       DominatorTree &dominators,std::string &error) {
    if (llvm::none_of(regions,[](const auto &entry) {return entry.second.indexed;})) return true;
    struct Reference {uint64_t object;Value *offset;int64_t bias;};
    std::function<std::optional<Reference>(Value *)> resolve=[&](Value *pointer)->std::optional<Reference> {
      for (const auto &[id,region]:regions) if (region.storage==pointer)
        return Reference{id,ConstantInt::get(Type::getInt64Ty(function.getContext()),0),0};
      for (const auto &address:addresses)
        if (address.pointer==pointer || address.integer==pointer)
          return Reference{address.object,address.offset,0};
      if (auto *gep=dyn_cast<GetElementPtrInst>(pointer)) {
        APInt offset(64,0);
        if (gep->accumulateConstantOffset(function.getParent()->getDataLayout(),offset))
          if (auto base=resolve(gep->getPointerOperand())) {base->bias+=offset.getSExtValue();return base;}
      }
      if (auto *cast=dyn_cast<CastInst>(pointer))
        if (isa<IntToPtrInst>(cast) || isa<PtrToIntInst>(cast) || isa<BitCastInst>(cast))
          return resolve(cast->getOperand(0));
      return std::nullopt;
    };
    struct Access {Instruction *instruction;uint64_t object,lo,hi,bytes;const SCEV *offset;bool store;};
    SmallVector<Access> accesses;
    SmallPtrSet<Instruction *,32> initialization;
    for (auto *store:initializers) initialization.insert(store);
    for (auto &block:function) for (auto &instruction:block) {
      if (initialization.count(&instruction)) continue;
      auto *load=dyn_cast<LoadInst>(&instruction);auto *store=dyn_cast<StoreInst>(&instruction);
      if (!load && !store) continue;
      Value *pointer=load?load->getPointerOperand():store->getPointerOperand();
      auto reference=resolve(pointer);
      if (!reference) {
        // Reject an unrecognized address derived from a private allocation.
        // A value loaded from a frame is data, not an alias of the frame.
        SmallPtrSet<Value *,32> visited;SmallVector<Value *> work{pointer};
        while (!work.empty()) {
          Value *value=work.pop_back_val();if (!visited.insert(value).second) continue;
          for (const auto &[id,region]:regions) if (region.indexed && value==region.storage) {
            error="indexed local memory address could not be reconstructed";return false;
          }
          if (auto *instruction=dyn_cast<Instruction>(value))
            if (!isa<LoadInst>(instruction) && !instruction->mayHaveSideEffects())
              for (Value *operand:instruction->operands()) work.push_back(operand);
        }
        continue;
      }
      if (!regions.at(reference->object).indexed) continue;
      auto &region=regions.at(reference->object);
      Type *type=load?load->getType():store->getValueOperand()->getType();
      uint64_t bytes=function.getParent()->getDataLayout().getTypeStoreSize(type);
      const SCEV *offset=evolution.getAddExpr(evolution.getSCEV(reference->offset),
          evolution.getConstant(APInt(64,reference->bias)));
      auto range=evolution.getUnsignedRange(offset);
      // LVI contributes facts from the original branch edges. Querying at
      // the memory instruction avoids assuming a guard on a different path.
      // LVI's range for a widened arithmetic expression can lose a branch
      // fact about its narrow operand. Transfer that fact through the exact
      // integer operations, including their original modular arithmetic.
      // No no-wrap fact or native register extension is assumed.
      using Constraints=std::map<Value *,ConstantRange>;
      std::function<ConstantRange(Value *,unsigned,BasicBlock *,BasicBlock *,const Constraints &)> contextualRange =
          [&](Value *value,unsigned depth,BasicBlock *from,BasicBlock *to,const Constraints &constraints)->ConstantRange {
        auto query=[&](Value *input) {
          auto known=from?ranges.getConstantRangeOnEdge(input,from,to):
              ranges.getConstantRange(input,&instruction,false);
          if (auto found=constraints.find(input);found!=constraints.end())
            known=known.intersectWith(found->second);
          return known;
        };
        auto known=query(value);
        if (!depth) return known;
        auto *operation=dyn_cast<Instruction>(value);
        if (!operation || !value->getType()->isIntegerTy()) return known;
        auto operand=[&](unsigned index) {
          return contextualRange(operation->getOperand(index),depth-1,from,to,constraints);
        };
        std::optional<ConstantRange> transferred;
        if (auto *phi=dyn_cast<PHINode>(operation)) {
          ConstantRange joined(known.getBitWidth(),false);
          for (unsigned i=0;i<phi->getNumIncomingValues();++i) {
            auto *predecessor=phi->getIncomingBlock(i);bool possible=true;
            // Crossing a PHI changes dynamic SSA versions on backedges.
            // Carry only immutable argument facts, then derive the selected
            // incoming versions' constraints from the sibling outputs.
            Constraints incoming;
            for (const auto &[value,range]:constraints)
              if (isa<Argument>(value)) incoming.emplace(value,range);
            if (dominators.dominates(phi->getParent(),from?from:instruction.getParent()))
              for (auto &peer:phi->getParent()->phis()) {
                if (&peer==phi || !peer.getType()->isIntegerTy()) continue;
                auto *input=peer.getIncomingValueForBlock(predecessor);
                auto expected=query(&peer);
                if (!expected.isFullSet()) {
                  auto range=expected;
                  if (auto found=incoming.find(input);found!=incoming.end()) range=range.intersectWith(found->second);
                  incoming.insert_or_assign(input,range);
                }
                if (!expected.isFullSet() && expected.intersectWith(
                    ranges.getConstantRangeOnEdge(input,predecessor,phi->getParent())).isEmptySet()) {
                  possible=false;break;
                }
              }
            if (possible) joined=joined.unionWith(contextualRange(phi->getIncomingValue(i),
                depth-1,predecessor,phi->getParent(),incoming));
          }
          transferred=joined;
        } else switch (operation->getOpcode()) {
        case Instruction::ZExt: transferred=operand(0).zeroExtend(known.getBitWidth());break;
        case Instruction::SExt: transferred=operand(0).signExtend(known.getBitWidth());break;
        case Instruction::Trunc: transferred=operand(0).truncate(known.getBitWidth());break;
        case Instruction::Add: transferred=operand(0).add(operand(1));break;
        case Instruction::Sub: transferred=operand(0).sub(operand(1));break;
        case Instruction::Mul: transferred=operand(0).multiply(operand(1));break;
        case Instruction::And: transferred=operand(0).binaryAnd(operand(1));break;
        case Instruction::Shl: transferred=operand(0).shl(operand(1));break;
        case Instruction::LShr: transferred=operand(0).lshr(operand(1));break;
        default: break;
        }
        return transferred?known.intersectWith(*transferred):known;
      };
      auto context=contextualRange(reference->offset,16,nullptr,nullptr,{});
      context=context.add(ConstantRange(APInt(64,reference->bias)));
      range=range.intersectWith(context);
      if (range.isEmptySet() || range.getUnsignedMax().getActiveBits()>63 ||
          range.getUnsignedMax().getZExtValue()>region.size ||
          bytes>region.size-range.getUnsignedMax().getZExtValue()) {
        error=(Twine("indexed local memory access lacks a proved frame bound at ")+block.getName()).str();return false;
      }
      accesses.push_back({&instruction,reference->object,range.getUnsignedMin().getZExtValue(),
          range.getUnsignedMax().getZExtValue(),bytes,offset,bool(store)});
    }
    using Facts=std::map<uint64_t,BitVector>;
    Facts empty,full;
    for (auto &[id,region]:regions) if (region.indexed) {
      empty.emplace(id,BitVector(region.size));full.emplace(id,BitVector(region.size,true));
    }
    // A counted loop can initialize an array even though each individual
    // variable store has an empty intersection of possible locations. Carry
    // its guaranteed writes only across the actual exit edge. A bypass edge
    // contributes no such facts. Both dominance checks are needed: the store
    // must execute on every backedge and on the exiting iteration.
    std::map<std::pair<BasicBlock *,BasicBlock *>,Facts> exitWrites;
    for (const auto &access:accesses) if (access.store) {
      auto *recurrence=dyn_cast<SCEVAddRecExpr>(access.offset);
      if (!recurrence || !recurrence->isAffine()) continue;
      const Loop *loop=recurrence->getLoop();
      BasicBlock *exiting=loop->getExitingBlock(),*exit=loop->getExitBlock(),*latch=loop->getLoopLatch();
      if (!exiting || !exit || !latch ||
          !dominators.dominates(access.instruction->getParent(),exiting) ||
          !dominators.dominates(access.instruction->getParent(),latch)) continue;
      unsigned count=evolution.getSmallConstantTripCount(loop,exiting);
      // A following fill can start at the exact exit value of an earlier
      // counted loop. Evaluate that recurrence outside the current loop.
      auto *start=dyn_cast<SCEVConstant>(evolution.getSCEVAtScope(recurrence->getStart(),loop->getParentLoop()));
      auto *stride=dyn_cast<SCEVConstant>(recurrence->getStepRecurrence(evolution));
      if (!count || !start || !stride) continue;
      // Evaluate in a wider integer, without assuming native no-wrap flags.
      APInt first=start->getAPInt().zext(128),step=stride->getAPInt().sext(128);
      APInt last=first+step*APInt(128,count-1);
      uint64_t size=regions.at(access.object).size;
      if (first.getActiveBits()>63 || last.isNegative() || last.getActiveBits()>63 ||
          first.getZExtValue()>size || last.getZExtValue()>size ||
          access.bytes>size-std::max(first.getZExtValue(),last.getZExtValue())) continue;
      auto [found,added]=exitWrites.emplace(std::make_pair(exiting,exit),empty);
      APInt position=first;
      for (unsigned iteration=0;iteration<(step.isZero()?1:count);++iteration,position+=step) {
        uint64_t offset=position.getZExtValue();
        found->second.at(access.object).set(offset,offset+access.bytes);
      }
    }
    std::map<BasicBlock *,Facts> incoming,outgoing;
    for (auto &block:function) {incoming[&block]=full;outgoing[&block]=full;}
    auto stores=[&](BasicBlock *block,Facts &facts) {
      for (const auto &access:accesses) if (access.store && access.instruction->getParent()==block)
        // A variable store definitely writes only the intersection of its
        // possible spans, never the union of locations it might write.
        if (access.hi<access.lo+access.bytes) facts.at(access.object).set(access.hi,access.lo+access.bytes);
    };
    bool changed;
    do {
      changed=false;
      for (auto &block:function) {
        Facts facts=(&block==&function.getEntryBlock() || pred_empty(&block))?empty:full;
        for (auto *predecessor:predecessors(&block)) {
          Facts edge=outgoing.at(predecessor);
          if (auto found=exitWrites.find({predecessor,&block});found!=exitWrites.end())
            for (auto &[id,bits]:edge) bits|=found->second.at(id);
          for (auto &[id,bits]:facts) bits&=edge.at(id);
        }
        incoming[&block]=facts;stores(&block,facts);
        if (outgoing.at(&block)!=facts) {outgoing[&block]=std::move(facts);changed=true;}
      }
    } while (changed);
    for (auto &block:function) {
      Facts facts=incoming.at(&block);
      for (const auto &access:accesses) if (access.instruction->getParent()==&block) {
        if (!access.store) {
          bool initialized=true;
          for (uint64_t byte=access.lo;byte<access.hi+access.bytes;++byte)
            if (!facts.at(access.object).test(byte)) {initialized=false;break;}
          // A dominating store at the same dynamic offset also proves the
          // read. This covers computed spill/reload pairs inside a loop.
          if (!initialized) for (const auto &writer:accesses) {
            if (!writer.store || writer.object!=access.object ||
                !dominators.dominates(writer.instruction,access.instruction)) continue;
            const SCEV *delta=evolution.getMinusSCEV(access.offset,writer.offset);
            auto *constant=dyn_cast<SCEVConstant>(delta);
            if (constant && !constant->getAPInt().isNegative() &&
                constant->getAPInt().getLimitedValue()<=writer.bytes &&
                access.bytes<=writer.bytes-constant->getAPInt().getLimitedValue()) {initialized=true;break;}
          }
          if (!initialized) {error=(Twine("indexed local memory reads bytes not definitely initialized at ")+block.getName()).str();return false;}
        } else if (access.hi<access.lo+access.bytes)
          facts.at(access.object).set(access.hi,access.lo+access.bytes);
      }
    }
    for (auto *store:initializers)
      if (auto reference=resolve(store->getPointerOperand()))
        if (regions.at(reference->object).indexed) {
          auto *unknown=cast<FreezeInst>(store->getValueOperand());store->eraseFromParent();
          if (unknown->use_empty()) unknown->eraseFromParent();
        }
    return true;
  }
  bool hasStorage() const {return !regions.empty();}
};
} // namespace asm_lifter
