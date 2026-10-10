// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "asm_object_assembler.h"
#include "llvm/IR/CFG.h"
#include "llvm/BinaryFormat/Dwarf.h"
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

inline bool preservesDirection(const MCInst &instruction,const MCInstrInfo &opcodes,
    const MCRegisterInfo &registers) {
  StringRef opcode=opcodes.getName(instruction.getOpcode());
  // MC marks port effects as unmodeled, but IN/OUT and INS/OUTS do not
  // change DF. Preserve the actual incoming fact; this grants no IO binding.
  if (registerPortWidth(opcode) || stringPortWidth(opcode)) return true;
  if (opcode=="LOCK_PREFIX" || opcode=="RET64" || opcode=="PUSHF64" ||
      opcode=="CLI" || opcode=="STI" || opcode=="STAC" || opcode=="CLAC" ||
      opcode=="PAUSE" || opcode=="LFENCE" || opcode=="MFENCE" || opcode=="SFENCE" ||
      opcode=="CLFLUSH" || opcode=="CLFLUSHOPT" || opcode=="CLWB" ||
      opcode=="CLC" || opcode=="STC" || opcode=="CMC") return true;
  if (opcode=="CPUID" || opcode=="RDTSC" || opcode=="RDTSCP" || opcode=="MOVSB" || opcode=="MOVSW" || opcode=="MOVSL" || opcode=="MOVSQ" ||
      opcode=="STOSB" || opcode=="STOSW" || opcode=="STOSL" || opcode=="STOSQ") return true;
  for (StringRef family:{"INC","DEC","CMPXCHG","ADD","SUB","ADC","SBB","CMP","TEST",
      "XADD","XCHG","XOR","AND","OR","NOT","NEG","SHL","SHR","SAR","IMUL",
      "MUL","DIV","IDIV","BSF","BSR","BT","POPCNT","LZCNT","TZCNT"})
    if (opcode.starts_with(family)) return true;
  const auto &description=opcodes.get(instruction.getOpcode());
  if (description.hasUnmodeledSideEffects()) return false;
  for (unsigned number:description.implicit_defs()) {
    StringRef name=registers.getName(number);
    if (name=="DF" || name=="EFLAGS" || name=="RFLAGS") return false;
  }
  return true;
}
inline bool ordinaryDirectionABI(Function *callee) {
  if (!callee || callee->isIntrinsic() || callee->hasFnAttribute(Attribute::Naked) ||
      callee->hasFnAttribute("ebpfos.asm.register-abi")) return false;
  if (callee->getCallingConv()==CallingConv::C) return true;
  // LTO changes private source C functions to LLVM fastcc. Register argument
  // placement changes, but native x86 code still requires clear DF. Require
  // the retained C debug prototype, rather than guessing an arbitrary fastcc
  // entry's machine context from its LLVM register convention.
  if (callee->getCallingConv()!=CallingConv::Fast) return false;
  auto *subprogram=callee->getSubprogram();
  auto *unit=subprogram?subprogram->getUnit():nullptr;
  auto *type=subprogram?subprogram->getType():nullptr;
  if (!unit || !type || (type->getCC() && type->getCC()!=dwarf::DW_CC_normal &&
      type->getCC()!=dwarf::DW_CC_nocall)) return false;
  switch (unit->getSourceLanguage()) {
  case dwarf::DW_LANG_C:case dwarf::DW_LANG_C89:case dwarf::DW_LANG_C99:case dwarf::DW_LANG_C11:return true;
  default:return false;
  }
}

// An instruction summary is conditional on clear DF at entry. Prove it from
// every decoded instruction and transfer, independently of caller dataflow,
// so loops through a register-saving wrapper do not destroy the caller fact.
// This supplies no memory/context semantics and does not admit the body.
inline std::set<std::string> nativeDirectionSummaries(Module &module,
    const std::set<std::string> &selection,const object::ObjectFile &image,
    const std::map<std::string,ObjectSymbol> &symbols,const MachineFeatures &features) {
  ObjectDecoder decoder;
  std::map<uint64_t,std::string> entries;
  for (const auto &[name,symbol]:symbols)
    if (ordinaryDirectionABI(module.getFunction(name))) entries.emplace(symbol.address,name);
  std::map<std::string,std::vector<FunctionInstruction>> candidates;
  for (const auto &name:selection) {
    auto symbol=symbols.find(name);if (symbol==symbols.end()) continue;
    for (auto section:image.sections()) {
      uint64_t address=symbol->second.address;
      if (!section.isText() || address<section.getAddress() || address-section.getAddress()>=section.getSize()) continue;
      auto decoded=decodeObjectExtent(image,{section,address-section.getAddress()},symbol->second.size,decoder,&features);
      if (!decoded) consumeError(decoded.takeError());
      else {
        for (auto &item:*decoded) {
          const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
          if ((!desc.isCall() && !desc.isBranch()) || item.branch || !item.externalFunction.empty()) continue;
          uint64_t target;
          if (!decoder.analysis->evaluateBranch(item.inst,address-section.getAddress()+item.offset,item.size,target)) continue;
          auto found=entries.find(section.getAddress()+target);
          if (found!=entries.end()) item.externalFunction=found->second;
        }
        candidates.emplace(name,std::move(*decoded));
      }
      break;
    }
  }
  std::set<std::string> summaries;bool changed;
  do {
    changed=false;
    for (const auto &[name,instructions]:candidates) {
      if (summaries.count(name)) continue;
      bool preserves=!instructions.empty();
      for (const auto &item:instructions) {
        const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
        if (desc.isCall() || (desc.isBranch() && !item.branch)) {
          preserves&=!item.externalFunction.empty() &&
              (summaries.count(item.externalFunction) || ordinaryDirectionABI(module.getFunction(item.externalFunction)));
        } else preserves&=preservesDirection(item.inst,*decoder.opcodes,*decoder.registers);
      }
      if (preserves) {summaries.insert(name);changed=true;}
    }
  } while (changed);
  if (std::getenv("EBPFOS_ASM_DF_TRACE"))
    for (const auto &name:summaries) errs()<<"DF_SUMMARY\t"<<name<<'\n';
  return summaries;
}

// Bind operand syntax from LLVM constraints solely to decode the opcode.
// Addresses/register values are not evaluated or used as memory facts.
inline bool directionAssembly(CallBase &call,InlineAsm &assembly,std::string &text) {
  InlineBindings binding;
  if (!binding.bind(call,assembly)) return false;
  return expand(assembly.getAsmString(),binding.operands,text,true);
}

inline DirectionFlag controlFlowDirection(CallBase &call,StringRef text,DirectionFlag state,
    const std::set<std::string> &summaries,const MachineFeatures *features) {
  // Bind every asm-goto successor to a local exit. Decoding then proves that
  // all transfers stay inside the fragment or call a known source ABI. The
  // synthetic returns describe LLVM edges, not source return instructions.
  std::string body=".text\n.type __df_body,@function\n__df_body:\n"+text.str()+
      "\n.text\n__df_exits:\nretq\n";
  if (auto *branch=dyn_cast<CallBrInst>(&call))
    for (unsigned i=1;i<=branch->getNumIndirectDests();++i)
      body+="__inline_mc_exit_"+std::to_string(i)+":\nretq\n";
  body+=".size __df_body,.-__df_body\n";
  auto assembled=assembleTemplate(body);
  if (!assembled) {consumeError(assembled.takeError());return DirectionFlag::Unknown;}
  auto &object=*assembled->getBinary();
  auto records=readLinuxSections(object);
  if (!records) {consumeError(records.takeError());return DirectionFlag::Unknown;}
  for (const auto &record:*records) {
    // The object decoder below accepts only the MOV/REP handlers that leave DF
    // unchanged. Other exception register states and mutable keys remain
    // unknown; an ordinary control transfer cannot establish their semantics.
    if (record.kind==".altinstructions") {
      if (!features) return DirectionFlag::Unknown;
    } else if (record.kind!="__ex_table") return DirectionFlag::Unknown;
  }
  ObjectDecoder decoder;
  std::optional<uint64_t> exits;
  for (auto symbol:object.symbols()) if (cantFail(symbol.getName())=="__df_exits")
    exits=cantFail(symbol.getAddress());
  if (!exits) return DirectionFlag::Unknown;
  for (auto symbol:object.symbols()) if (cantFail(symbol.getName())=="__df_body") {
    uint64_t exitsOffset=*exits-cantFail(symbol.getAddress());
    auto decoded=decodeObjectFunction(object,symbol,decoder,features);
    if (!decoded) {consumeError(decoded.takeError());return DirectionFlag::Unknown;}
    for (const auto &item:*decoded) {
      const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
      if (desc.isReturn()) {
        if (item.offset<exitsOffset || decoder.opcodes->getName(item.inst.getOpcode())!="RET64")
          return DirectionFlag::Unknown;
        continue;
      }
      if (desc.isCall()) {
        if (state!=DirectionFlag::Clear || item.externalFunction.empty() ||
            (!summaries.count(item.externalFunction) && !ordinaryDirectionABI(call.getModule()->getFunction(item.externalFunction))))
          return DirectionFlag::Unknown;
      } else if ((desc.isBranch() && !item.branch) ||
          !preservesDirection(item.inst,*decoder.opcodes,*decoder.registers)) return DirectionFlag::Unknown;
    }
    return state;
  }
  return DirectionFlag::Unknown;
}

inline DirectionFlag assemblyDirection(CallBase &call,DirectionFlag state,
    const std::set<std::string> &summaries={},const MachineFeatures *features=nullptr) {
  auto &assembly=*cast<InlineAsm>(call.getCalledOperand());
  if (StringRef(assembly.getAsmString()).trim().empty()) return state;
  if (assembly.getDialect()!=InlineAsm::AD_ATT) return DirectionFlag::Unknown;
  std::string text;if (!directionAssembly(call,assembly,text)) return DirectionFlag::Unknown;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  std::map<unsigned,std::string> targets;unsigned index=0;
  auto inspect=[&](const MCInst &inst,const MCInstrInfo &info,const MCRegisterInfo &,
      MCContext &,const MCSubtargetInfo &,const Target &) {
    unsigned current=index++;
    if (info.getName(inst.getOpcode())!="CALL64pcrel32" || inst.getFlags() ||
        inst.getNumOperands()!=1 || !inst.getOperand(0).isExpr()) return;
    auto *symbol=dyn_cast<MCSymbolRefExpr>(inst.getOperand(0).getExpr());
    if (symbol && symbol->getKind()==MCSymbolRefExpr::VK_None)
      targets[current]=symbol->getSymbol().getName().str();
  };
  // Metadata and asm-local control flow must be interpreted before this
  // straight-line analysis; partial parses never establish a direction fact.
  if (!parse(text,instructions,registers,opcodes,inspect,false,true))
    return controlFlowDirection(call,text,state,summaries,features);
  // The straight-line parser does not bind local branch targets. Use the
  // object decoder before establishing facts across any control transfer.
  for (const auto &instruction:instructions)
    if (opcodes->get(instruction.getOpcode()).isBranch())
      return controlFlowDirection(call,text,state,summaries,features);
  for (unsigned i=0;i<instructions.size();++i) {
    const auto &instruction=instructions[i];
    StringRef opcode=opcodes->getName(instruction.getOpcode());
    const auto &description=opcodes->get(instruction.getOpcode());
    if (description.isCall()) {
      auto target=targets.find(i);
      if (state!=DirectionFlag::Clear || target==targets.end() ||
          (!summaries.count(target->second) && !ordinaryDirectionABI(call.getModule()->getFunction(target->second))))
        return DirectionFlag::Unknown;
      continue;
    }
    if (description.isBranch() || description.isReturn())
      return DirectionFlag::Unknown;
    if (opcode=="CLD") {state=DirectionFlag::Clear;continue;}
    if (opcode=="STD") {state=DirectionFlag::Set;continue;}
    if (!preservesDirection(instruction,*opcodes,*registers)) return DirectionFlag::Unknown;
  }
  return state;
}

class SourceDirectionFlags {
  std::map<const Function *,std::map<const Instruction *,DirectionFlag>> cache;
  std::set<std::string> summaries;
  const MachineFeatures *features;
  std::map<std::tuple<std::string,DirectionFlag,unsigned>,DirectionFlag> assemblyTransfers;
  DirectionFlag operation(Instruction &instruction,DirectionFlag state) {
    auto *call=dyn_cast<CallBase>(&instruction);if (!call) return state;
    if (ebpfos::koperationFunction(instruction))
      return call->getMetadata("ebpfos.asm.preserves-df")?state:DirectionFlag::Unknown;
    if (call->isInlineAsm()) {
      auto &assembly=*cast<InlineAsm>(call->getCalledOperand());
      if (assembly.getDialect()!=InlineAsm::AD_ATT) return DirectionFlag::Unknown;
      std::string text;if (!directionAssembly(*call,assembly,text)) return DirectionFlag::Unknown;
      auto *branch=dyn_cast<CallBrInst>(call);
      auto key=std::make_tuple(std::move(text),state,branch?branch->getNumIndirectDests():0);
      auto found=assemblyTransfers.find(key);
      if (found!=assemblyTransfers.end()) return found->second;
      DirectionFlag result=assemblyDirection(*call,state,summaries,features);
      assemblyTransfers.emplace(std::move(key),result);return result;
    }
    auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
    if (!callee) return state==DirectionFlag::Clear && call->getCallingConv()==CallingConv::C?
        DirectionFlag::Clear:DirectionFlag::Unknown;
    if (callee->isIntrinsic()) {
      switch (callee->getIntrinsicID()) {
      case Intrinsic::dbg_declare:case Intrinsic::dbg_value:case Intrinsic::dbg_label:
      case Intrinsic::dbg_assign:case Intrinsic::lifetime_start:case Intrinsic::lifetime_end:
      case Intrinsic::assume:case Intrinsic::expect:case Intrinsic::expect_with_probability:
      // Optimizer annotations and source C memory/vararg operations have no
      // architectural direction-flag effect. Preserve a prior fact; none
      // establishes clear DF after an unknown/set architectural operation.
      case Intrinsic::experimental_noalias_scope_decl:
      case Intrinsic::prefetch:
      case Intrinsic::vastart:case Intrinsic::vaend:case Intrinsic::vacopy:
      // These generic LLVM computations and memory operations do not expose
      // the architectural flags. Native lowering obeys the source C ABI;
      // they preserve an already-clear DF, without repairing set/unknown DF.
      case Intrinsic::cttz:case Intrinsic::ctlz:case Intrinsic::ctpop:
      case Intrinsic::bswap:case Intrinsic::bitreverse:case Intrinsic::fshl:case Intrinsic::fshr:
      case Intrinsic::abs:case Intrinsic::smax:case Intrinsic::smin:
      case Intrinsic::umax:case Intrinsic::umin:
      case Intrinsic::sadd_with_overflow:case Intrinsic::uadd_with_overflow:
      case Intrinsic::ssub_with_overflow:case Intrinsic::usub_with_overflow:
      case Intrinsic::smul_with_overflow:case Intrinsic::umul_with_overflow:
      case Intrinsic::memcpy:case Intrinsic::memmove:case Intrinsic::memset:
      case Intrinsic::memcpy_inline:case Intrinsic::memset_inline:
      case Intrinsic::returnaddress:case Intrinsic::frameaddress:
      case Intrinsic::sadd_sat:case Intrinsic::uadd_sat:
      case Intrinsic::ssub_sat:case Intrinsic::usub_sat:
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
    return state==DirectionFlag::Clear && call->getCallingConv()==callee->getCallingConv() &&
        (ordinaryDirectionABI(callee) || summaries.count(callee->getName().str()))
        ?DirectionFlag::Clear:DirectionFlag::Unknown;
  }
public:
  explicit SourceDirectionFlags(std::set<std::string> summaries={},const MachineFeatures *features=nullptr):
      summaries(std::move(summaries)),features(features) {}
  bool clearBefore(CallBase &site) {
    Function &function=*site.getFunction();auto found=cache.find(&function);
    if (found==cache.end()) {
      std::map<const Instruction *,DirectionFlag> before;
      std::map<BasicBlock *,DirectionFlag> entries;
      std::deque<BasicBlock *> work;
      auto *entry=&function.getEntryBlock();
      entries[entry]=ordinaryDirectionABI(&function)
          ?DirectionFlag::Clear:DirectionFlag::Unknown;
      work.push_back(entry);
      while (!work.empty()) {
        BasicBlock *block=work.front();work.pop_front();DirectionFlag state=entries[block];
        for (Instruction &instruction:*block) {
          before[&instruction]=state;
          DirectionFlag next=operation(instruction,state);
          if (std::getenv("EBPFOS_ASM_DF_TRACE") && state==DirectionFlag::Clear && next==DirectionFlag::Unknown) {
            // Printing an Instruction constructs a slot tracker for the huge
            // linked module. A source location and target suffice here.
            errs()<<"DF_LOST\t"<<function.getName()<<'\t'<<instruction.getOpcodeName();
            if (auto *call=dyn_cast<CallBase>(&instruction)) {
              if (auto *target=call->getCalledFunction()) errs()<<' '<<target->getName();
              else if (auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand()))
                errs()<<" asm "<<assembly->getConstraintString();
              else errs()<<" indirect";
            }
            errs()<<'\n';
          }
          state=next;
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
