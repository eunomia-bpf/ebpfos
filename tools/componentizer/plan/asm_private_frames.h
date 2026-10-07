// SPDX-License-Identifier: GPL-2.0-only
#pragma once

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
  struct Region {uint64_t size;Align alignment;Point parent;AllocaInst *storage=nullptr;unsigned accessAlignment=0;};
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
        if (inst.getOperand(first+2).getReg()) return fail("indexed local stack memory needs a bounded frame index");
        auto &region=regions.at(base->object);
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
      if (desc.isBranch()) {
        if (!item.branch) return fail("local frame has an external transfer");
        successors.push_back(*item.branch);
        if (desc.isConditionalBranch() && i+1<instructions.size()) successors.push_back(instructions[i+1].offset);
      } else {
        if (desc.isCall()) return fail("local frame call requires stack argument and escape analysis");
        if (i+1<instructions.size()) successors.push_back(instructions[i+1].offset);
      }
      for (uint64_t next:successors) {
        auto [found,added]=states.emplace(next,state);
        if (added) work.push_back(next);
        else if (!(found->second==state)) return fail("inconsistent private-frame state at CFG join");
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
        builder.CreateStore(unknown,builder.CreateGEP(builder.getInt8Ty(),region.storage,builder.getInt64(i)));
      }
    }
  }
  Value *address(IRBuilder<> &builder,ObjectDecoder &decoder,uint64_t pc,const MCInst &inst,
      unsigned first,unsigned bytes,std::string &error) {
    if (!enabled || !states.count(pc)) return nullptr;
    auto base=bank(inst.getOperand(first).getReg(),decoder);auto &state=states.at(pc);
    auto point=base && *base==4?std::optional<Point>(state.rsp):base && *base==5?state.rbp:std::nullopt;
    if (!point || !point->object) return nullptr;
    auto &region=regions.at(point->object);int64_t offset=point->offset+inst.getOperand(first+3).getImm();
    if (offset<0 || uint64_t(offset)>region.size || bytes>region.size-uint64_t(offset) ||
        inst.getOperand(first+2).getReg()) {error="local memory access exceeds its allocated frame";return nullptr;}
    auto *pointer=builder.CreateGEP(builder.getInt8Ty(),region.storage,builder.getInt64(offset));
    return builder.CreatePtrToInt(pointer,builder.getInt64Ty());
  }
  bool hasStorage() const {return !regions.empty();}
};
} // namespace asm_lifter
