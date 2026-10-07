// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_function_lifter.h"
#include "llvm/IR/CFG.h"
#include <deque>

namespace asm_lifter {
// Facts about native source state, not an instruction lowering. In particular
// this analysis neither replaces GS accesses nor grants pointer provenance.
enum class DirectionFlag { Unreachable, Clear, Set, Unknown };
inline DirectionFlag joinDirection(DirectionFlag a,DirectionFlag b) {
  if (a==DirectionFlag::Unreachable) return b;
  if (b==DirectionFlag::Unreachable || a==b) return a;
  return DirectionFlag::Unknown;
}

// Bind operand syntax from LLVM constraints solely to decode the opcode.
// Addresses/register values are not evaluated or used as memory facts.
inline bool directionAssembly(CallBase &call,InlineAsm &assembly,std::string &text) {
  std::vector<BoundOperand> operands;
  unsigned argument=0,result=0,scratch=10;
  auto resultType=[&]() -> Type * {
    if (auto *structure=dyn_cast<StructType>(call.getType()))
      return result<structure->getNumElements()?structure->getElementType(result++):nullptr;
    return result++==0?call.getType():nullptr;
  };
  auto registerOperand=[&](StringRef code,Type *type,BoundOperand &bound) {
    unsigned bits=type && type->isPointerTy()?64:
        type && type->isIntegerTy()?type->getIntegerBitWidth():0;
    if (!bits || bits>64) return false;
    if (code=="r" || code=="q" || code=="er") {
      if (scratch>15) return false;
      bound.reg="r"+std::to_string(scratch);
      bound.text=registerText(scratch++,bits);return true;
    }
    if (!code.consume_front("{") || !code.consume_back("}")) return false;
    auto fixed=machineRegister(code.upper());if (!fixed) return false;
    static const char *names[]={"rax","rcx","rdx","rbx","rsp","rbp","rsi","rdi"};
    std::string name=fixed->index<8?names[fixed->index]:"r"+std::to_string(fixed->index);
    // This subset uses full-width fixed registers (including Clang's {ax}
    // spelling). Narrow fixed-register bindings need their own alias syntax.
    if (bits!=64) return false;
    bound.text="%"+name;return true;
  };
  for (const auto &constraint:assembly.ParseConstraints()) {
    if (constraint.Type==InlineAsm::isClobber) continue;
    if (constraint.isMultipleAlternative || constraint.Codes.size()!=1) return false;
    StringRef code=constraint.Codes.front();BoundOperand bound;
    if (constraint.isIndirect) {
      if (code!="m" || argument>=call.arg_size() ||
          !call.getArgOperand(argument++)->getType()->isPointerTy()) return false;
      bound.text="(%r11)";
    } else if (constraint.Type==InlineAsm::isOutput) {
      Type *type=resultType();if (!type) return false;
      if (code.starts_with("{@cc")) bound.text="%ebpfos_unbound_flag";
      else if (!registerOperand(code,type,bound)) return false;
    } else if (constraint.Type==InlineAsm::isInput) {
      if (argument>=call.arg_size()) return false;
      Value *value=call.getArgOperand(argument++);unsigned tied=0;
      if (!code.getAsInteger(10,tied)) {
        if (tied>=operands.size()) return false;
        bound=operands[tied];
      } else if (code=="i" || code=="n") {
        auto *constant=dyn_cast<ConstantInt>(value);
        if (!constant || constant->getBitWidth()>64) return false;
        bound.text="$"+std::to_string(constant->getSExtValue());
      } else if (!registerOperand(code,value->getType(),bound)) return false;
    } else return false;
    operands.push_back(std::move(bound));
  }
  if (argument!=call.arg_size()) return false;
  return expand(assembly.getAsmString(),operands,text,true);
}

inline DirectionFlag assemblyDirection(CallBase &call,DirectionFlag state) {
  auto &assembly=*cast<InlineAsm>(call.getCalledOperand());
  if (StringRef(assembly.getAsmString()).trim().empty()) return state;
  if (assembly.getDialect()!=InlineAsm::AD_ATT) return DirectionFlag::Unknown;
  std::string text;if (!directionAssembly(call,assembly,text)) return DirectionFlag::Unknown;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  // Metadata and asm-local control flow must be interpreted before this
  // straight-line analysis; partial parses never establish a direction fact.
  if (!parse(text,instructions,registers,opcodes,{},true)) return DirectionFlag::Unknown;
  for (const auto &instruction:instructions) {
    StringRef opcode=opcodes->getName(instruction.getOpcode());
    const auto &description=opcodes->get(instruction.getOpcode());
    if (description.isCall() || description.isBranch() || description.isReturn())
      return DirectionFlag::Unknown;
    if (opcode=="CLD") {state=DirectionFlag::Clear;continue;}
    if (opcode=="STD") {state=DirectionFlag::Set;continue;}
    if (opcode=="LOCK_PREFIX") continue;
    bool arithmetic=false;
    for (StringRef family:{"INC","DEC","CMPXCHG","ADD","SUB","ADC","SBB","CMP","TEST",
                          "XOR","AND","OR","NOT","NEG","SHL","SHR","SAR","IMUL",
                          "MUL","DIV","IDIV","BSF","BSR","BT","POPCNT","LZCNT","TZCNT"})
      arithmetic|=opcode.starts_with(family);
    // These x86 arithmetic families do not modify DF, including their LOCK
    // forms. MC models other FLAGS/DF writes conservatively as unknown.
    if (arithmetic) continue;
    if (description.hasUnmodeledSideEffects()) return DirectionFlag::Unknown;
    for (unsigned number:description.implicit_defs()) {
      StringRef name=registers->getName(number);
      if (name=="DF" || name=="EFLAGS" || name=="RFLAGS") return DirectionFlag::Unknown;
    }
  }
  return state;
}

class SourceDirectionFlags {
  std::map<const Function *,std::map<const Instruction *,DirectionFlag>> cache;
  static DirectionFlag operation(Instruction &instruction,DirectionFlag state) {
    auto *call=dyn_cast<CallBase>(&instruction);if (!call) return state;
    if (call->isInlineAsm()) return assemblyDirection(*call,state);
    auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
    if (!callee) return DirectionFlag::Unknown;
    if (callee->isIntrinsic()) {
      switch (callee->getIntrinsicID()) {
      case Intrinsic::dbg_declare:case Intrinsic::dbg_value:case Intrinsic::dbg_label:
      case Intrinsic::dbg_assign:case Intrinsic::lifetime_start:case Intrinsic::lifetime_end:
      case Intrinsic::assume:case Intrinsic::expect:case Intrinsic::expect_with_probability:
        return state;
      case Intrinsic::read_register:case Intrinsic::write_register: {
        auto *argument=call->arg_empty()?nullptr:dyn_cast<MetadataAsValue>(call->getArgOperand(0));
        auto *node=argument?dyn_cast<MDNode>(argument->getMetadata()):nullptr;
        auto *name=node && node->getNumOperands()==1?dyn_cast<MDString>(node->getOperand(0)):nullptr;
        return name && name->getString()=="rsp"?state:DirectionFlag::Unknown;
      }
      default:return DirectionFlag::Unknown;
      }
    }
    // A source C callee's ABI requires clear DF at entry and return. Do not
    // assume it repairs an invalid caller's incoming set/unknown state.
    return state==DirectionFlag::Clear && call->getCallingConv()==CallingConv::C &&
        callee->getCallingConv()==CallingConv::C && !callee->hasFnAttribute(Attribute::Naked)
        && !callee->hasFnAttribute("ebpfos.asm.register-abi")
        ?DirectionFlag::Clear:DirectionFlag::Unknown;
  }
public:
  bool clearBefore(CallInst &site) {
    Function &function=*site.getFunction();auto found=cache.find(&function);
    if (found==cache.end()) {
      std::map<const Instruction *,DirectionFlag> before;
      std::map<BasicBlock *,DirectionFlag> entries;
      std::deque<BasicBlock *> work;
      auto *entry=&function.getEntryBlock();
      entries[entry]=function.getCallingConv()==CallingConv::C &&
          !function.hasFnAttribute(Attribute::Naked) &&
          !function.hasFnAttribute("ebpfos.asm.register-abi")
          ?DirectionFlag::Clear:DirectionFlag::Unknown;
      work.push_back(entry);
      while (!work.empty()) {
        BasicBlock *block=work.front();work.pop_front();DirectionFlag state=entries[block];
        for (Instruction &instruction:*block) {
          before[&instruction]=state;state=operation(instruction,state);
        }
        for (BasicBlock *successor:successors(block)) {
          DirectionFlag joined=joinDirection(entries[successor],state);
          if (joined!=entries[successor]) {entries[successor]=joined;work.push_back(successor);}
        }
      }
      found=cache.emplace(&function,std::move(before)).first;
    }
    auto instruction=found->second.find(&site);
    return instruction!=found->second.end() && instruction->second==DirectionFlag::Clear;
  }
};
} // namespace asm_lifter
