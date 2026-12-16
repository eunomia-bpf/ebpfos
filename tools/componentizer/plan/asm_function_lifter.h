// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_sections.h"
#include "asm_runtime_sites.h"
#include "runtime_capture.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Analysis/InstructionSimplify.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Scalar/SROA.h"
#include <optional>
#include "asm_vector_state.h"
#include "koperation_binding.h"
#include "koperation_emitter.h"
#include "asm_file_user_window.h"
#include "asm_terminal_trap.h"

namespace asm_lifter {
inline unsigned registerPortWidth(StringRef opcode) {
  for (unsigned bits:{8U,16U,32U})
    if (opcode=="IN"+std::to_string(bits)+"rr" ||
        opcode=="OUT"+std::to_string(bits)+"rr" ||
        opcode=="IN"+std::to_string(bits)+"ri" ||
        opcode=="OUT"+std::to_string(bits)+"ir") return bits;
  return 0;
}
inline unsigned stringPortWidth(StringRef opcode) {
  if (opcode=="INSB" || opcode=="OUTSB") return 8;
  if (opcode=="INSW" || opcode=="OUTSW") return 16;
  if (opcode=="INSL" || opcode=="OUTSL") return 32;
  return 0;
}

struct FunctionInstruction {
  uint64_t offset=0, size=0;
  MCInst inst;
  std::optional<uint64_t> branch;
  std::optional<uint64_t> recovery;
  std::optional<SectionLocation> controlTarget;
  uint32_t exceptionData=0;
  std::string relocationTarget,externalFunction;
  std::string runtimeCapture;
  bool hasRelocation=false, externalFunctionDefined=false;
  bool rangeEnd=false;
  std::optional<SectionLocation> data;
};

struct InstructionRefusal {
  std::string opcode;
  unsigned flags=0;
};

inline InstructionRefusal instructionRefusal(const FunctionInstruction &item,
    const FunctionInstruction *following,const ObjectDecoder &decoder) {
  InstructionRefusal result{decoder.opcodes->getName(item.inst.getOpcode()).str(),
                            item.inst.getFlags()};
  // MC can decode LOCK separately. Attribute the refused atomic operation
  // to its contiguous memory update, retaining the prefix's semantics.
  if (result.opcode=="LOCK_PREFIX" && !item.rangeEnd && !result.flags &&
      !item.inst.getNumOperands() && following &&
      following->offset==item.offset+item.size) {
    const auto &description=decoder.opcodes->get(following->inst.getOpcode());
    if (description.mayLoad() && description.mayStore())
      result={decoder.opcodes->getName(following->inst.getOpcode()).str(),
              following->inst.getFlags()|0x10U};
  }
  return result;
}

// UD2 (MC TRAP) is an invalid-opcode exception, not a memory access.
// Linux decides whether to resume in its compiled
// exception handler, using the trap PC, register frame and, where present,
// its bug records. Keep that context obligation in both lifting entry points.
inline std::string trapContextRequirement(const object::ObjectFile &object) {
  for (auto section:object.sections())
    if (cantFail(section.getName())=="__bug_table" && section.getSize())
      return "typed invalid-opcode exception context, Linux bug-table binding and compiled handler required";
  return "typed invalid-opcode exception context and compiled Linux handler required";
}

// An alternative can put a NOP or an internal direct branch at an original
// exception site. Neither instruction faults on a data access, so Linux never
// consults that entry. In particular, do not make its otherwise dead fixup an
// executable CFG edge. Calls, indirect/external transfers and all memory or
// machine instructions retain their recovery requirements.
inline bool nonfaultingExceptionSite(const FunctionInstruction &item,
                                    const ObjectDecoder &decoder) {
  StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
  if (item.inst.getFlags()) return false;
  if (opcode=="NOOP" || opcode=="NOOPL") return true;
  const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
  return desc.isBranch() && !desc.isIndirectBranch() && item.branch.has_value();
}

inline unsigned streamingStoreWidth(StringRef opcode) {
  return opcode=="MOVNTImr"?32:opcode=="MOVNTI_64mr"?64:0;
}

inline unsigned immediateStoreWidth(StringRef opcode) {
  for (unsigned bits:{8U,16U,32U})
    if (opcode=="MOV"+std::to_string(bits)+"mi") return bits;
  return opcode=="MOV64mi32"?64:0;
}

struct FaultLoadOpcode {
  unsigned memoryBits=0,registerBits=0;
  std::string descriptor;
};
inline FaultLoadOpcode faultLoadOpcode(StringRef opcode) {
  for (unsigned bits:{8U,16U,32U,64U})
    if (opcode=="MOV"+std::to_string(bits)+"rm")
      return {bits,bits,"fault_mov"+std::to_string(bits)};
  for (unsigned destination:{16U,32U,64U}) for (unsigned source:{8U,16U})
    if (source<destination && opcode=="MOVZX"+std::to_string(destination)+"rm"+std::to_string(source))
      return {source,destination,"fault_movzx"+std::to_string(destination)+"rm"+std::to_string(source)};
  return {};
}

inline Expected<std::vector<FunctionInstruction>> decodeFunctionRange(
    const object::ObjectFile &object,SectionLocation physical,uint64_t length,
    uint64_t logical,SectionLocation functionStart,uint64_t functionLength,
    ObjectDecoder &decoder) {
  auto data=physical.section.getContents();if (!data) return data.takeError();
  if (physical.offset>data->size() || length>data->size()-physical.offset)
    return createStringError(inconvertibleErrorCode(),"invalid code range");
  ArrayRef<uint8_t> bytes(reinterpret_cast<const uint8_t *>(data->data()+physical.offset),length);
  auto targetOffset=[&](object::SectionRef section,uint64_t address)->std::optional<uint64_t> {
    if (section==physical.section && address>=physical.offset && address<physical.offset+length)
      return logical+address-physical.offset;
    if (section==functionStart.section && address>=functionStart.offset && address<functionStart.offset+functionLength)
      return address-functionStart.offset;
    return std::nullopt;
  };
  auto namedFunction=[&](object::SectionRef section,uint64_t address)->std::string {
    for (auto candidate:object.symbols()) {
      if (cantFail(candidate.getType())!=object::SymbolRef::ST_Function || !object::ELFSymbolRef(candidate).getSize()) continue;
      auto candidateSection=candidate.getSection();if (!candidateSection) {consumeError(candidateSection.takeError());continue;}
      if (*candidateSection==object.section_end() || **candidateSection!=section) continue;
      if (cantFail(candidate.getAddress())-section.getAddress()==address) return cantFail(candidate.getName()).str();
    }
    if (decoder.linkedEntry && !object.isRelocatableObject())
      return decoder.linkedEntry(object,section,address);
    return {};
  };
  std::vector<FunctionInstruction> instructions;
  bool linked=cast<object::ELFObjectFileBase>(&object)->getEType()!=ELF::ET_REL;
  for (uint64_t offset=0;offset<length;) {
    FunctionInstruction item;item.offset=logical+offset;
    if (!decoder.decode(bytes.drop_front(offset),physical.offset+offset,item.inst,item.size) || item.size>length-offset)
      return createStringError(inconvertibleErrorCode(),"decode failed at logical offset %llu",
                               (unsigned long long)item.offset);
    uint64_t destination;
    uint64_t pc=physical.offset+offset+(linked?physical.section.getAddress():0);
    if (decoder.analysis->evaluateBranch(item.inst,pc,item.size,destination)) {
      auto targetSection=physical.section;
      if (linked) {
        bool found=false;
        for (auto section:object.sections())
          if ((object::ELFSectionRef(section).getFlags()&ELF::SHF_EXECINSTR) &&
              destination>=section.getAddress() && destination-section.getAddress()<section.getSize()) {
            targetSection=section;destination-=section.getAddress();found=true;break;
          }
        if (!found) return createStringError(inconvertibleErrorCode(),
            "linked control transfer is outside executable sections");
      }
      item.controlTarget=SectionLocation{targetSection,destination};
      item.branch=targetOffset(targetSection,destination);
      if (!item.branch) {
        item.externalFunction=namedFunction(targetSection,destination);
        item.externalFunctionDefined=!item.externalFunction.empty();
      }
    }
    for (auto relocSection:object.sections()) {
      auto relocated=relocSection.getRelocatedSection();
      if (!relocated) return relocated.takeError();
      if (*relocated==object.section_end() || **relocated!=physical.section) continue;
      for (auto relocation:relocSection.relocations()) {
        if (relocation.getOffset()<physical.offset+offset ||
            relocation.getOffset()>=physical.offset+offset+item.size) continue;
        auto target=relocation.getSymbol();
        if (target==object.symbol_end())
          return createStringError(inconvertibleErrorCode(),"relocation has no symbol");
        item.relocationTarget=cantFail(target->getName()).str();
        item.hasRelocation=true;item.branch.reset();item.controlTarget.reset();item.externalFunction.clear();
        item.externalFunctionDefined=false;
        const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
        if (desc.isBranch() || desc.isCall()) {
          if (relocation.getType()!=2 && relocation.getType()!=4)
            return createStringError(inconvertibleErrorCode(),"unsupported control relocation");
          auto targetSection=target->getSection();if (!targetSection) return targetSection.takeError();
          auto addend=object::ELFRelocationRef(relocation).getAddend();if (!addend) return addend.takeError();
          int64_t bias=physical.offset+offset+item.size-relocation.getOffset();
          if (*targetSection!=object.section_end()) {
            uint64_t address=cantFail(target->getAddress())-(*targetSection)->getAddress()+*addend+bias;
            item.controlTarget=SectionLocation{**targetSection,address};
            item.branch=targetOffset(**targetSection,address);
            if (!item.branch) {
              item.externalFunction=namedFunction(**targetSection,address);
              item.externalFunctionDefined=!item.externalFunction.empty();
            }
          } else if ((desc.isCall() || desc.isUnconditionalBranch()) && *addend+bias==0)
            // An undefined ELF symbol still names an entry, but only an
            // existing IR prototype can establish its register ABI below.
            // Do not bind transfers to a byte offset within that entry.
            item.externalFunction=item.relocationTarget;
        } else if (relocation.getType()==2) {
          auto targetSection=target->getSection();if (!targetSection) return targetSection.takeError();
          auto addend=object::ELFRelocationRef(relocation).getAddend();if (!addend) return addend.takeError();
          if (*targetSection!=object.section_end() && object::ELFSymbolRef(*target).getBinding()==ELF::STB_LOCAL) {
            object::ELFSectionRef elf(**targetSection);
            uint64_t flags=elf.getFlags();
            int64_t bias=physical.offset+offset+item.size-relocation.getOffset();
            uint64_t address=cantFail(target->getAddress())-(*targetSection)->getAddress()+*addend+bias;
            if ((flags&ELF::SHF_ALLOC) && !(flags&(ELF::SHF_WRITE|ELF::SHF_EXECINSTR)) && address<=(*targetSection)->getSize())
              item.data=SectionLocation{**targetSection,address};
          }
        }
      }
    }
    instructions.push_back(std::move(item));offset+=instructions.back().size;
  }
  return instructions;
}

// Decode the configured bytes once for body translation and call-ABI discovery.
// Exception edges are attached separately; this routine does not authorize
// ignoring an allocated metadata section when replacing an inline call.
inline Expected<std::vector<FunctionInstruction>> decodeConfiguredExtent(
    const object::ObjectFile &object,SectionLocation start,uint64_t length,
    ObjectDecoder &decoder,ArrayRef<LinuxSectionRecord> records,
    const MachineFeatures *features=nullptr) {
  if (!isa<object::ELF64LEObjectFile>(object) || object.getArch()!=Triple::x86_64)
    return createStringError(inconvertibleErrorCode(),"whole-function decoder requires x86-64 ELF");
  if (!length) return createStringError(inconvertibleErrorCode(),"missing function extent");
  auto patches=selectAlternatives(records,start.section,start.offset,length,features);
  if (!patches) return patches.takeError();
  std::vector<FunctionInstruction> instructions;
  auto append=[&](SectionLocation physical,uint64_t span,uint64_t logical)->Error {
    auto decoded=decodeFunctionRange(object,physical,span,logical,start,length,decoder);
    if (!decoded) return decoded.takeError();
    instructions.insert(instructions.end(),decoded->begin(),decoded->end());return Error::success();
  };
  uint64_t cursor=0;
  for (const auto &patch:*patches) {
    uint64_t site=patch.original.offset-start.offset;
    if (auto error=append({start.section,start.offset+cursor},site-cursor,cursor)) return std::move(error);
    if (auto error=append(patch.replacement,patch.replacementLength,site)) return std::move(error);
    // Kernel prep_patch_site pads with NOPs; optimize_nops changes encoding,
    // not behavior. The logical addresses of subsequent code stay fixed.
    for (uint64_t n=patch.replacementLength;n<patch.length;++n) {
      FunctionInstruction nop;nop.offset=site+n;
      const uint8_t byte=0x90;
      if (!decoder.decode(ArrayRef<uint8_t>(&byte,1),nop.offset,nop.inst,nop.size))
        return createStringError(inconvertibleErrorCode(),"cannot decode alternative NOP");
      instructions.push_back(nop);
    }
    cursor=site+patch.length;
  }
  if (auto error=append({start.section,start.offset+cursor},length-cursor,cursor)) return std::move(error);
  if (instructions.empty()) return createStringError(inconvertibleErrorCode(),"empty function extent");
  instructions.back().rangeEnd=true;
  return instructions;
}

// Both relocatable symbols and linked-image extents use Linux's section records.
enum class ObjectDecodePurpose { Execution, DirectionFlags };
inline Expected<std::vector<FunctionInstruction>> decodeObjectExtent(
    const object::ObjectFile &object,SectionLocation start,uint64_t length,
    ObjectDecoder &decoder,const MachineFeatures *features=nullptr,
    bool sharedRecovery=true,InstructionRefusal *refusal=nullptr,
    ObjectDecodePurpose purpose=ObjectDecodePurpose::Execution) {
  if (refusal) *refusal={};
  auto records=readLinuxSections(object);if (!records) return records.takeError();
  // Linux prefetchw may replace a read hint with a write hint. Both
  // permit the CPU to ignore the hint. Retain the baseline operation only
  // for a single, unrelocated hint with exactly the same base register.
  if (records->size()==1 && isa<object::ELF64LEObjectFile>(object) &&
      object.getArch()==Triple::x86_64 && object.isRelocatableObject()) {
    const auto &alt=records->front();
    if (alt.kind==".altinstructions" && alt.original==start && !(alt.data>>16) &&
        alt.originalLength && alt.originalLength<=length && alt.originalLength==alt.replacementLength) {
      auto base=[&](SectionLocation site,StringRef opcode)->Expected<unsigned> {
        auto body=decodeFunctionRange(object,site,alt.originalLength,0,start,length,decoder);
        if (!body) return body.takeError();
        if (body->size()!=1 || body->front().hasRelocation) return 0U;
        const auto &inst=body->front().inst;
        if (inst.getFlags() ||
            decoder.opcodes->getName(inst.getOpcode())!=opcode || inst.getNumOperands()!=5 ||
            !inst.getOperand(0).isReg() || inst.getOperand(1).getImm()!=1 ||
            inst.getOperand(2).getReg() || inst.getOperand(3).getImm() ||
            inst.getOperand(4).getReg()) return 0U;
        unsigned reg=inst.getOperand(0).getReg();
        if (!reg || StringRef(decoder.registers->getName(reg))=="RIP") return 0U;
        return reg;
      };
      auto old=base(start,"PREFETCHT0");if (!old) return old.takeError();
      auto hint=base(alt.replacement,"PREFETCHW");if (!hint) return hint.takeError();
      if (*old && *old==*hint) {
        auto patches=readRuntimePatchSites(object);if (!patches) return patches.takeError();
        if (patches->empty()) records->clear();
      }
    }
  }
  // A captured CPU vector cannot choose instructions for another boot.
  // Existing refusal retains inline NativeSequence or the original asm body.
  auto configured=decodeConfiguredExtent(object,start,length,decoder,*records,nullptr);
  if (!configured) return configured.takeError();
  auto instructions=std::move(*configured);
  struct RecoveryRange {SectionLocation start;uint64_t size,logical;};
  std::vector<RecoveryRange> recoveryRanges;
  auto locate=[&](SectionLocation target)->std::optional<uint64_t> {
    if (target.section==start.section && target.offset>=start.offset && target.offset-start.offset<length)
      return target.offset-start.offset;
    for (const auto &range:recoveryRanges)
      if (target.section==range.start.section && target.offset>=range.start.offset &&
          target.offset-range.start.offset<range.size)
        return range.logical+target.offset-range.start.offset;
    return {};
  };
  auto reachable=[&]() {
    std::map<uint64_t,unsigned> positions;
    for (unsigned i=0;i<instructions.size();++i) positions[instructions[i].offset]=i;
    std::set<uint64_t> seen;SmallVector<uint64_t,32> work{0};
    while (!work.empty()) {
      uint64_t pc=work.pop_back_val();
      if (!seen.insert(pc).second) continue;
      auto position=positions.find(pc);if (position==positions.end()) continue;
      unsigned i=position->second;const auto &item=instructions[i];
      const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
      if (item.branch) work.push_back(*item.branch);
      else if (item.controlTarget)
        if (auto target=locate(*item.controlTarget)) work.push_back(*target);
      if (item.recovery) work.push_back(*item.recovery);
      // Include fault successors before validating their handler. Otherwise
      // a handler reachable only through a fault could be discarded as dead.
      for (const auto &record:*records) {
        if (record.kind!="__ex_table" || nonfaultingExceptionSite(item,decoder)) continue;
        auto site=locate(record.original);
        if (site && *site==pc)
          if (auto target=locate(record.replacement)) work.push_back(*target);
      }
      if (!desc.isReturn() && !desc.isUnconditionalBranch() && !item.rangeEnd &&
          i+1<instructions.size()) work.push_back(instructions[i+1].offset);
    }
    return seen;
  };
  auto importRecovery=[&](SectionLocation target)->Expected<uint64_t> {
    if (auto logical=locate(target)) return *logical;
    if (!sharedRecovery) return createStringError(inconvertibleErrorCode(),"nested out-of-line recovery requires its code extent");
    // Linux shares sized code symbols between several exception records.
    // Decode that original symbol, including configured alternatives. An
    // address alone supplies neither an extent nor a replacement body.
    std::optional<RecoveryRange> selected;
    for (auto symbol:object.symbols()) {
      auto section=symbol.getSection();if (!section) return section.takeError();
      if (*section==object.section_end() || **section!=target.section ||
          !(object::ELFSectionRef(**section).getFlags()&ELF::SHF_EXECINSTR)) continue;
      uint64_t offset=cantFail(symbol.getAddress())-(*section)->getAddress();
      uint64_t span=object::ELFSymbolRef(symbol).getSize();
      if (!span || target.offset<offset || target.offset-offset>=span) continue;
      if (!selected || span<selected->size) selected=RecoveryRange{{**section,offset},span,0};
    }
    if (!selected) return createStringError(inconvertibleErrorCode(),"out-of-line recovery has no sized executable symbol");
    // Keep all configured bytes until the enclosing CFG has attached every
    // edge. Several fault sites may enter different offsets of this symbol.
    // Pruning from its first entry would lose code for a later recovery edge.
    auto decoded=decodeConfiguredExtent(object,selected->start,selected->size,decoder,*records,nullptr);
    if (!decoded) return decoded.takeError();
    selected->logical=instructions.back().offset+instructions.back().size+1;
    for (auto &item:*decoded) {
      item.offset+=selected->logical;
      if (item.branch) *item.branch+=selected->logical;
      if (item.recovery) *item.recovery+=selected->logical;
    }
    recoveryRanges.push_back(*selected);
    instructions.insert(instructions.end(),decoded->begin(),decoded->end());
    return selected->logical+target.offset-selected->start.offset;
  };
  // Imported recovery code may branch back into an initially dead part of
  // the original extent. Revisit records after each import until every
  // reachable fault site has its original edge and register transfer.
  std::set<unsigned> processed;
  bool progress;
  do {
    progress=false;
    for (unsigned recordIndex=0;recordIndex<records->size();++recordIndex) {
      const auto &record=(*records)[recordIndex];
      if (record.kind!="__ex_table") continue;
      if (processed.count(recordIndex)) continue;
      auto site=locate(record.original);if (!site) continue;
      uint64_t offset=*site;
      if (!reachable().count(offset)) continue;
      processed.insert(recordIndex);progress=true;
      auto instruction=llvm::find_if(instructions,[&](const auto &item) {return item.offset==offset;});
      if (instruction!=instructions.end() && nonfaultingExceptionSite(*instruction,decoder)) continue;
      StringRef opcode=instruction==instructions.end()?StringRef():
          decoder.opcodes->getName(instruction->inst.getOpcode());
      bool repeatedMove=(opcode=="MOVSB" || opcode=="MOVSQ") && instruction->inst.getFlags()==decoder.repeatPrefix &&
          (record.data==3 || record.data==14);
      bool protectedPrefetch=opcode=="PREFETCHT0" && !instruction->inst.getFlags() &&
          record.data==1 && record.replacement.section==record.original.section &&
          record.replacement.offset==record.original.offset+instruction->size;
      // EX_TYPE_UACCESS preserves registers/DF and changes IP. A direction-only
      // analysis may inspect the original recovery CFG for a direct CALL;
      // execution lowering still requires its separate protected-call rule.
      bool directionCall=purpose==ObjectDecodePurpose::DirectionFlags &&
          opcode=="CALL64pcrel32" && instruction->size==5 &&
          !instruction->inst.getFlags() && !instruction->externalFunction.empty() &&
          record.data==3;
      // The default handler changes only IP; its fixup remains decoded code.
      // Safe MSR types pack the error register in bits 8..11. Linux writes
      // -EIO to it on fault. Safe/unchecked RDMSR zero full AX/DX; unchecked
      // WRMSR preserves them. Types 8/9 retain Linux's shared warning/stack.
      // Flags/immediates and execution-stack outputs need separate semantics.
      bool recoverableMsr=(opcode=="RDMSR" || opcode=="WRMSR") && !instruction->inst.getFlags() &&
          (record.data==1 || (opcode=="RDMSR" && record.data==9) ||
          (opcode=="WRMSR" && record.data==8) ||
          ((record.data&255)==(opcode=="RDMSR"?11:10) &&
          !(record.data&0xfffff000U) && ((record.data>>8)&15)!=4 && ((record.data>>8)&15)!=5));
      bool scalarStore=false,scalarLoad=false;
      for (unsigned width:{8U,16U,32U,64U}) {
        if ((opcode=="MOV"+std::to_string(width)+"mr" ||
             immediateStoreWidth(opcode)==width) &&
            (instruction->inst.getFlags()==0 ||
             (width==16 && instruction->inst.getFlags()==decoder.operandSizePrefix)) &&
            (record.data==1 || record.data==3)) scalarStore=true;
        if (opcode=="MOV"+std::to_string(width)+"rm" &&
            (instruction->inst.getFlags()==0 ||
             (width==16 && instruction->inst.getFlags()==decoder.operandSizePrefix)) &&
            record.data==3) scalarLoad=true;
      }
      if (streamingStoreWidth(opcode) && instruction->inst.getFlags()==0 &&
          (record.data==1 || record.data==3)) scalarStore=true;
      auto load=faultLoadOpcode(opcode);
      if (load.memoryBits && record.data==3 &&
          (!instruction->inst.getFlags() || (load.registerBits==16 &&
           instruction->inst.getFlags()==decoder.operandSizePrefix))) scalarLoad=true;
      // MOV/prefetch handlers preserve registers and flags; RDMSR has
      // the explicit register transfer above. All other faulting
      // opcodes and handler data retain their explicit requirements.
      if (instruction==instructions.end() || instruction->recovery ||
          (!repeatedMove && !scalarStore && !scalarLoad && !protectedPrefetch && !recoverableMsr && !directionCall)) {
        // Alternatives may replace the original exception instruction. Keep
        // the configured opcode, rather than diagnosing the unpatched bytes.
        if (refusal && instruction!=instructions.end())
          *refusal={opcode.str(),instruction->inst.getFlags()};
        return createStringError(inconvertibleErrorCode(),
            "exception recovery required at offset %llu: type/data %u, fixup section %s offset %llu",
            (unsigned long long)offset,record.data,
            cantFail(record.replacement.section.getName()).str().c_str(),
            (unsigned long long)record.replacement.offset);
      }
      // Appending the shared code can invalidate the vector iterator.
      auto recovery=importRecovery(record.replacement);
      if (!recovery) return recovery.takeError();
      instruction=llvm::find_if(instructions,[&](const auto &item) {return item.offset==offset;});
      instruction->recovery=*recovery;
      instruction->exceptionData=record.data;
    }
  } while (progress);
  for (auto &item:instructions) if (item.controlTarget)
    if (auto target=locate(*item.controlTarget)) {
      // Internal branches in replacement bytes already use their logical
      // mapping. Resolve only transfers that were outside the source extent.
      if (!item.branch) {item.branch=*target;item.externalFunction.clear();item.externalFunctionDefined=false;}
    }
  auto live=reachable();
  if (purpose==ObjectDecodePurpose::Execution) {
    auto patches=readRuntimePatchSites(object);
    if (!patches) return patches.takeError();
    std::vector<AlternativePatch> activeAlternatives;
    if (!patches->empty()) {
      auto collect=[&](SectionLocation start,uint64_t size)->Error {
        auto selected=selectAlternatives(*records,start.section,start.offset,size,nullptr);
        if (!selected) return selected.takeError();
        activeAlternatives.insert(activeAlternatives.end(),selected->begin(),selected->end());
        return Error::success();
      };
      if (auto error=collect(start,length)) return std::move(error);
      for (const auto &range:recoveryRanges)
        if (auto error=collect(range.start,range.size)) return std::move(error);
    }
    for (const auto &patch:*patches) {
      auto site=locate(patch.immediate);
      for (const auto &alternative:activeAlternatives) {
        if (patch.immediate.section==alternative.original.section &&
            patch.immediate.offset>=alternative.original.offset &&
            patch.immediate.offset-alternative.original.offset<alternative.length)
          site.reset(); // These original bytes are not executed.
        if (patch.immediate.section==alternative.replacement.section &&
            patch.immediate.offset>=alternative.replacement.offset &&
            patch.immediate.offset-alternative.replacement.offset<alternative.replacementLength)
          if (auto original=locate(alternative.original))
            site=*original+patch.immediate.offset-alternative.replacement.offset;
      }
      if (!site) continue;
      for (auto &item:instructions)
        if (live.count(item.offset) && *site>=item.offset && *site-item.offset<item.size) {
          StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
          bool pointer=StringRef(patch.group).starts_with("runtime_ptr_");
          unsigned bits=pointer?64:8,width=bits/8,operand=pointer?1:2;
          if (decoder.bindRuntimeCapture && !item.inst.getFlags() &&
              opcode==(pointer?"MOV64ri":"SHR32ri") &&
              item.inst.getNumOperands()==operand+1 &&
              item.inst.getOperand(operand).isImm() && item.size>=width &&
              *site==item.offset+item.size-width &&
              (item.runtimeCapture.empty() || item.runtimeCapture==patch.group) &&
              decoder.bindRuntimeCapture(patch.group,bits,item.inst.getOperand(operand).getImm())) {
            item.runtimeCapture=patch.group;
            continue;
          }
          if (refusal) *refusal=instructionRefusal(item,nullptr,decoder);
          return createStringError(inconvertibleErrorCode(),
              "runtime-constant patch site requires captured-value binding: %s",
              patch.group.c_str());
        }
    }
  }
  for (const auto &record:*records) {
    if (record.kind!="__jump_table") continue;
    auto site=locate(record.original);
    if (site && live.count(*site))
      return createStringError(inconvertibleErrorCode(),"jump-label site requires mutable typed key binding");
  }
  llvm::erase_if(instructions,[&](const auto &item) {return !live.count(item.offset);});
  return instructions;
}

inline Expected<std::vector<FunctionInstruction>> decodeObjectFunction(
    const object::ObjectFile &object,object::SymbolRef symbol,ObjectDecoder &decoder,
    const MachineFeatures *features=nullptr,InstructionRefusal *refusal=nullptr,
    ObjectDecodePurpose purpose=ObjectDecodePurpose::Execution) {
  auto section=symbol.getSection();if (!section) return section.takeError();
  if (*section==object.section_end())
    return createStringError(inconvertibleErrorCode(),"undefined object symbol");
  return decodeObjectExtent(object,
      {**section,cantFail(symbol.getAddress())-(*section)->getAddress()},
      object::ELFSymbolRef(symbol).getSize(),decoder,features,true,refusal,purpose);
}

struct MachineRegister {unsigned index=0,bits=0,shift=0;};
inline std::optional<MachineRegister> machineRegister(StringRef name) {
  static const char *groups[][5]={
    {"RAX","EAX","AX","AL","AH"},{"RCX","ECX","CX","CL","CH"},
    {"RDX","EDX","DX","DL","DH"},{"RBX","EBX","BX","BL","BH"},
    {"RSP","ESP","SP","SPL",""},{"RBP","EBP","BP","BPL",""},
    {"RSI","ESI","SI","SIL",""},{"RDI","EDI","DI","DIL",""}};
  for (unsigned i=0;i<8;++i) for (unsigned j=0;j<5;++j)
    if (!name.empty() && name==groups[i][j])
      return MachineRegister{i,j==0?64U:j==1?32U:j==2?16U:8U,j==4?8U:0U};
  for (unsigned i=8;i<16;++i) {
    std::string base="R"+std::to_string(i);
    for (auto suffix:{"","D","W","B"})
      if (name==base+suffix) return MachineRegister{i,*suffix==0?64U:*suffix=='D'?32U:*suffix=='W'?16U:8U,0};
  }
  return std::nullopt;
}

} // namespace asm_lifter
#include "asm_private_frames.h"
namespace asm_lifter {

// x86 register/flags state is IR storage promoted to SSA after lifting.
// Unbound incoming state is a frozen unknown. Reject it when it remains live
// after removing dead state, before any optimization can choose a value.
class FunctionEmitter {
  Function &function;
  ObjectDecoder &decoder;
  IRBuilder<> builder;
  std::array<AllocaInst *,16> registers;
  std::array<std::array<AllocaInst *,4>,16> aliases; // low8, high8, low16, low32
  std::array<AllocaInst *,8> flags; // CF,ZF,SF,OF,PF,DF, SF^OF, ZF|(SF^OF)
  std::vector<AllocaInst *> stack;
  std::map<uint64_t,BasicBlock *> blocks;
  std::map<uint64_t,int> depths;
  std::string error;
  const object::ObjectFile &object;
  const FunctionInstruction *current=nullptr;
  PrivateFramePlan frames;
  bool volatileMemoryAccesses;
  MDNode *constantOwner;
  Value *read(unsigned number) {
    auto r=machineRegister(decoder.registers->getName(number));
    if (!r) {error="unsupported register";return nullptr;}
    if (r->bits==64) return builder.CreateLoad(builder.getInt64Ty(),registers[r->index]);
    unsigned part=r->bits==32?3:r->bits==16?2:r->shift?1:0;
    return builder.CreateLoad(builder.getIntNTy(r->bits),aliases[r->index][part]);
  }
  bool write(unsigned number,Value *value) {
    auto r=machineRegister(decoder.registers->getName(number));
    if (!r) {error="unsupported destination register";return false;}
    value=builder.CreateZExtOrTrunc(value,builder.getIntNTy(r->bits));
    if (r->bits>=32) {
      Value *full=builder.CreateZExtOrTrunc(value,builder.getInt64Ty());
      builder.CreateStore(full,registers[r->index]);
      for (unsigned part=0;part<4;++part) {
        unsigned bits=part==3?32:part==2?16:8;
        Value *piece=part==1?builder.CreateLShr(full,8):full;
        builder.CreateStore(builder.CreateTrunc(piece,builder.getIntNTy(bits)),aliases[r->index][part]);
      }
    } else {
      // Keep exact overlapping aliases. An AL write must not make an AL
      // read depend on the unbound upper RAX bits; wider reads still do.
      auto merge=[&](AllocaInst *slot,unsigned bits) {
        uint64_t mask=((uint64_t(1)<<r->bits)-1)<<r->shift;
        Value *previous=builder.CreateLoad(builder.getIntNTy(bits),slot);
        Value *piece=builder.CreateZExtOrTrunc(value,builder.getIntNTy(bits));
        if (r->shift) piece=builder.CreateShl(piece,r->shift);
        builder.CreateStore(builder.CreateOr(builder.CreateAnd(previous,builder.getIntN(bits,~mask)),piece),slot);
      };
      merge(registers[r->index],64);merge(aliases[r->index][3],32);
      if (r->bits==16) {
        builder.CreateStore(value,aliases[r->index][2]);
        builder.CreateStore(builder.CreateTrunc(value,builder.getInt8Ty()),aliases[r->index][0]);
        builder.CreateStore(builder.CreateTrunc(builder.CreateLShr(value,8),builder.getInt8Ty()),aliases[r->index][1]);
      } else {
        merge(aliases[r->index][2],16);
        builder.CreateStore(value,aliases[r->index][r->shift?1:0]);
      }
    }
    return true;
  }

  Value *operand(const MCOperand &operand,unsigned bits) {
    if (operand.isImm()) return builder.getIntN(bits,operand.getImm());
    if (operand.isReg()) return read(operand.getReg());
    error="symbolic scalar operand";return nullptr;
  }
  Value *flag(unsigned n) {return builder.CreateLoad(builder.getInt1Ty(),flags[n]);}
  void flag(unsigned n,Value *value) {
    builder.CreateStore(value,flags[n]);
    if (n==2 || n==3) builder.CreateStore(builder.CreateXor(flag(2),flag(3)),flags[6]);
    if (n==1 || n==2 || n==3) builder.CreateStore(builder.CreateOr(flag(1),flag(6)),flags[7]);
  }
  Value *undefinedFlag() {
    return builder.CreateFreeze(PoisonValue::get(builder.getInt1Ty()),"undefined.flag");
  }
  void resultFlags(Value *result) {
    unsigned bits=result->getType()->getIntegerBitWidth();
    flag(1,builder.CreateICmpEQ(result,ConstantInt::get(result->getType(),0)));
    flag(2,builder.CreateICmpSLT(result,ConstantInt::get(result->getType(),0)));
    Value *byte=builder.CreateZExtOrTrunc(result,builder.getInt8Ty());
    Value *count=populationCount(builder,byte);
    flag(4,builder.CreateICmpEQ(builder.CreateAnd(count,builder.getInt8(1)),builder.getInt8(0)));
    (void)bits;
  }
  void arithmeticFlags(Value *left,Value *right,Value *result,bool subtract,bool withCarry=false) {
    resultFlags(result);
    flag(0,subtract?builder.CreateICmpULT(left,right):builder.CreateICmpULT(result,left));
    Value *same=builder.CreateXor(left,right);
    if (!subtract) same=builder.CreateNot(same);
    Value *overflow=builder.CreateAnd(same,builder.CreateXor(left,result));
    flag(3,builder.CreateICmpSLT(overflow,ConstantInt::get(left->getType(),0)));
    if (subtract && !withCarry) {
      builder.CreateStore(builder.CreateICmpEQ(left,right),flags[1]);
      // SUB/CMP's signed conditions are the comparison of the operands,
      // including overflow. Preserve that predicate through SSA so range
      // analysis can read the source guards without reconstructing flag bits.
      builder.CreateStore(builder.CreateICmpSLT(left,right),flags[6]);
      builder.CreateStore(builder.CreateICmpSLE(left,right),flags[7]);
    }
  }
  Value *condition(unsigned code) {
    switch (code) {
    case 0:return flag(3); case 1:return builder.CreateNot(flag(3));
    case 2:return flag(0); case 3:return builder.CreateNot(flag(0));
    case 4:return flag(1); case 5:return builder.CreateNot(flag(1));
    case 6:return builder.CreateOr(flag(0),flag(1));
    case 7:return builder.CreateNot(builder.CreateOr(flag(0),flag(1)));
    case 8:return flag(2); case 9:return builder.CreateNot(flag(2));
    case 10:return flag(4); case 11:return builder.CreateNot(flag(4));
    case 12:return flag(6);
    case 13:return builder.CreateNot(flag(6));
    case 14:return flag(7);
    case 15:return builder.CreateNot(flag(7));
    default:error="unsupported condition code";return nullptr;
    }
  }
  unsigned registerNumber(StringRef name) {
    for (unsigned i=1;i<decoder.registers->getNumRegs();++i)
      if (name==decoder.registers->getName(i)) return i;
    return 0;
  }
  Value *readOnlyAddress(SectionLocation location,unsigned accessBytes) {
    if (current && decoder.opcodes->get(current->inst.getOpcode()).mayStore()) {
      error="write to ELF constant requires typed data binding";return nullptr;
    }
    if (object::ELFSectionRef(location.section).getType()==ELF::SHT_NOBITS) {
      error="ELF constant has no file-backed contents";return nullptr;
    }
    auto contents=location.section.getContents();
    if (!contents) {error=toString(contents.takeError());return nullptr;}
    if (location.offset>contents->size() || accessBytes>contents->size()-location.offset) {
      error="constant access crosses its ELF section; typed data binding required";return nullptr;
    }
    // Local ELF constants are one typed immutable object per input section.
    // Preserve sharing across lifted functions: address comparisons must not
    // see a new copy of the same section at each reference.
    auto *module=function.getParent();GlobalVariable *global=nullptr;
    for (auto &candidate:module->globals()) {
      // Inline MC buffers share a filename; their literal sections do not
      // share storage. File-assembly references still reuse their object.
      if (candidate.getMetadata("ebpfos.asm.inline.constants")!=constantOwner) continue;
      auto *identity=candidate.getMetadata("ebpfos.asm.section");
      if (!identity || identity->getNumOperands()!=2) continue;
      auto *file=dyn_cast<MDString>(identity->getOperand(0));
      auto *index=mdconst::dyn_extract<ConstantInt>(identity->getOperand(1));
      if (file && index && file->getString()==object.getFileName() && index->getZExtValue()==location.section.getIndex()) {global=&candidate;break;}
    }
    if (!global) {
      for (auto section:object.sections()) {
        auto relocated=section.getRelocatedSection();
        if (!relocated) {error=toString(relocated.takeError());return nullptr;}
        if (*relocated!=object.section_end() && **relocated==location.section && !section.relocations().empty()) {
          error="ELF constant section contains relocations requiring typed data bindings";return nullptr;
        }
      }
      auto bytes=location.section.getContents();if (!bytes) {error=toString(bytes.takeError());return nullptr;}
      auto *value=ConstantDataArray::getString(function.getContext(),*bytes,false);
      global=new GlobalVariable(*module,value->getType(),true,GlobalValue::PrivateLinkage,value,"__ebpfos_asm_rodata");
      global->setAlignment(location.section.getAlignment());
      global->setMetadata("ebpfos.asm.section",MDNode::get(function.getContext(),{
          MDString::get(function.getContext(),object.getFileName()),
          ConstantAsMetadata::get(builder.getInt64(location.section.getIndex()))}));
      if (constantOwner) global->setMetadata("ebpfos.asm.inline.constants",constantOwner);
    }
    Value *pointer=builder.CreateGEP(builder.getInt8Ty(),global,builder.getInt64(location.offset));
    return builder.CreatePtrToInt(pointer,builder.getInt64Ty());
  }
  Value *memoryAddress(const MCInst &inst,unsigned first,unsigned bytes,
                       bool typedPointerArithmetic=false) {
    if (inst.getNumOperands()<first+5 || !inst.getOperand(first).isReg() ||
        !inst.getOperand(first+1).isImm() || !inst.getOperand(first+2).isReg() ||
        !inst.getOperand(first+3).isImm() || !inst.getOperand(first+4).isReg() ||
        inst.getOperand(first+4).getReg()) {
      error="symbolic/segmented memory needs typed machine context";return nullptr;
    }
    unsigned base=inst.getOperand(first).getReg(),index=inst.getOperand(first+2).getReg();
    int64_t scale=inst.getOperand(first+1).getImm();
    if (scale!=1 && scale!=2 && scale!=4 && scale!=8) {error="invalid memory scale";return nullptr;}
    if (base && StringRef(decoder.registers->getName(base))=="RIP" && !index && current && current->data)
      return readOnlyAddress(*current->data,bytes);
    auto baseInfo=base?machineRegister(decoder.registers->getName(base)):std::optional<MachineRegister>();
    auto indexInfo=index?machineRegister(decoder.registers->getName(index)):std::optional<MachineRegister>();
    if ((base && !baseInfo) || (index && !indexInfo)) {
      error="non-general-purpose memory base requires typed data binding";return nullptr;
    }
    if (current) {
      if (Value *frame=frames.address(builder,decoder,current->offset,inst,first,bytes,
                                     [&](unsigned reg) {return read(reg);},error)) return frame;
      if (!error.empty()) return nullptr;
    }
    if ((baseInfo && baseInfo->index==4) || (indexInfo && indexInfo->index==4)) {
      error="architectural stack memory requires an execution-context type";return nullptr;
    }
    Value *value=builder.getInt64(inst.getOperand(first+3).getImm()),*pointer=nullptr;
    for (auto [reg,multiplier]:{std::pair<unsigned,int64_t>{base,1},{index,scale}}) {
      if (!reg) continue;
      Value *part=read(reg);if (!part) return nullptr;
      part=builder.CreateZExtOrTrunc(part,builder.getInt64Ty());
      // Scalar memory operands retain the base pointer through their scaled
      // index/displacement calculation. Integer ADD can otherwise become OR
      // at known-zero address bits, which loses BPF pointer provenance.
      // LEA without a memory effect keeps ordinary integer arithmetic.
      if (typedPointerArithmetic && reg==base && !pointer)
        pointer=builder.CreateIntToPtr(part,builder.getPtrTy());
      else value=builder.CreateAdd(value,builder.CreateMul(part,builder.getInt64(multiplier)));
    }
    if (pointer) return builder.CreatePtrToInt(
        builder.CreateGEP(builder.getInt8Ty(),pointer,value),builder.getInt64Ty());
    return value;
  }
public:
  FunctionEmitter(Function &function,ObjectDecoder &decoder,const object::ObjectFile &object,
      bool volatileMemoryAccesses=false,bool separateConstants=false):
    function(function),decoder(decoder),builder(function.getContext()),object(object),
    volatileMemoryAccesses(volatileMemoryAccesses),
    constantOwner(separateConstants?MDNode::getDistinct(function.getContext(),{}):nullptr) {}
  bool emit(ArrayRef<FunctionInstruction> instructions,const FunctionRegisterABI &abi,
            std::string &failure,InstructionRefusal *refusal=nullptr) {
    if (refusal) *refusal={};
    SmallVector<WeakVH> memoryWords;
    struct RepeatedFootprint {WeakTrackingVH count;unsigned bytes;};
    SmallVector<RepeatedFootprint> repeatedFootprints;
    auto loadWord=[&](unsigned bits,Value *pointer,bool preserveAccess=false)->Value * {
      auto *load=builder.CreateAlignedLoad(builder.getIntNTy(bits),pointer,Align(1),
          volatileMemoryAccesses || preserveAccess);
      // A decoded memory read supplies one stable machine word. LLVM undef
      // bytes must not become independently chosen values at its later uses.
      // This also keeps unaligned load/store legalization from carrying every
      // constituent byte across later instructions instead of the word.
      auto *word=cast<FreezeInst>(builder.CreateFreeze(load,"machine.word"));
      memoryWords.emplace_back(word);
      return word;
    };
    auto fail=[&](Twine why) {
      failure=why.str();
      if (refusal && current)
        *refusal=instructionRefusal(*current,
            current+1<instructions.end()?current+1:nullptr,decoder);
      function.deleteBody();return false;
    };
    if (abi.inputs.size()!=function.arg_size() || function.isVarArg())
      return fail("ABI does not match function type");
    std::set<uint64_t> boundaries{0};
    std::map<uint64_t,unsigned> indices;
    auto cRegisterConvention=[](Function *callee) {
      return callee && callee->getCallingConv()==CallingConv::C && !callee->isVarArg() &&
          callee->arg_size()<=6 && !callee->getAddressSpace() && !callee->isIntrinsic() &&
          !callee->hasFnAttribute("ebpfos.asm.register-abi") &&
          !callee->hasFnAttribute(Attribute::Naked) && !callee->hasFnAttribute(Attribute::NoReturn);
    };
    auto scalarRegisterTypes=[](Function &callee) {
      auto scalar=[](Type *type) {
        return (type->isPointerTy() && !type->getPointerAddressSpace()) ||
            type->isIntegerTy(32) || type->isIntegerTy(64);
      };
      return (callee.getReturnType()->isVoidTy() || scalar(callee.getReturnType())) &&
          llvm::none_of(callee.args(),[&](Argument &arg) {
            return !scalar(arg.getType()) || callee.hasParamAttribute(arg.getArgNo(),Attribute::ByVal) ||
                callee.hasParamAttribute(arg.getArgNo(),Attribute::StructRet) ||
                callee.hasParamAttribute(arg.getArgNo(),Attribute::InAlloca) ||
                callee.hasParamAttribute(arg.getArgNo(),Attribute::ByRef) ||
                callee.hasParamAttribute(arg.getArgNo(),Attribute::Preallocated) ||
                callee.hasParamAttribute(arg.getArgNo(),Attribute::Nest) ||
                callee.hasParamAttribute(arg.getArgNo(),Attribute::SwiftSelf) ||
                callee.hasParamAttribute(arg.getArgNo(),Attribute::SwiftError) ||
                callee.hasParamAttribute(arg.getArgNo(),Attribute::InReg);
          });
    };
    for (unsigned i=0;i<instructions.size();++i) {
      const auto &item=instructions[i];indices[item.offset]=i;
      current=&item;
      auto &desc=decoder.opcodes->get(item.inst.getOpcode());
      if (decoder.opcodes->getName(item.inst.getOpcode())=="TRAP") {
        if (!function.hasFnAttribute(Attribute::NoReturn) ||
            !exactTerminalTrap(item) || !terminalTrapObject(object))
          return fail(trapContextRequirement(object));
        if (!koperation_data::descriptorId(*function.getParent(),"ud2_terminal"))
          return fail("terminal UD2 requires its no-BUG/no-CFI image descriptor");
      }
      if (item.branch) boundaries.insert(*item.branch);
      if (item.recovery) {
        boundaries.insert(*item.recovery);
        if (item.rangeEnd || i+1>=instructions.size()) return fail("exception instruction lacks a success successor");
        boundaries.insert(instructions[i+1].offset);
      }
      if ((desc.isBranch() || desc.isReturn()) && i+1<instructions.size())
        boundaries.insert(instructions[i+1].offset);
      if (desc.isCall()) {
        auto *callee=function.getParent()->getFunction(item.externalFunction);
        // Bind the register portion of the scalar C ABI from a source
        // prototype. ELF names alone do not specify a calling convention.
        if (item.branch || decoder.opcodes->getName(item.inst.getOpcode())!="CALL64pcrel32" ||
            item.externalFunction.empty() || !cRegisterConvention(callee))
          return fail("call requires a linked scalar C register ABI");
        if (!scalarRegisterTypes(*callee)) return fail("call requires scalar register arguments and result");
      }
      if (desc.isBranch() && !item.branch &&
          (desc.isConditionalBranch() || item.externalFunction.empty() || !abi.directionFlagClear))
        return fail(Twine("unresolved external/indirect branch: ")+item.relocationTarget);
      if (desc.isBranch() && !item.branch) {
        auto *module=function.getParent();
        auto *callee=module->getFunction(item.externalFunction);
        // A defined, sized assembly entry can acquire its register ABI from
        // this observed C tail caller. Its body must then be lifted under
        // that ABI as a separate obligation. An undefined external entry
        // has no such body to check and requires its own source prototype.
        if (!callee && item.externalFunctionDefined && !module->getNamedValue(item.externalFunction) &&
            cRegisterConvention(&function) && scalarRegisterTypes(function))
          callee=Function::Create(function.getFunctionType(),GlobalValue::ExternalLinkage,item.externalFunction,*module);
        if (!cRegisterConvention(&function) || !cRegisterConvention(callee) ||
            !scalarRegisterTypes(*callee))
          return fail("tail transfer requires a linked scalar C register ABI");
        if (callee->getFunctionType()!=function.getFunctionType())
          return fail("tail transfer has an incompatible declared ABI");
      }
      if (item.hasRelocation && !desc.isBranch() && !desc.isCall() && !item.data)
        return fail("symbolic data relocation requires typed data binding");
    }
    current=nullptr;
    for (auto offset:boundaries) if (!indices.count(offset))
      return fail("branch target is not an instruction boundary");
    bool usesUserWindow=false;unsigned userWindowFailure=0;
    if (!analyzeFileUserWindows(instructions,decoder,usesUserWindow,userWindowFailure,error)) {
      current=&instructions[userWindowFailure];return fail(error);
    }
    unsigned userOpenId=0,userCloseId=0;
    if (usesUserWindow) {
      userOpenId=koperation_data::descriptorId(*function.getParent(),"user_access_open");
      userCloseId=koperation_data::descriptorId(*function.getParent(),"user_access_close");
      if (!userOpenId || !userCloseId) return fail("source user-access window requires its image descriptors");
    }
    if (!frames.analyze(instructions,abi,function,decoder,error)) return fail(error);
    BasicBlock *entry=BasicBlock::Create(function.getContext(),"machine.entry",&function);
    builder.SetInsertPoint(entry);
    frames.allocate(builder);
    AllocaInst *userWindow=nullptr;
    if (usesUserWindow) {
      userWindow=builder.CreateAlloca(builder.getPtrTy(),nullptr,"asm.user.window");
      builder.CreateStore(ConstantPointerNull::get(builder.getPtrTy()),userWindow);
    }
    VectorState vectors(builder,function,decoder);
    for (unsigned index=0;index<registers.size();++index) {
      registers[index]=builder.CreateAlloca(builder.getInt64Ty());
      Value *unknown=builder.CreateFreeze(PoisonValue::get(builder.getInt64Ty()),"unbound.register."+Twine(index));
      builder.CreateStore(unknown,registers[index]);
      for (unsigned part=0;part<4;++part) {
        unsigned bits=part==3?32:part==2?16:8;
        aliases[index][part]=builder.CreateAlloca(builder.getIntNTy(bits));
        Value *piece=part==1?builder.CreateLShr(unknown,8):unknown;
        builder.CreateStore(builder.CreateTrunc(piece,builder.getIntNTy(bits)),aliases[index][part]);
      }
    }
    for (auto &slot:flags) {
      slot=builder.CreateAlloca(builder.getInt1Ty());
      builder.CreateStore(builder.CreateFreeze(PoisonValue::get(builder.getInt1Ty()),"unbound.flag"),slot);
    }
    flag(2,flag(2)); // bind the derived conditions to the initial flag state
    if (abi.directionFlagClear) flag(5,builder.getFalse());
    std::vector<WeakTrackingVH> returnDirections;
    for (unsigned i=0;i<64;++i) stack.push_back(builder.CreateAlloca(builder.getInt64Ty()));
    for (auto &arg:function.args()) {
      if (abi.encodingInputs.count(arg.getArgNo())) {
        if (!abi.inputs[arg.getArgNo()].empty()) return fail("encoding operand also binds a register");
        continue;
      }
      if ((!arg.getType()->isIntegerTy() || arg.getType()->getIntegerBitWidth()>64) &&
          !arg.getType()->isPointerTy()) return fail("unsupported input ABI type");
      unsigned number=registerNumber(abi.inputs[arg.getArgNo()]);
      Value *value=arg.getType()->isPointerTy()?builder.CreatePtrToInt(&arg,builder.getInt64Ty()):&arg;
      if (auto known=abi.constantInputs.find(arg.getArgNo());known!=abi.constantInputs.end()) {
        
        value=known->second;
      }
      auto reg=machineRegister(abi.inputs[arg.getArgNo()]);
      unsigned bits=value->getType()->getIntegerBitWidth();
      if (!number || !reg || bits>reg->bits) return fail("invalid input ABI register");
      if (bits==32 && !reg->shift && abi.zeroHighInputs.count(arg.getArgNo())) {
        if (!write(number,builder.CreateZExt(value,builder.getInt64Ty()))) return fail(error);
        continue;
      }
      // Binding a narrow ABI value is not a machine MOV32 instruction. Only
      // the caller's declared bits are available; preserve unknown high bits
      // until a decoded instruction defines them, including across CFG joins.
      for (unsigned part=0;part<5;++part) {
        unsigned width=part==0?64:part==4?32:part==3?16:8;
        unsigned shift=part==2?8:0;
        auto *slot=part==0?registers[reg->index]:aliases[reg->index][part-1];
        unsigned first=std::max(shift,reg->shift),last=std::min(shift+width,reg->shift+bits);
        if (first>=last) continue;
        unsigned count=last-first;
        Value *piece=builder.CreateLShr(value,first-reg->shift);
        piece=builder.CreateZExtOrTrunc(builder.CreateTrunc(piece,builder.getIntNTy(count)),builder.getIntNTy(width));
        if (first>shift) piece=builder.CreateShl(piece,first-shift);
        if (count!=width) {
          APInt mask=APInt::getBitsSet(width,first-shift,last-shift);
          piece=builder.CreateOr(builder.CreateAnd(builder.CreateLoad(builder.getIntNTy(width),slot),ConstantInt::get(builder.getIntNTy(width),~mask)),piece);
        }
        builder.CreateStore(piece,slot);
      }
    }
    for (const auto &[number,range]:abi.inputRanges) {
      if (number>=function.arg_size()) return fail("invalid source argument range");
      auto *argument=function.getArg(number);
      if (!argument->getType()->isIntegerTy(range.getBitWidth()) || range.isEmptySet())
        return fail("invalid source argument range");
      if (range.isFullSet()) continue;
      auto *assume=Intrinsic::getDeclaration(function.getParent(),Intrinsic::assume);
      if (!range.isWrappedSet()) {
        builder.CreateCall(assume,{builder.CreateICmpUGE(argument,
            ConstantInt::get(argument->getType(),range.getLower()))});
        builder.CreateCall(assume,{builder.CreateICmpULT(argument,
            ConstantInt::get(argument->getType(),range.getUpper()))});
      } else builder.CreateCall(assume,{builder.CreateICmpULT(
          builder.CreateSub(argument,ConstantInt::get(argument->getType(),range.getLower())),
          ConstantInt::get(argument->getType(),range.getUpper()-range.getLower()))});
    }
    for (auto offset:boundaries) blocks[offset]=BasicBlock::Create(
        function.getContext(),"pc."+std::to_string(offset),&function);
    builder.CreateBr(blocks[0]);
    // Propagate stack depth through the decoded CFG. Reject ambiguous stack
    // joins or unbalanced returns; local save slots are not an architectural
    // entry stack or a mechanism for execution-context changes.
    depths[0]=0;std::vector<uint64_t> work{0};std::set<uint64_t> reached;
    while (!work.empty()) {
      uint64_t offset=work.back();work.pop_back();
      if (!reached.insert(offset).second) continue;
      int depth=depths[offset]; unsigned i=indices[offset];
      std::vector<uint64_t> successors;
      for (;i<instructions.size();++i) {
        const auto &item=instructions[i];
        if (item.offset!=offset && boundaries.count(item.offset)) {successors.push_back(item.offset);break;}
        StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
        auto &desc=decoder.opcodes->get(item.inst.getOpcode());
        if (opcode=="PUSH64r") ++depth;
        if (opcode=="POP64r") --depth;
        if (depth<0 || depth>64) return fail("unsupported save-stack extent");
        if (desc.isReturn()) {if (depth) return fail("unbalanced save stack");break;}
        if (opcode=="TRAP") break; // The source no-return contract was checked above.
        if (item.recovery) {
          successors.push_back(*item.recovery);
          successors.push_back(instructions[i+1].offset);
          break;
        }
        if (desc.isBranch()) {
          if (!item.branch) {if (depth) return fail("tail call with an unbalanced save stack");break;}
          successors.push_back(*item.branch);
          if (desc.isConditionalBranch()) {
            if (item.rangeEnd || i+1>=instructions.size()) return fail("conditional branch lacks a decoded fallthrough");
            successors.push_back(instructions[i+1].offset);
          }
          break;
        }
        if (item.rangeEnd) return fail("reachable fallthrough outside a decoded code extent");
      }
      for (auto successor:successors) {
        auto found=depths.find(successor);
        if (found!=depths.end() && found->second!=depth) return fail("inconsistent save-stack depth at CFG join");
        if (found==depths.end()) {depths[successor]=depth;work.push_back(successor);}
      }
    }
    for (auto &[offset,block]:blocks) {
      builder.SetInsertPoint(block);
      if (!reached.count(offset)) {builder.CreateUnreachable();continue;}
      int depth=depths[offset];
      for (unsigned i=indices[offset];i<instructions.size();++i) {
        const auto &item=instructions[i]; const MCInst &inst=item.inst;
        if (item.offset!=offset && boundaries.count(item.offset)) {builder.CreateBr(blocks[item.offset]);break;}
        current=&item;
        StringRef opcode=decoder.opcodes->getName(inst.getOpcode());
        const auto &desc=decoder.opcodes->get(inst.getOpcode());
        bool stringMove=opcode=="MOVSB" || opcode=="MOVSW" || opcode=="MOVSL" || opcode=="MOVSQ";
        bool stringStore=opcode=="STOSB" || opcode=="STOSW" || opcode=="STOSL" || opcode=="STOSQ";
        // MC records operand-size overrides separately even when the typed
        // opcode already represents them (including VEX MOVD). Address-size,
        // LOCK and other semantic prefixes must still be handled explicitly.
        unsigned prefixes=inst.getFlags();
        if (opcode.contains("16") || opcode=="NOOP" || opcode=="NOOPL" || opcode=="NOOPW" ||
            opcode=="MOVSW" || opcode=="STOSW" || opcode=="INSW" || opcode=="OUTSW" || opcode.starts_with("V") ||
            opcode=="CLFLUSHOPT" || opcode=="CLWB" || opcode=="LIDT64m" || opcode=="SIDT64m" || opcode=="SGDT64m" || opcode=="LGDT64m")
          prefixes&=~decoder.operandSizePrefix;
        if (prefixes && (!(stringMove || stringStore || stringPortWidth(opcode)) || prefixes!=decoder.repeatPrefix))
          return fail(Twine("instruction prefixes require semantics: ")+opcode);
        if (opcode=="TRAP") {
          emitTerminalTrap(builder,koperation_data::descriptorId(*function.getParent(),"ud2_terminal"));
          builder.CreateUnreachable();break;
        }
        if (opcode=="MOV64rc" || opcode=="MOV64cr") {
          if (inst.getNumOperands()!=2 || !inst.getOperand(0).isReg() ||
              !inst.getOperand(1).isReg() || item.recovery)
            return fail("control-register transfer requires two registers without a source fixup");
          bool writing=opcode=="MOV64cr";
          unsigned general=inst.getOperand(writing?1:0).getReg();
          auto reg=machineRegister(decoder.registers->getName(general));
          StringRef control=decoder.registers->getName(inst.getOperand(writing?0:1).getReg());
          if (!reg || reg->bits!=64 || reg->shift ||
              (control!="CR0" && control!="CR4" && (writing ||
               (control!="CR2" && control!="CR3"))))
            return fail("control-register transfer lacks its reviewed full-width operation");
          std::string operation=(writing?"write_":"read_")+control.lower();
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),operation);
          if (!descriptor) return fail("control-register transfer requires its image descriptor");
          if (writing) {
            Value *value=read(general);if (!value) return fail(error);
            Value *result=koperation_data::emitKoperation(builder,
                descriptor,descriptor,{value},64,true);
            retainHardwareEntries(*ebpfos::koperationOperation(result),
                {"asm_exc_general_protection","exc_general_protection"});
          } else if (!write(general,koperation_data::emitKoperation(builder,descriptor,
              descriptor,{},64,true))) return fail(error);
          continue;
        }
        if (opcode=="LIDT64m" || opcode=="SIDT64m" || opcode=="SGDT64m" || opcode=="LGDT64m") {
          if (inst.getNumOperands()!=5 || item.recovery)
            return fail("descriptor-register transfer requires its decoded memory operand without a source fixup");
          bool storing=opcode=="SIDT64m" || opcode=="SGDT64m";
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),
              opcode=="LGDT64m"?"lgdt64":opcode=="SGDT64m"?"sgdt64":storing?"sidt64":"lidt64");
          if (!descriptor) return fail("descriptor-register transfer requires its image descriptor");
          Value *address=memoryAddress(inst,0,10,true);if (!address) return fail(error);
          Value *result=koperation_data::emitKoperation(builder,
              descriptor,descriptor,{builder.CreateIntToPtr(address,builder.getPtrTy())},
              64,true,10,storing);
          retainHardwareEntries(*ebpfos::koperationOperation(result),
              {"asm_exc_general_protection","exc_general_protection",
               "asm_exc_page_fault","exc_page_fault"});
          continue;
        }
        if (opcode=="STAC") {
          Value *word=koperation_data::emitSourceMemoryFreeKoperation(builder,userOpenId,userOpenId,{},64,true);
          builder.CreateStore(builder.CreateIntToPtr(word,builder.getPtrTy()),userWindow);
          continue;
        }
        if (opcode=="CLAC") {
          Value *token=builder.CreateLoad(builder.getPtrTy(),userWindow);
          koperation_data::emitSourceMemoryFreeKoperation(builder,userCloseId,userCloseId,{token},64,true);
          builder.CreateStore(ConstantPointerNull::get(builder.getPtrTy()),userWindow);
          continue;
        }
        if (item.recovery && opcode=="PREFETCHT0") {
          if (item.exceptionData!=1 || i+1>=instructions.size() ||
              *item.recovery!=instructions[i+1].offset)
            return fail("PREFETCHT0 recovery must be its decoded fallthrough");
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),"prefetcht0");
          if (!descriptor) return fail("protected PREFETCHT0 requires its image descriptor");
          // Linux intentionally prefetches beyond mapped memory. This hint
          // has no architectural load/store footprint; the original type-1
          // exception entry resumes at the next instruction, preserving state.
          Value *address=memoryAddress(inst,0,0,true);
          if (!address) return fail(error);
          koperation_data::emitKoperation(builder,descriptor,(uint64_t(descriptor)<<8)|1,
              {builder.CreateIntToPtr(address,builder.getPtrTy())},64,true);
          builder.CreateBr(blocks[*item.recovery]);break;
        }
        if (item.recovery && (opcode=="RDMSR" || opcode=="WRMSR")) {
          bool writing=opcode=="WRMSR";
          bool defaultRecovery=item.exceptionData==1;
          bool uncheckedRecovery=item.exceptionData==(writing?8:9);
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),
              writing?(uncheckedRecovery?"wrmsr_unchecked":"wrmsr"):
                  uncheckedRecovery?"rdmsr_unchecked":"rdmsr");
          if (!descriptor) return fail(Twine(uncheckedRecovery?"unchecked ":"safe ")+opcode+" requires its image descriptor");
          if (inst.getNumOperands() || (!defaultRecovery && !uncheckedRecovery &&
              ((item.exceptionData&255)!=(writing?10:11) || (item.exceptionData&0xfffff000U) ||
              ((item.exceptionData>>8)&15)==4 || ((item.exceptionData>>8)&15)==5)))
            return fail("unsupported MSR exception register state");
          Value *index=read(registerNumber("ECX"));if (!index) return fail(error);
          Value *result=nullptr,*fault=nullptr;
          if (writing) {
            Value *low=read(registerNumber("EAX")),*high=read(registerNumber("EDX"));
            if (!low || !high) return fail(error);
            Value *value=builder.CreateOr(builder.CreateZExt(low,builder.getInt64Ty()),
                builder.CreateShl(builder.CreateZExt(high,builder.getInt64Ty()),32));
            fault=koperation_data::emitKoperation(builder,descriptor,descriptor,{index,value},32,true);
          } else {
            IRBuilder<> entry(&*function.getEntryBlock().getFirstInsertionPt());
            auto *status=entry.CreateAlloca(builder.getInt32Ty(),nullptr,"asm.msr.error");
            builder.CreateStore(builder.getInt32(0),status);
            Value *value=koperation_data::emitKoperation(builder,descriptor,
                descriptor,{index,status},64,true);
            ebpfos::describeKoperationMemory(*ebpfos::koperationOperation(value),1,4,true);
            result=value;fault=builder.CreateLoad(builder.getInt32Ty(),status);
          }
          auto *success=BasicBlock::Create(function.getContext(),"asm.msr.success",&function);
          auto *recovery=BasicBlock::Create(function.getContext(),"asm.msr.recovery",&function);
          builder.CreateCondBr(builder.CreateICmpNE(fault,builder.getInt32(0)),recovery,success);
          builder.SetInsertPoint(success);
          if (!writing && (!write(registerNumber("EAX"),builder.CreateTrunc(result,builder.getInt32Ty())) ||
              !write(registerNumber("EDX"),builder.CreateTrunc(builder.CreateLShr(result,32),builder.getInt32Ty()))))
            return fail(error);
          builder.CreateBr(blocks[instructions[i+1].offset]);
          builder.SetInsertPoint(recovery);
          static const char *fullRegisters[]={"RAX","RCX","RDX","RBX","RSP","RBP","RSI","RDI",
              "R8","R9","R10","R11","R12","R13","R14","R15"};
          if (!defaultRecovery && !writing &&
              (!write(registerNumber("RAX"),builder.getInt64(0)) ||
               !write(registerNumber("RDX"),builder.getInt64(0)))) return fail(error);
          if (!defaultRecovery && !uncheckedRecovery &&
              !write(registerNumber(fullRegisters[(item.exceptionData>>8)&15]),
                  builder.CreateSExt(fault,builder.getInt64Ty()))) return fail(error);
          // EX_TYPE_DEFAULT changes only IP. The faulting opcode has not
          // written any source register; the original fixup supplies its
          // own error assignment, including that instruction's width.
          // Types 8/9 have no source error-register assignment. Their
          // descriptors retain the original unchecked handler and logging;
          // WRMSR leaves full source AX/DX unchanged on either successor.
          // The exception handler preserves source arithmetic flags. The
          // success path still executes the original XOR/error-clear code.
          builder.CreateBr(blocks[*item.recovery]);break;
        }
        if (item.recovery && !stringMove) {
          unsigned width=0;
          auto loadOpcode=faultLoadOpcode(opcode);
          bool load=loadOpcode.memoryBits!=0;
          unsigned streamingWidth=streamingStoreWidth(opcode);
          unsigned immediateWidth=immediateStoreWidth(opcode);
          for (unsigned candidate:{8U,16U,32U,64U})
            if (opcode=="MOV"+std::to_string(candidate)+(load?"rm":"mr")) width=candidate;
          if (streamingWidth) width=streamingWidth;
          if (immediateWidth) width=immediateWidth;
          if (load) width=loadOpcode.memoryBits;
          if (!width || inst.getNumOperands()!=6 ||
              (immediateWidth?!inst.getOperand(5).isImm():!inst.getOperand(load?0:5).isReg()))
            return fail("unsupported fault-MOV operands");
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),
              load?loadOpcode.descriptor:
              std::string(streamingWidth?"fault_ntstore":"fault_store")+std::to_string(width));
          if ((load || streamingWidth) && !descriptor) return fail("fault MOV requires its image descriptor");
          Value *address=memoryAddress(inst,load?1:0,width/8,!load);
          // MOV r/m64,imm32 sign-extends its encoded immediate. Narrow
          // stores retain only their exact 8/16/32-bit destination word.
          Value *value=load?builder.getIntN(width,0):immediateWidth?
              builder.getIntN(width,width==64?
                  int64_t(int32_t(inst.getOperand(5).getImm())):inst.getOperand(5).getImm()):
              read(inst.getOperand(5).getReg());
          if (!address || !value || !value->getType()->isIntegerTy(width)) return fail(error);
          if (!load && !streamingWidth) {
            if (item.exceptionData!=1 && item.exceptionData!=3)
              return fail("unsupported ordinary store exception handler");
            Value *pointer=builder.CreateIntToPtr(address,builder.getPtrTy());
            unsigned code=(immediateWidth?2:3)|0x60|
                (width==8?0x10:width==16?0x08:width==32?0x00:0x18);
            uint64_t word=code|(1ULL<<8);
            SmallVector<Type *> types{pointer->getType()};
            SmallVector<Value *> arguments{pointer};
            std::string constraints="{r1}";
            if (immediateWidth)
              word|=uint64_t(uint32_t(cast<ConstantInt>(value)->getZExtValue()))<<32;
            else {
              word|=2ULL<<12;types.push_back(value->getType());arguments.push_back(value);
              constraints+=",{r2}";
            }
            unsigned label=arguments.size();
            std::string body=".8byte 229 | ((((${"+std::to_string(label)+
                ":l} - . - 8) / 8) & 65535) << 16) | ("+
                std::to_string(item.exceptionData)+" << 32)\n.8byte "+std::to_string(word);
            auto *signature=FunctionType::get(builder.getVoidTy(),types,false);
            auto *assembly=InlineAsm::get(signature,body,constraints+",!i,~{memory}",true);
            auto *branch=builder.CreateCallBr(signature,assembly,
                blocks[instructions[i+1].offset],{blocks[*item.recovery]},arguments);
            branch->addFnAttr(Attribute::get(function.getContext(),"bpf.asm"));
            branch->setMetadata("ebpfos.asm.protected-store",MDNode::get(function.getContext(),{}));
            ebpfos::describeKoperationMemory(*branch,0,width/8,true);
            break;
          }
          IRBuilder<> entry(&*function.getEntryBlock().getFirstInsertionPt());
          auto *status=entry.CreateAlloca(builder.getInt32Ty(),nullptr,"asm.mov.fault");
          builder.CreateStore(builder.getInt32(0),status);
          Value *result=koperation_data::emitKoperation(builder,descriptor,
              (uint64_t(descriptor)<<8)|item.exceptionData,
              {builder.CreateZExtOrTrunc(value,builder.getInt64Ty()),
               builder.CreateIntToPtr(address,builder.getPtrTy()),status},64,true);
          auto *operation=ebpfos::koperationOperation(result);
          ebpfos::describeKoperationMemory(*operation,1,width/8,!load);
          Value *fault=builder.CreateICmpNE(builder.CreateLoad(builder.getInt32Ty(),status),builder.getInt32(0));
          auto *success=blocks[instructions[i+1].offset];
          if (load) {
            // The faulting MOV does not write its destination. Keep the
            // previous register and aliases on recovery; only the success
            // edge performs the decoded write (including EAX zero-extension).
            success=BasicBlock::Create(function.getContext(),"asm.load.success",&function);
            builder.CreateCondBr(fault,blocks[*item.recovery],success);
            builder.SetInsertPoint(success);
            if (!write(inst.getOperand(0).getReg(),result)) return fail(error);
            builder.CreateBr(blocks[instructions[i+1].offset]);
          } else builder.CreateCondBr(fault,blocks[*item.recovery],success);
          break;
        }
        if (opcode=="CLD" || opcode=="STD") {flag(5,builder.getInt1(opcode=="STD"));continue;}
        if (stringMove || stringStore) {
          if (inst.getNumOperands()!=(stringMove?3U:1U) ||
              StringRef(decoder.registers->getName(inst.getOperand(0).getReg()))!="RDI" ||
              (stringMove && (StringRef(decoder.registers->getName(inst.getOperand(1).getReg()))!="RSI" ||
                             !inst.getOperand(2).isReg() || inst.getOperand(2).getReg())))
            return fail("string instruction needs a 64-bit flat address context");
          unsigned bytes=opcode.ends_with("B")?1:opcode.ends_with("W")?2:opcode.ends_with("L")?4:8;
          bool repeat=prefixes==decoder.repeatPrefix;
          if (item.recovery) {
            if ((opcode!="MOVSB" && opcode!="MOVSQ") || !repeat || (item.exceptionData!=3 && item.exceptionData!=14))
              return fail("unsupported string exception register state");
            unsigned descriptor=koperation_data::descriptorId(*function.getParent(),
                opcode=="MOVSB"?"fault_rep_movsb":"fault_rep_movsq");
            if (!descriptor) return fail(Twine("REP ")+opcode+" exception recovery requires its image descriptor");
            returnDirections.emplace_back(flag(5));
            Value *dest=read(registerNumber("RDI")),*source=read(registerNumber("RSI")),
                *count=read(registerNumber("RCX"));
            if (!dest || !source || !count) return fail(error);
            // The proof checks complete byte footprints; RCX remains an
            // element count at the instruction boundary, with no native glue.
            auto *normal=BasicBlock::Create(function.getContext(),"rep.normal",&function);
            auto *fault=BasicBlock::Create(function.getContext(),"rep.fault",&function);
            auto *remaining=koperation_data::emitFaultRep(builder,descriptor,
                (uint64_t(descriptor)<<8)|item.exceptionData,
                builder.CreateIntToPtr(dest,builder.getPtrTy()),
                builder.CreateIntToPtr(source,builder.getPtrTy()),count,normal,fault);
            for (bool failed:{false,true}) {
              builder.SetInsertPoint(failed?fault:normal);
              Value *left=remaining;
              Value *copied=builder.CreateSub(count,left);
              if (bytes!=1) copied=builder.CreateMul(copied,builder.getInt64(bytes));
              auto advance=[&](Value *address) {
                return builder.CreatePtrToInt(builder.CreateGEP(builder.getInt8Ty(),
                    builder.CreateIntToPtr(address,builder.getPtrTy()),copied),builder.getInt64Ty());
              };
              if (!write(registerNumber("RCX"),left) ||
                  !write(registerNumber("RDI"),advance(dest)) ||
                  !write(registerNumber("RSI"),advance(source))) return fail(error);
              builder.CreateBr(blocks[failed?*item.recovery:instructions[i+1].offset]);
            }
            break;
          }
          // REP STOS with the direction flag known clear (the C entry's, and no STD in the
          // function): whole eight-byte words first, then the remaining words. The one-word loop
          // below is one byte store per iteration for STOSB, since the BPF backend splits a
          // store it cannot see aligned. Every byte gets what REP STOS writes, in another order.
          bool forwardOnly=abi.directionFlagClear;
          for (const auto &candidate:instructions)
            if (decoder.opcodes->getName(candidate.inst.getOpcode())=="STD") forwardOnly=false;
          if (stringStore && repeat && forwardOnly && bytes<8) {
            Value *count=read(registerNumber("RCX")),*dest=read(registerNumber("RDI")),
                *value=read(registerNumber(bytes==1?"AL":bytes==2?"AX":"EAX"));
            if (!count || !dest || !value) return fail(error);
            LLVMContext &context=function.getContext();
            unsigned shift=Log2_32(8/bytes);
            Value *pointer=builder.CreateIntToPtr(dest,builder.getPtrTy());
            Value *words=builder.CreateLShr(count,shift);
            Value *start=builder.CreateShl(words,shift);
            Value *pattern=builder.CreateMul(builder.CreateZExt(value,builder.getInt64Ty()),
                builder.getInt64(UINT64_MAX/((uint64_t(1)<<(bytes*8))-1)));
            auto *head=builder.GetInsertBlock();
            auto *wide=BasicBlock::Create(context,"rep.wide",&function);
            auto *rest=BasicBlock::Create(context,"rep.rest",&function);
            auto *tail=BasicBlock::Create(context,"rep.tail",&function);
            auto *done=BasicBlock::Create(context,"rep.done",&function);
            builder.CreateCondBr(builder.CreateICmpEQ(words,builder.getInt64(0)),rest,wide);
            builder.SetInsertPoint(wide);
            auto *wordIndex=builder.CreatePHI(builder.getInt64Ty(),2);
            wordIndex->addIncoming(builder.getInt64(0),head);
            builder.CreateAlignedStore(pattern,builder.CreateGEP(builder.getInt64Ty(),pointer,wordIndex),
                Align(8),volatileMemoryAccesses);
            Value *nextWord=builder.CreateAdd(wordIndex,builder.getInt64(1));
            wordIndex->addIncoming(nextWord,wide);
            builder.CreateCondBr(builder.CreateICmpNE(nextWord,words),wide,rest);
            builder.SetInsertPoint(rest);
            auto *first=builder.CreatePHI(builder.getInt64Ty(),2);
            first->addIncoming(start,head);first->addIncoming(start,wide);
            builder.CreateCondBr(builder.CreateICmpEQ(first,count),done,tail);
            builder.SetInsertPoint(tail);
            auto *element=builder.CreatePHI(builder.getInt64Ty(),2);
            element->addIncoming(first,rest);
            builder.CreateAlignedStore(value,builder.CreateGEP(builder.getIntNTy(bytes*8),pointer,element),
                Align(bytes),volatileMemoryAccesses);
            Value *nextElement=builder.CreateAdd(element,builder.getInt64(1));
            element->addIncoming(nextElement,tail);
            builder.CreateCondBr(builder.CreateICmpNE(nextElement,count),tail,done);
            builder.SetInsertPoint(done);
            Value *advanced=builder.CreatePtrToInt(builder.CreateGEP(builder.getInt8Ty(),pointer,
                builder.CreateMul(count,builder.getInt64(bytes))),builder.getInt64Ty());
            if (!write(registerNumber("RCX"),builder.getInt64(0)) || !write(registerNumber("RDI"),advanced))
              return fail(error);
            continue;
          }
          BasicBlock *loop=nullptr,*next=nullptr;
          if (repeat) {
            loop=BasicBlock::Create(function.getContext(),"rep.test",&function);
            auto *body=BasicBlock::Create(function.getContext(),"rep.element",&function);
            next=BasicBlock::Create(function.getContext(),"rep.done",&function);
            builder.CreateBr(loop);builder.SetInsertPoint(loop);
            Value *count=read(registerNumber("RCX"));if (!count) return fail(error);
            builder.CreateCondBr(builder.CreateICmpNE(count,builder.getInt64(0)),body,next);
            builder.SetInsertPoint(body);
          }
          Value *dest=read(registerNumber("RDI"));if (!dest) return fail(error);
          Value *source=nullptr,*value=nullptr;
          if (stringMove) {
            source=read(registerNumber("RSI"));if (!source) return fail(error);
            value=loadWord(bytes*8,builder.CreateIntToPtr(source,builder.getPtrTy()));
          } else value=read(registerNumber(bytes==1?"AL":bytes==2?"AX":bytes==4?"EAX":"RAX"));
          if (!value) return fail(error);
          builder.CreateAlignedStore(value,builder.CreateIntToPtr(dest,builder.getPtrTy()),Align(1),volatileMemoryAccesses);
          Value *step=builder.CreateSelect(flag(5),builder.getInt64(-int64_t(bytes)),builder.getInt64(bytes));
          // Keep address arithmetic as typed GEPs. Integer ADD on a known
          // aligned pointer can become OR during O2, losing BPF provenance.
          auto advance=[&](Value *address) {
            return builder.CreatePtrToInt(builder.CreateGEP(builder.getInt8Ty(),
                builder.CreateIntToPtr(address,builder.getPtrTy()),step),builder.getInt64Ty());
          };
          if (!write(registerNumber("RDI"),advance(dest))) return fail(error);
          if (source && !write(registerNumber("RSI"),advance(source))) return fail(error);
          if (repeat) {
            Value *count=read(registerNumber("RCX"));if (!count) return fail(error);
            if (!write(registerNumber("RCX"),builder.CreateSub(count,builder.getInt64(1)))) return fail(error);
            builder.CreateBr(loop);builder.SetInsertPoint(next);
          }
          // MOVS/STOS preserve the arithmetic flags, including zero count.
          continue;
        }
        if (opcode=="RET64") {
          auto outputValue=[&](unsigned index,Type *type)->Value * {
            auto unused=abi.unusedExitOutputs.find(item.offset);
            if (unused!=abi.unusedExitOutputs.end() && unused->second.count(index))
              return PoisonValue::get(type->isPointerTy()?builder.getInt64Ty():type);
            if (auto found=abi.conditionOutputs.find(index);found!=abi.conditionOutputs.end()) return condition(found->second);
            unsigned number=registerNumber(abi.outputs[index]);
            // Read only the result bits promised by the declared type. A
            // narrow C return need not define the rest of its register.
            if (type->isIntegerTy() && type->getIntegerBitWidth()<=32) {
              auto base=machineRegister(decoder.registers->getName(number));
              unsigned bits=type->getIntegerBitWidth()<=8?8:type->getIntegerBitWidth()<=16?16:32;
              for (unsigned alias=1;alias<decoder.registers->getNumRegs();++alias) {
                auto info=machineRegister(decoder.registers->getName(alias));
                if (info && base && base->bits>bits && info->index==base->index &&
                    info->bits==bits && !info->shift) {number=alias;break;}
              }
            }
            return read(number);
          };
          if (abi.directionFlagClear) returnDirections.emplace_back(flag(5));
          Type *ret=function.getReturnType();
          if (ret->isVoidTy()) builder.CreateRetVoid();
          else if ((ret->isIntegerTy() || ret->isPointerTy()) && abi.outputs.size()==1) {
            Value *value=outputValue(0,ret);
            if (!value) return fail(error);
            builder.CreateRet(ret->isPointerTy()?builder.CreateIntToPtr(value,ret):builder.CreateZExtOrTrunc(value,ret));
          } else if (auto *structure=dyn_cast<StructType>(ret)) {
            
            Value *result=PoisonValue::get(ret);
            for (unsigned j=0;j<abi.outputs.size();++j) {
              Type *element=structure->getElementType(j);
              Value *value=outputValue(j,element);
              if (!value || (!element->isIntegerTy() && !element->isPointerTy())) return fail("unsupported result ABI type");
              result=builder.CreateInsertValue(result,element->isPointerTy()?builder.CreateIntToPtr(value,element):builder.CreateZExtOrTrunc(value,element),j);
            }
            builder.CreateRet(result);
          } else return fail("unsupported result ABI");
          break;
        }
        if (desc.isCall()) {
          // The callee's body is a normal closure dependency. Its memory,
          // scheduling and other effects remain an ordinary LLVM call.
          returnDirections.emplace_back(flag(5)); // SysV C requires DF=0.
          auto *callee=function.getParent()->getFunction(item.externalFunction);
          static const char *wide[]={"RDI","RSI","RDX","RCX","R8","R9"};
          static const char *narrow[]={"EDI","ESI","EDX","ECX","R8D","R9D"};
          SmallVector<Value *> arguments;
          for (auto &arg:callee->args()) {
            Value *value=read(registerNumber(arg.getType()->isIntegerTy(32)?
                narrow[arg.getArgNo()]:wide[arg.getArgNo()]));
            if (!value) return fail(error);
            arguments.push_back(arg.getType()->isPointerTy()?
                builder.CreateIntToPtr(value,arg.getType()):value);
          }
          auto *result=builder.CreateCall(callee,arguments);
          result->setAttributes(callee->getAttributes());
          // A C call does not define caller-saved registers or arithmetic
          // flags for this ABI. Freeze them until a later instruction or
          // saved-stack restore defines them; any live unknown is rejected.
          for (StringRef name:{"RAX","RCX","RDX","RSI","RDI","R8","R9","R10","R11"})
            write(registerNumber(name),builder.CreateFreeze(
                PoisonValue::get(builder.getInt64Ty()),"unbound.call.register"));
          if (!callee->getReturnType()->isVoidTy()) {
            Value *value=result;
            if (value->getType()->isPointerTy()) value=builder.CreatePtrToInt(value,builder.getInt64Ty());
            if (value->getType()->isIntegerTy(32)) {
              // A C i32 result specifies EAX, not RAX's upper half. Do not
              // infer a zero extension merely from the source prototype.
              Value *high=builder.CreateFreeze(PoisonValue::get(builder.getInt32Ty()),"unbound.call.return.high");
              if (!write(registerNumber("EAX"),value)) return fail(error);
              value=builder.CreateOr(builder.CreateZExt(value,builder.getInt64Ty()),
                  builder.CreateShl(builder.CreateZExt(high,builder.getInt64Ty()),32));
              // Keep the independently known low aliases. Their values do
              // not depend on the unspecified high half of the C result.
              builder.CreateStore(value,registers[0]);
            } else {
              if (!write(registerNumber("RAX"),value)) return fail(error);
            }
          }
          for (unsigned n=0;n<5;++n)
            flag(n,builder.CreateFreeze(PoisonValue::get(builder.getInt1Ty()),"unbound.call.flag"));
          vectors.clobberCABI();
          flag(5,builder.getFalse());
          continue;
        }
        if (desc.isBranch()) {
          if (!item.branch) {
            // A direct tail transfer forwards the current argument registers
            // and returns the callee's result in the caller's declared ABI.
            // Its body is a separate ordinary compilation/link obligation.
            auto *callee=function.getParent()->getFunction(item.externalFunction);
            SmallVector<Value *> arguments;
            for (auto &arg:function.args()) {
              unsigned number=registerNumber(abi.inputs[arg.getArgNo()]);
              if (arg.getType()->isIntegerTy() && arg.getType()->getIntegerBitWidth()<=32) {
                auto base=machineRegister(decoder.registers->getName(number));
                for (unsigned alias=1;alias<decoder.registers->getNumRegs();++alias) {
                  auto info=machineRegister(decoder.registers->getName(alias));
                  if (info && base && info->index==base->index && info->bits==32) {number=alias;break;}
                }
              }
              Value *value=read(number);if (!value) return fail(error);
              arguments.push_back(arg.getType()->isPointerTy()?builder.CreateIntToPtr(value,arg.getType()):builder.CreateZExtOrTrunc(value,arg.getType()));
            }
            returnDirections.emplace_back(flag(5)); // C callees also require DF=0 on entry
            auto *result=builder.CreateCall(callee,arguments);
            result->setAttributes(callee->getAttributes());
            if (function.getReturnType()->isVoidTy()) builder.CreateRetVoid();else builder.CreateRet(result);
            break;
          }
          if (desc.isConditionalBranch()) {
            if (opcode!="JCC_1" && opcode!="JCC_4") return fail("unsupported conditional branch opcode");
            if (i+1>=instructions.size()) return fail("branch falls past function extent");
            Value *test=condition(inst.getOperand(1).getImm());
            if (!test) return fail(error);
            builder.CreateCondBr(test,blocks[*item.branch],blocks[instructions[i+1].offset]);
          } else builder.CreateBr(blocks[*item.branch]);
          break;
        }
        if (opcode=="NOOP" || opcode=="NOOPL" || opcode=="NOOPW" || opcode=="ENDBR64") continue;
        if (opcode=="SETCCr") {
          if (inst.getNumOperands()!=2 || !inst.getOperand(0).isReg() ||
              !inst.getOperand(1).isImm()) return fail("invalid condition-result operands");
          Value *value=condition(inst.getOperand(1).getImm());
          if (!value || !write(inst.getOperand(0).getReg(),
                              builder.CreateZExt(value,builder.getInt8Ty()))) return fail(error);
          // SETcc writes one byte and preserves every flag, including when
          // that flag supplies the following asm-goto branch.
          continue;
        }
        if (opcode=="SETCCm") {
          if (inst.getNumOperands()!=6 || !inst.getOperand(5).isImm())
            return fail("invalid condition-store operands");
          Value *value=condition(inst.getOperand(5).getImm());
          Value *address=memoryAddress(inst,0,1,true);
          if (!value || !address) return fail(error);
          builder.CreateAlignedStore(builder.CreateZExt(value,builder.getInt8Ty()),
              builder.CreateIntToPtr(address,builder.getPtrTy()),Align(1),volatileMemoryAccesses);
          // SETcc stores exactly one byte and preserves the source flags.
          continue;
        }
        if (opcode=="CLFLUSH" || opcode=="CLFLUSHOPT" || opcode=="CLWB" ||
            opcode=="PREFETCHT0" || opcode=="PREFETCHW") {
          if (inst.getNumOperands()!=5 || !inst.getOperand(4).isReg())
            return fail("invalid cache instruction address");
          // CS/DS/ES/SS bases are ignored in 64-bit mode. FS/GS retain
          // their architectural bases and require a typed machine context.
          MCInst address=inst;
          if (unsigned segment=address.getOperand(4).getReg()) {
            StringRef name=decoder.registers->getName(segment);
            if (name!="CS" && name!="DS" && name!="ES" && name!="SS")
              return fail("segmented cache address requires a typed machine context");
            address.getOperand(4).setReg(0);
          }
          Value *pointer=memoryAddress(address,0,1,true);if (!pointer) return fail(error);
          StringRef operation=opcode=="CLFLUSH"?"clflush":opcode=="CLFLUSHOPT"?"clflushopt":
              opcode=="CLWB"?"clwb":opcode=="PREFETCHT0"?"prefetcht0":"prefetchw";
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),operation);
          if (!descriptor) return fail(Twine("missing KOperation descriptor: ")+opcode);
          koperation_data::emitKoperation(builder,descriptor,descriptor,
              {builder.CreateIntToPtr(pointer,builder.getPtrTy())},64);
          // Cache effects are in the single-opcode descriptor. Source
          // registers, arithmetic flags and memory bytes are preserved.
          continue;
        }
        if (opcode=="LFENCE" || opcode=="SFENCE" || opcode=="WBINVD" || opcode=="WBNOINVD") {
          if (inst.getNumOperands() || inst.getFlags()) return fail("invalid cache/fence instruction");
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),
              opcode.lower());
          if (!descriptor) return fail(Twine("missing KOperation descriptor: ")+opcode);
          koperation_data::emitKoperation(builder,descriptor,descriptor,{},64,true);
          // Native return-register bookkeeping is internal to the KOperation
          // ABI. The source instruction changes no register or flag value.
          continue;
        }
        if (unsigned bits=registerPortWidth(opcode)) {
          bool immediate=opcode.ends_with("ri") || opcode.ends_with("ir");
          if (inst.getNumOperands()!=(immediate?1U:0U) ||
              (immediate && (!inst.getOperand(0).isImm() ||
                  inst.getOperand(0).getImm()<-128 || inst.getOperand(0).getImm()>255)) || (inst.getFlags() &&
              !(bits==16 && inst.getFlags()==decoder.operandSizePrefix)))
            return fail("invalid port instruction operands");
          bool input=opcode.starts_with("IN");
          std::string operation=(input?"in":"out")+std::to_string(bits);
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),operation);
          if (!descriptor) return fail(Twine("missing KOperation descriptor: ")+opcode);
          // The immediate encoding selects an unsigned byte port without
          // reading DX. Both encodings have the same IN/OUT operation; the
          // operation ABI transports the selected port independently of the
          // source register state, including a live unchanged full RDX.
          Value *port=immediate?builder.getInt16(uint8_t(inst.getOperand(0).getImm())):
              read(registerNumber("DX"));if (!port) return fail(error);
          SmallVector<Value *> arguments{builder.CreateZExt(port,builder.getInt64Ty())};
          const char *accumulator=bits==8?"AL":bits==16?"AX":"EAX";
          if (!input) {
            Value *value=read(registerNumber(accumulator));if (!value) return fail(error);
            arguments.push_back(builder.CreateZExt(value,builder.getInt64Ty()));
          }
          Value *value=koperation_data::emitKoperation(builder,descriptor,descriptor,arguments,64,true);
          if (input && !write(registerNumber(accumulator),value)) return fail(error);
          // IN updates only its accumulator width (EAX clears the upper half).
          // OUT changes no source register; both preserve source flags.
          continue;
        }
        if (unsigned bits=streamingStoreWidth(opcode)) {
          if (inst.getNumOperands()!=6 || !inst.getOperand(5).isReg())
            return fail("unsupported non-temporal store operands");
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),
              "ntstore"+std::to_string(bits));
          if (!descriptor) return fail(Twine("missing KOperation descriptor: ")+opcode);
          Value *address=memoryAddress(inst,0,bits/8,true);
          Value *value=read(inst.getOperand(5).getReg());
          if (!address || !value || !value->getType()->isIntegerTy(bits)) return fail(error);
          Value *result=koperation_data::emitKoperation(builder,descriptor,
              descriptor,{builder.CreateZExtOrTrunc(value,builder.getInt64Ty()),
                          builder.CreateIntToPtr(address,builder.getPtrTy())},64,true);
          ebpfos::describeKoperationMemory(*ebpfos::koperationOperation(result),1,bits/8,true);
          // MOVNTI changes neither registers nor flags. Keep ordering at the
          // source's fence; a normal IR store loses its non-temporal effect.
          continue;
        }
        if (unsigned bits=stringPortWidth(opcode)) {
          bool input=opcode.starts_with("INS"),repeat=prefixes==decoder.repeatPrefix;
          if (inst.getNumOperands()!=(input?1U:2U) ||
              !inst.getOperand(0).isReg() ||
              StringRef(decoder.registers->getName(inst.getOperand(0).getReg()))!=(input?"RDI":"RSI") ||
              (!input && (!inst.getOperand(1).isReg() || inst.getOperand(1).getReg())))
            return fail("string port instruction needs a 64-bit flat address context");
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),
              std::string(input?"ins":"outs")+std::to_string(bits));
          if (!descriptor) return fail(Twine("missing KOperation descriptor: ")+opcode);
          unsigned index=registerNumber(input?"RDI":"RSI");
          Value *incomingAddress=read(index);if (!incomingAddress) return fail(error);
          Value *address=builder.CreateIntToPtr(incomingAddress,builder.getPtrTy());
          PHINode *addressPhi=nullptr;
          BasicBlock *loop=nullptr,*next=nullptr;
          if (repeat) {
            auto *initial=builder.GetInsertBlock();
            loop=BasicBlock::Create(function.getContext(),"port.rep.test",&function);
            auto *body=BasicBlock::Create(function.getContext(),"port.rep.element",&function);
            next=BasicBlock::Create(function.getContext(),"port.rep.done",&function);
            builder.CreateBr(loop);builder.SetInsertPoint(loop);
            // Keep the memory index a pointer throughout the instruction's
            // iteration. Integerizing a GEP before an integer PHI lets O2
            // turn an aligned pointer plus a small offset into integer OR.
            addressPhi=builder.CreatePHI(builder.getPtrTy(),2,"port.address");
            addressPhi->addIncoming(address,initial);address=addressPhi;
            Value *count=read(registerNumber("RCX"));if (!count) return fail(error);
            builder.CreateCondBr(builder.CreateICmpNE(count,builder.getInt64(0)),body,next);
            builder.SetInsertPoint(body);
          }
          Value *port=read(registerNumber("DX"));if (!port) return fail(error);
          Value *result=koperation_data::emitKoperation(builder,descriptor,descriptor,
              {builder.CreateZExt(port,builder.getInt64Ty()),address},64,true);
          ebpfos::describeKoperationMemory(*ebpfos::koperationOperation(result),1,bits/8,input);
          Value *step=builder.CreateSelect(flag(5),builder.getInt64(-int64_t(bits/8)),builder.getInt64(bits/8));
          Value *advanced=builder.CreateGEP(builder.getInt8Ty(),address,step);
          if (!write(index,builder.CreatePtrToInt(advanced,builder.getInt64Ty()))) return fail(error);
          if (repeat) {
            Value *count=read(registerNumber("RCX"));if (!count) return fail(error);
            if (!write(registerNumber("RCX"),builder.CreateSub(count,builder.getInt64(1)))) return fail(error);
            addressPhi->addIncoming(advanced,builder.GetInsertBlock());
            builder.CreateBr(loop);builder.SetInsertPoint(next);
            if (!write(index,builder.CreatePtrToInt(addressPhi,builder.getInt64Ty()))) return fail(error);
          }
          // The descriptor performs one element. The source's full DX,
          // accumulator and arithmetic flags survive, including zero REP.
          continue;
        }
        if (opcode=="RDSEED64r" || opcode=="RDRAND64r") {
          if (inst.getFlags() || inst.getNumOperands()!=1 || !inst.getOperand(0).isReg())
            return fail("invalid random instruction operands");
          auto destination=machineRegister(decoder.registers->getName(inst.getOperand(0).getReg()));
          if (!destination || destination->bits!=64 || destination->shift)
            return fail("invalid random instruction register");
          StringRef operation=opcode=="RDSEED64r"?"rdseed64":"rdrand64";
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),operation);
          if (!descriptor) return fail(Twine("missing KOperation descriptor: ")+opcode);
          IRBuilder<> entry(&*function.getEntryBlock().getFirstInsertionPt());
          auto *success=entry.CreateAlloca(builder.getInt8Ty(),nullptr,"kop.random.carry");
          builder.CreateStore(builder.getInt8(0),success);
          Value *value=koperation_data::emitKoperation(builder,descriptor,descriptor,{success},64,true,1,true);
          if (!write(inst.getOperand(0).getReg(),value)) return fail(error);
          flag(0,builder.CreateICmpNE(builder.CreateLoad(builder.getInt8Ty(),success),builder.getInt8(0)));
          // Both instructions define CF and clear OF/SF/ZF/AF/PF. AF has no
          // exposed condition in this state; DF and all other GPRs survive.
          for (unsigned n:{1U,2U,3U,4U}) flag(n,builder.getFalse());
          continue;
        }
        if (opcode=="MOV32rs") {
          if (inst.getFlags() || inst.getNumOperands()!=2 ||
              !inst.getOperand(0).isReg() || !inst.getOperand(1).isReg())
            return fail("invalid segment-selector read operands");
          auto destination=machineRegister(decoder.registers->getName(inst.getOperand(0).getReg()));
          StringRef segment=decoder.registers->getName(inst.getOperand(1).getReg());
          if (!destination || destination->bits!=32 ||
              (segment!="CS" && segment!="SS" && segment!="DS" &&
               segment!="ES" && segment!="FS" && segment!="GS"))
            return fail("invalid segment-selector read register");
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),
              "read_selector_"+segment.lower());
          if (!descriptor) return fail(Twine("missing KOperation descriptor: ")+opcode);
          Value *value=koperation_data::emitKoperation(builder,descriptor,descriptor,{},64);
          if (!write(inst.getOperand(0).getReg(),builder.CreateTrunc(value,builder.getInt32Ty())))
            return fail(error);
          // MOV r32,Sreg zero-extends the visible selector, clearing the
          // destination's high half. It preserves flags and changes neither
          // the selector nor its hidden base. The result is a scalar.
          continue;
        }
        if (opcode=="RDFSBASE" || opcode=="RDFSBASE64") {
          unsigned bits=opcode=="RDFSBASE"?32:64;
          if (inst.getFlags() || inst.getNumOperands()!=1 || !inst.getOperand(0).isReg())
            return fail("invalid FS-base read operands");
          auto destination=machineRegister(decoder.registers->getName(inst.getOperand(0).getReg()));
          if (!destination || destination->bits!=bits) return fail("invalid FS-base destination width");
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),
              bits==32?"rdfsbase32":"rdfsbase64");
          if (!descriptor) return fail(Twine("missing KOperation descriptor: ")+opcode);
          Value *value=koperation_data::emitKoperation(builder,descriptor,descriptor,{},64);
          if (bits==32) value=builder.CreateTrunc(value,builder.getInt32Ty());
          if (!write(inst.getOperand(0).getReg(),value)) return fail(error);
          // RDFSBASE reads machine state without changing arithmetic flags.
          // A 32-bit destination clears its register's upper half.
          continue;
        }
        if (opcode=="RDTSC" || opcode=="RDTSCP" || opcode=="CPUID") {
          if (inst.getNumOperands() || inst.getFlags()) return fail("invalid implicit-register instruction");
          StringRef operation=opcode=="RDTSC"?"rdtsc":opcode=="RDTSCP"?"rdtscp":"cpuid";
          unsigned descriptor=koperation_data::descriptorId(*function.getParent(),operation);
          if (!descriptor) return fail(Twine("missing KOperation descriptor: ")+opcode);
          SmallVector<Value *> arguments;
          AllocaInst *output=nullptr;
          if (opcode=="CPUID") {
            Value *leaf=read(registerNumber("EAX")),*subleaf=read(registerNumber("ECX"));
            if (!leaf || !subleaf) return fail(error);
            // Intel SDM, CPUID leaves 00H/01H: ECX is output only.
            // Other leaves retain their actual input, including an unbound
            // input that must still reject after SSA simplification.
            Value *unindexed=builder.CreateOr(builder.CreateICmpEQ(leaf,builder.getInt32(0)),
                builder.CreateICmpEQ(leaf,builder.getInt32(1)));
            subleaf=builder.CreateSelect(unindexed,builder.getInt32(0),subleaf);
            arguments.append({leaf,subleaf});
          }
          if (opcode!="RDTSC") {
            IRBuilder<> entry(&*function.getEntryBlock().getFirstInsertionPt());
            output=entry.CreateAlloca(opcode=="CPUID"?builder.getInt64Ty():builder.getInt32Ty(),nullptr,"kop.registers");
            builder.CreateStore(ConstantInt::get(cast<IntegerType>(output->getAllocatedType()),0),output);
            arguments.push_back(output);
          }
          Value *result=koperation_data::emitKoperation(builder,descriptor,descriptor,arguments,64);
          if (!write(registerNumber("EAX"),builder.CreateTrunc(result,builder.getInt32Ty()))) return fail(error);
          Value *high=builder.CreateTrunc(builder.CreateLShr(result,32),builder.getInt32Ty());
          if (opcode=="CPUID") {
            Value *cd=builder.CreateLoad(builder.getInt64Ty(),output);
            if (!write(registerNumber("EBX"),high) ||
                !write(registerNumber("ECX"),builder.CreateTrunc(cd,builder.getInt32Ty())) ||
                !write(registerNumber("EDX"),builder.CreateTrunc(builder.CreateLShr(cd,32),builder.getInt32Ty()))) return fail(error);
          } else {
            if (!write(registerNumber("EDX"),high)) return fail(error);
            if (opcode=="RDTSCP" && !write(registerNumber("ECX"),builder.CreateLoad(builder.getInt32Ty(),output))) return fail(error);
          }
          // These instructions preserve RFLAGS; 32-bit writes clear the
          // upper halves through the ordinary register-state operations.
          continue;
        }
        if (opcode=="CLC" || opcode=="STC" || opcode=="CMC") {
          flag(0,opcode=="CLC"?builder.getFalse():opcode=="STC"?builder.getTrue():builder.CreateNot(flag(0)));
          continue;
        }
        int vector=vectors.emit(inst,opcode,[&](unsigned reg) {return read(reg);},
            [&](unsigned first,unsigned bytes) {return memoryAddress(inst,first,bytes);},error);
        if (vector<0) return fail(error);
        if (vector) continue;
        if (opcode=="PUSH64r") {
          Value *value=read(inst.getOperand(0).getReg());if (!value) return fail(error);
          builder.CreateStore(value,stack[depth++]);
          write(registerNumber("RSP"),builder.CreateSub(builder.CreateLoad(builder.getInt64Ty(),registers[4]),builder.getInt64(8)));
          continue;
        }
        if (opcode=="POP64r") {
          if (!write(inst.getOperand(0).getReg(),builder.CreateLoad(builder.getInt64Ty(),stack[--depth]))) return fail(error);
          write(registerNumber("RSP"),builder.CreateAdd(builder.CreateLoad(builder.getInt64Ty(),registers[4]),builder.getInt64(8)));
          continue;
        }
        bool done=false;
        for (unsigned bits:{8U,16U,32U,64U}) {
          std::string width=std::to_string(bits);
          bool conditionalMemory=opcode=="CMOV"+width+"rm";
          if (bits!=8 && (conditionalMemory || opcode=="CMOV"+width+"rr")) {
            unsigned conditionIndex=conditionalMemory?7:3;
            if (inst.getNumOperands()!=conditionIndex+1 ||
                !inst.getOperand(0).isReg() || !inst.getOperand(1).isReg() ||
                inst.getOperand(0).getReg()!=inst.getOperand(1).getReg() ||
                !inst.getOperand(conditionIndex).isImm() ||
                inst.getOperand(conditionIndex).getImm()<0 ||
                inst.getOperand(conditionIndex).getImm()>15 ||
                (!conditionalMemory && !inst.getOperand(2).isReg()))
              return fail("invalid conditional-move operand");
            Value *previous=read(inst.getOperand(1).getReg()),*source=nullptr;
            if (conditionalMemory) {
              // CMOV reads its memory source even when the condition is false.
              // Keep that access outside the select, including when LLVM
              // proves the predicate false or the selected values equal.
              // An ordinary load would then be dead and lose the native
              // fault/access obligation before the verifier sees it.
              Value *address=memoryAddress(inst,2,bits/8,true);
              if (!address) return fail(error);
              source=loadWord(bits,builder.CreateIntToPtr(address,builder.getPtrTy()),true);
            } else source=read(inst.getOperand(2).getReg());
            Value *test=condition(inst.getOperand(conditionIndex).getImm());
            if (!previous || !source || !test ||
                !write(inst.getOperand(0).getReg(),builder.CreateSelect(test,source,previous)))
              return fail(error);
            // Flags are unchanged; write() retains 16-bit upper lanes and
            // clears the upper half of a 32-bit destination on either outcome.
            done=true;break;
          }
          if ((bits==32 || bits==64) && opcode=="BSWAP"+width+"r") {
            if (inst.getNumOperands()!=2 || !inst.getOperand(0).isReg() || !inst.getOperand(1).isReg())
              return fail("invalid byte-swap operand");
            Value *value=read(inst.getOperand(1).getReg());
            if (!value || !write(inst.getOperand(0).getReg(),builder.CreateUnaryIntrinsic(Intrinsic::bswap,value)))
              return fail(error);
            done=true;break;
          }
          if ((bits==32 || bits==64) && opcode=="RORX"+width+"ri") {
            if (inst.getNumOperands()!=3 || !inst.getOperand(0).isReg() ||
                !inst.getOperand(1).isReg() || !inst.getOperand(2).isImm()) return fail("invalid flag-preserving rotate operand");
            Value *value=read(inst.getOperand(1).getReg());if (!value) return fail(error);
            auto *rotate=Intrinsic::getDeclaration(function.getParent(),Intrinsic::fshr,{value->getType()});
            if (!write(inst.getOperand(0).getReg(),builder.CreateCall(rotate,{value,value,
                builder.getIntN(bits,unsigned(inst.getOperand(2).getImm())&(bits-1))}))) return fail(error);
            done=true;break;
          }
          bool immediateStore=opcode=="MOV"+width+"mi" || (bits==64 && opcode=="MOV64mi32");
          if (opcode=="MOV"+width+"rm" || opcode=="MOV"+width+"mr" || immediateStore ||
              opcode=="LEA"+width+"r") {
            bool store=opcode.ends_with("mr") || immediateStore,lea=opcode.starts_with("LEA");
            Value *address=memoryAddress(inst,store?0:1,lea?0:bits/8,!lea);if (!address) return fail(error);
            Value *pointer=builder.CreateIntToPtr(address,builder.getPtrTy());
            if (store) {
              Value *value=operand(inst.getOperand(5),bits);if (!value) return fail(error);
              builder.CreateAlignedStore(value,pointer,Align(1),volatileMemoryAccesses);
            } else {
              Value *value=lea?builder.CreateZExtOrTrunc(address,builder.getIntNTy(bits)):
                  loadWord(bits,pointer);
              if (!write(inst.getOperand(0).getReg(),value)) return fail(error);
            }
            done=true;break;
          }
          for (unsigned sourceBits:{8U,16U,32U}) {
            if (sourceBits>=bits) continue;
            bool memory=opcode=="MOVZX"+width+"rm"+std::to_string(sourceBits);
            bool registerMove=opcode=="MOVZX"+width+"rr"+std::to_string(sourceBits);
            if (!memory && !registerMove) continue;
            Value *value=nullptr;
            if (memory) {
              Value *address=memoryAddress(inst,1,sourceBits/8,true);if (!address) return fail(error);
              value=loadWord(sourceBits,builder.CreateIntToPtr(address,builder.getPtrTy()));
            } else value=read(inst.getOperand(1).getReg());
            if (!value || !write(inst.getOperand(0).getReg(),builder.CreateZExt(value,builder.getIntNTy(bits)))) return fail(error);
            done=true;break;
          }
          if (done) break;
          for (StringRef operation:{"ADC","SBB"}) {
            bool subtract=operation=="SBB";
            bool accumulator=opcode==operation.str()+width+"i"+(bits==64?"32":width);
            bool memoryRight=opcode==operation.str()+width+"rm";
            if (!accumulator && !memoryRight && opcode!=operation.str()+width+"rr" &&
                opcode!=operation.str()+width+"ri" && opcode!=operation.str()+width+"ri8" &&
                opcode!=operation.str()+width+"ri32") continue;
            unsigned destination=accumulator?registerNumber(bits==64?"RAX":bits==32?"EAX":bits==16?"AX":"AL"):
                inst.getOperand(0).getReg();
            Value *left=accumulator?read(destination):operand(inst.getOperand(1),bits);
            Value *right=nullptr;
            if (memoryRight) {
              Value *address=memoryAddress(inst,2,bits/8,true);if (!address) return fail(error);
              right=loadWord(bits,builder.CreateIntToPtr(address,builder.getPtrTy()));
            } else right=operand(inst.getOperand(accumulator?0:2),bits);
            if (!left || !right) return fail(error);
            Value *carry=builder.CreateZExt(flag(0),builder.getIntNTy(bits));
            Value *first=subtract?builder.CreateSub(left,right):builder.CreateAdd(left,right);
            Value *result=subtract?builder.CreateSub(first,carry):builder.CreateAdd(first,carry);
            arithmeticFlags(left,right,result,subtract,true);
            flag(0,builder.CreateOr(subtract?builder.CreateICmpULT(left,right):builder.CreateICmpULT(first,left),
                subtract?builder.CreateICmpULT(first,carry):builder.CreateICmpULT(result,first)));
            if (!write(destination,result)) return fail(error);
            done=true;break;
          }
          if (done) break;
          if (opcode=="MUL"+width+"r" || opcode=="MUL"+width+"m") {
            bool memory=opcode.ends_with("m");
            if (inst.getNumOperands()!=(memory?5U:1U)) return fail("invalid unsigned multiply operands");
            unsigned accumulator=registerNumber(bits==64?"RAX":bits==32?"EAX":bits==16?"AX":"AL");
            Value *left=read(accumulator),*right=nullptr;
            if (memory) {
              Value *address=memoryAddress(inst,0,bits/8,true);if (!address) return fail(error);
              right=loadWord(bits,builder.CreateIntToPtr(address,builder.getPtrTy()));
            } else right=operand(inst.getOperand(0),bits);
            if (!left || !right) return fail(error);
            Value *low=nullptr,*high=nullptr;
            if (bits<64) {
              Type *wide=builder.getIntNTy(bits*2);
              Value *product=builder.CreateMul(builder.CreateZExt(left,wide),builder.CreateZExt(right,wide));
              low=builder.CreateTrunc(product,builder.getIntNTy(bits));
              high=builder.CreateTrunc(builder.CreateLShr(product,builder.getIntN(bits*2,bits)),builder.getIntNTy(bits));
              // MUL8 writes AX; the other widths write the accumulator and
              // data register separately, preserving their x86 alias rules.
              if (bits==8 && !write(registerNumber("AX"),product)) return fail(error);
            } else {
              // Form the high word from four 32-bit limbs. No i128 libcall
              // or BPF-wide multiply is needed; both middle sums fit i64.
              Value *mask=builder.getInt64(0xffffffff),*shift=builder.getInt64(32);
              Value *a0=builder.CreateAnd(left,mask),*a1=builder.CreateLShr(left,shift);
              Value *b0=builder.CreateAnd(right,mask),*b1=builder.CreateLShr(right,shift);
              Value *p00=builder.CreateMul(a0,b0);
              Value *middle=builder.CreateAdd(builder.CreateMul(a1,b0),builder.CreateLShr(p00,shift));
              Value *other=builder.CreateAdd(builder.CreateMul(a0,b1),builder.CreateAnd(middle,mask));
              high=builder.CreateAdd(builder.CreateMul(a1,b1),
                  builder.CreateAdd(builder.CreateLShr(middle,shift),builder.CreateLShr(other,shift)));
              low=builder.CreateMul(left,right);
            }
            if (bits!=8 && (!write(accumulator,low) ||
                !write(registerNumber(bits==64?"RDX":bits==32?"EDX":"DX"),high))) return fail(error);
            Value *overflow=builder.CreateICmpNE(high,builder.getIntN(bits,0));
            flag(0,overflow);flag(3,overflow);
            for (unsigned n:{1U,2U,4U}) flag(n,undefinedFlag());
            done=true;break;
          }
          if (bits!=8 && opcode=="POPCNT"+width+"rr") {
            Value *value=read(inst.getOperand(1).getReg());if (!value) return fail(error);
            auto *count=Intrinsic::getDeclaration(function.getParent(),Intrinsic::ctpop,{value->getType()});
            Value *result=builder.CreateCall(count,{value});
            flag(1,builder.CreateICmpEQ(value,builder.getIntN(bits,0)));
            for (unsigned n:{0U,2U,3U,4U}) flag(n,builder.getFalse());
            if (!write(inst.getOperand(0).getReg(),result)) return fail(error);
            done=true;break;
          }
          if (bits!=8) for (StringRef operation:{"BT","BTS","BTR","BTC"}) {
            if (opcode!=operation.str()+width+"rr" && opcode!=operation.str()+width+"ri8") continue;
            bool test=operation=="BT";
            unsigned source=test?0:1;
            Value *value=read(inst.getOperand(source).getReg());
            Value *index=operand(inst.getOperand(source+1),bits);
            if (!value || !index) return fail(error);
            index=builder.CreateAnd(index,builder.getIntN(bits,bits-1));
            Value *mask=builder.CreateShl(builder.getIntN(bits,1),index);
            flag(0,builder.CreateICmpNE(builder.CreateAnd(value,mask),builder.getIntN(bits,0)));
            // BT preserves ZF; OF/SF/PF are architecturally undefined.
            for (unsigned n:{2U,3U,4U}) flag(n,undefinedFlag());
            if (!test) {
              Value *result=operation=="BTS"?builder.CreateOr(value,mask):
                  operation=="BTR"?builder.CreateAnd(value,builder.CreateNot(mask)):builder.CreateXor(value,mask);
              if (!write(inst.getOperand(0).getReg(),result)) return fail(error);
            }
            done=true;break;
          }
          if (done) break;
          if (opcode=="INC"+width+"r" || opcode=="DEC"+width+"r") {
            Value *left=read(inst.getOperand(1).getReg());if (!left) return fail(error);
            Value *one=builder.getIntN(bits,1),*carry=flag(0);
            bool subtract=opcode.starts_with("DEC");
            Value *result=subtract?builder.CreateSub(left,one):builder.CreateAdd(left,one);
            arithmeticFlags(left,one,result,subtract);flag(0,carry);
            if (!write(inst.getOperand(0).getReg(),result)) return fail(error);
            done=true;break;
          }
          if (opcode=="MOV"+width+"rr" || opcode=="MOV"+width+"ri" || opcode=="MOV"+width+"ri32") {
            Value *value=nullptr;
            if (!item.runtimeCapture.empty()) {
              auto *captured=runtime_capture::cell(*function.getParent(),item.runtimeCapture);
              if (!captured || (!captured->getValueType()->isIntegerTy(bits) &&
                  !(bits==64 && captured->getValueType()->isPointerTy())))
                return fail("runtime pointer capture has no matching typed cell");
              value=builder.CreateLoad(captured->getValueType(),captured,"runtime.captured");
              if (value->getType()->isPointerTy()) value=builder.CreatePtrToInt(value,builder.getInt64Ty());
            } else value=operand(inst.getOperand(1),bits);
            if (!value || !write(inst.getOperand(0).getReg(),value)) return fail(error);
            done=true;break;
          }
          if ((bits==32 || bits==64) &&
              (opcode=="ROR"+width+"ri" || opcode=="ROL"+width+"ri" ||
               opcode=="ROR"+width+"r1" || opcode=="ROL"+width+"r1" || opcode=="SHLD"+width+"rri8")) {
            bool doubleShift=opcode.starts_with("SHLD"),rightRotate=opcode.starts_with("ROR");
            bool implicitOne=opcode.ends_with("r1");
            unsigned immediate=doubleShift?3:2;
            if (inst.getNumOperands()!=immediate+(implicitOne?0:1) ||
                (!implicitOne && !inst.getOperand(immediate).isImm()))
              return fail("invalid rotate/double-shift operand");
            Value *left=read(inst.getOperand(1).getReg());
            Value *right=doubleShift?read(inst.getOperand(2).getReg()):left;
            if (!left || !right) return fail(error);
            unsigned count=implicitOne?1:unsigned(inst.getOperand(immediate).getImm())&(bits-1);
            Value *result=left;
            if (count) {
              auto *intrinsic=Intrinsic::getDeclaration(function.getParent(),rightRotate?Intrinsic::fshr:Intrinsic::fshl,{left->getType()});
              result=builder.CreateCall(intrinsic,{left,right,builder.getIntN(bits,count)});
              Value *carry=doubleShift?builder.CreateTrunc(builder.CreateLShr(left,builder.getIntN(bits,bits-count)),builder.getInt1Ty()):
                  rightRotate?builder.CreateICmpSLT(result,builder.getIntN(bits,0)):builder.CreateTrunc(result,builder.getInt1Ty());
              flag(0,carry);
              Value *overflow=rightRotate?builder.CreateXor(builder.CreateICmpSLT(result,builder.getIntN(bits,0)),
                  builder.CreateTrunc(builder.CreateLShr(result,builder.getIntN(bits,bits-2)),builder.getInt1Ty())):
                  doubleShift?builder.CreateXor(builder.CreateICmpSLT(left,builder.getIntN(bits,0)),builder.CreateICmpSLT(result,builder.getIntN(bits,0))):
                  builder.CreateXor(builder.CreateICmpSLT(result,builder.getIntN(bits,0)),carry);
              flag(3,count==1?overflow:undefinedFlag());
              if (doubleShift) resultFlags(result);
            }
            if (!write(inst.getOperand(0).getReg(),result)) return fail(error);
            done=true;break;
          }
          for (StringRef operation:{"AND","OR"}) {
            bool memoryUpdate=opcode==operation.str()+width+"mr" ||
                opcode==operation.str()+width+"mi" || opcode==operation.str()+width+"mi8" ||
                opcode==operation.str()+width+"mi32";
            if (!memoryUpdate) continue;
            if (inst.getNumOperands()!=6) return fail("unsupported memory logical operands");
            unsigned descriptor=koperation_data::descriptorId(*function.getParent(),
                "local_"+operation.lower()+width);
            if (!descriptor) return fail("memory AND/OR requires its image instruction descriptor");
            Value *address=memoryAddress(inst,0,bits/8,true);
            Value *mask=operand(inst.getOperand(5),bits);
            if (!address || !mask || !mask->getType()->isIntegerTy(bits)) return fail(error);
            koperation_data::emitKoperation(builder,descriptor,descriptor,
                {builder.CreateIntToPtr(address,builder.getPtrTy()),
                 builder.CreateZExtOrTrunc(mask,bits<32?builder.getInt32Ty():builder.getIntNTy(bits))},
                32,true,bits/8,true);
            // The existing unlocked descriptor returns no observed word.
            // Never reread shared memory to reconstruct this instruction's
            // flags: a remote write may intervene. Keep the missing result
            // explicit until dead-state pruning. Constant masks can still
            // determine flags without depending on the missing old word.
            Value *old=builder.CreateFreeze(PoisonValue::get(builder.getIntNTy(bits)),
                "unbound.koperation.memoryword");
            Value *result=operation=="AND"?builder.CreateAnd(old,mask):builder.CreateOr(old,mask);
            resultFlags(result);flag(0,builder.getFalse());flag(3,builder.getFalse());
            done=true;break;
          }
          if (done) break;
          for (StringRef operation:{"ADD","SUB","AND","OR","XOR","IMUL","SHR","SAR","SHL","CMP","TEST"}) {
            bool shift=operation=="SHR" || operation=="SAR" || operation=="SHL";
            bool compare=operation=="CMP" || operation=="TEST";
            bool accumulator=opcode==operation.str()+width+"i"+(bits==64?"32":width);
            bool memoryRight=!shift && opcode==operation.str()+width+"rm";
            bool memoryLeft=compare && (opcode==operation.str()+width+"mr" ||
                opcode==operation.str()+width+"mi" || opcode==operation.str()+width+"mi8" ||
                opcode==operation.str()+width+"mi32");
            if (!accumulator && !memoryRight && !memoryLeft && opcode!=operation.str()+width+"rr" && opcode!=operation.str()+width+"ri" &&
                opcode!=operation.str()+width+"ri8" && opcode!=operation.str()+width+"ri32" && opcode!=operation.str()+width+"rri" &&
                opcode!=operation.str()+width+"rri8" && !(shift && opcode==operation.str()+width+"r1")) continue;
            unsigned leftIndex=compare?0:1;
            unsigned destination=memoryLeft?0:accumulator?registerNumber(bits==64?"RAX":bits==32?"EAX":bits==16?"AX":"AL"):inst.getOperand(0).getReg();
            Value *left=nullptr;
            if (memoryLeft) {
              Value *address=memoryAddress(inst,0,bits/8,true);if (!address) return fail(error);
              left=loadWord(bits,builder.CreateIntToPtr(address,builder.getPtrTy()));
            } else left=accumulator?read(destination):operand(inst.getOperand(leftIndex),bits);
            Value *right=nullptr;
            if (!item.runtimeCapture.empty()) {
              auto *captured=runtime_capture::cell(*function.getParent(),item.runtimeCapture);
              if (!shift || bits!=32 || !captured || !captured->getValueType()->isIntegerTy(8))
                return fail("runtime shift capture has no matching typed cell");
              right=builder.CreateZExt(builder.CreateLoad(captured->getValueType(),captured,
                  "runtime.captured"),builder.getInt32Ty());
            } else if (memoryRight) {
              Value *address=memoryAddress(inst,leftIndex+1,bits/8,true);if (!address) return fail(error);
              right=loadWord(bits,builder.CreateIntToPtr(address,builder.getPtrTy()));
            } else right=memoryLeft?operand(inst.getOperand(5),bits):accumulator?operand(inst.getOperand(0),bits):
                shift && opcode.ends_with("r1")?builder.getIntN(bits,1):operand(inst.getOperand(leftIndex+1),bits);
            if (!accumulator && !memoryRight && !memoryLeft && !(shift && opcode.ends_with("r1")) &&
                inst.getOperand(leftIndex).isReg() && inst.getOperand(leftIndex+1).isReg() &&
                inst.getOperand(leftIndex).getReg()==inst.getOperand(leftIndex+1).getReg())
              right=left; // the two MC operands read the same register state
            if (!left || !right) return fail(error);
            Value *result=nullptr;
            if (operation=="ADD") {result=builder.CreateAdd(left,right);arithmeticFlags(left,right,result,false);}
            else if (operation=="SUB" || operation=="CMP") {result=builder.CreateSub(left,right);arithmeticFlags(left,right,result,true);}
            else if (operation=="IMUL") {
              result=builder.CreateMul(left,right);
              Type *wide=builder.getIntNTy(bits*2);
              Value *product=builder.CreateMul(builder.CreateSExt(left,wide),builder.CreateSExt(right,wide));
              Value *overflow=builder.CreateICmpNE(product,builder.CreateSExt(result,wide));
              flag(0,overflow);flag(3,overflow);
              for (unsigned n:{1U,2U,4U}) flag(n,undefinedFlag());
            } else if (!shift) {
              result=operation=="AND" || operation=="TEST"?builder.CreateAnd(left,right):
                  operation=="OR"?builder.CreateOr(left,right):builder.CreateXor(left,right);
              resultFlags(result);flag(0,builder.getFalse());flag(3,builder.getFalse());
            } else {
              Value *count=builder.CreateAnd(right,builder.getIntN(bits,bits==64?63:31));
              Value *zero=builder.CreateICmpEQ(count,builder.getIntN(bits,0));
              Value *large=builder.CreateICmpUGE(count,builder.getIntN(bits,bits));
              Value *safe=builder.CreateAnd(count,builder.getIntN(bits,bits-1));
              Value *oldCF=flag(0),*oldOF=flag(3),*oldZF=flag(1),*oldSF=flag(2),*oldPF=flag(4);
              result=operation=="SHL"?builder.CreateShl(left,safe):operation=="SHR"?builder.CreateLShr(left,safe):builder.CreateAShr(left,safe);
              Value *fill=operation=="SAR"?builder.CreateAShr(left,builder.getIntN(bits,bits-1)):builder.getIntN(bits,0);
              result=builder.CreateSelect(large,fill,result);
              Value *carryShift=operation=="SHL"?builder.CreateSub(builder.getIntN(bits,bits),count):builder.CreateSub(count,builder.getIntN(bits,1));
              Value *carryBit=builder.CreateTrunc(builder.CreateLShr(left,builder.CreateAnd(carryShift,builder.getIntN(bits,bits-1))),builder.getInt1Ty());
              Value *largeCarry=operation=="SAR"?builder.CreateICmpSLT(left,builder.getIntN(bits,0)):
                  undefinedFlag();
              carryBit=builder.CreateSelect(large,largeCarry,carryBit);
              flag(0,builder.CreateSelect(zero,oldCF,carryBit));
              Value *overflow=operation=="SAR"?builder.getFalse():operation=="SHR"?
                  builder.CreateICmpSLT(left,builder.getIntN(bits,0)):
                  builder.CreateXor(builder.CreateICmpSLT(result,builder.getIntN(bits,0)),carryBit);
              overflow=builder.CreateSelect(builder.CreateICmpEQ(count,builder.getIntN(bits,1)),overflow,undefinedFlag());
              flag(3,builder.CreateSelect(zero,oldOF,overflow));
              resultFlags(result);
              flag(1,builder.CreateSelect(zero,oldZF,flag(1)));
              flag(2,builder.CreateSelect(zero,oldSF,flag(2)));
              flag(4,builder.CreateSelect(zero,oldPF,flag(4)));
            }
            if (!compare && !write(destination,result)) return fail(error);
            done=true;break;
          }
          if (done) break;
        }
        if (!done) return fail(Twine("unsupported opcode (semantics or KOperation required): ")+opcode);
      }
      if (!builder.GetInsertBlock()->getTerminator()) return fail("function falls past its symbol extent");
    }
    // SSA, frame and entry-state proofs concern the whole function. The
    // last emitted instruction is not the cause of a later proof failure.
    current=nullptr;
    DominatorTree tree(function);SmallVector<AllocaInst *> promote;
    for (auto &slot:registers) promote.push_back(slot);
    for (auto &parts:aliases) for (auto &slot:parts) promote.push_back(slot);
    for (auto &slot:flags) promote.push_back(slot);
    for (auto &slot:stack) promote.push_back(slot);
    if (userWindow) promote.push_back(userWindow);
    vectors.allocas(promote);
    PromoteMemToReg(promote,tree);
    bool deleted;
    do {
      deleted=false;
      SimplifyQuery query(function.getParent()->getDataLayout());
      query.DT=&tree;query.CanUseUndef=false;
      for (auto &block:function) for (auto &inst:make_early_inc_range(block))
        if (!isa<FreezeInst>(inst)) {
          // SSA exposes x86 zero-register idioms such as XOR EAX,EAX. Fold
          // identities, but never choose a value for an unbound freeze.
          if (Value *value=simplifyInstruction(&inst,query.getWithInstruction(&inst))) {
            if (value!=&inst) {inst.replaceAllUsesWith(value);deleted=true;}
          }
          if (isInstructionTriviallyDead(&inst)) {inst.eraseFromParent();deleted=true;}
        } else if (inst.use_empty()) {inst.eraseFromParent();deleted=true;}
    } while (deleted);
    // Partial-register updates can leave pure SSA cycles for unused wider
    // aliases. Mark from effects and every terminator, then delete dead
    // cycles without choosing a frozen value or changing the source CFG.
    auto pruneDeadComputation=[&]() {
      SmallPtrSet<Instruction *,32> live;
      SmallVector<Instruction *> worklist,dead;
      auto mark=[&](Instruction *instruction) {
        if (live.insert(instruction).second) worklist.push_back(instruction);
      };
      for (auto &block:function) for (auto &instruction:block)
        if (instruction.isTerminator() || instruction.mayHaveSideEffects()) mark(&instruction);
      for (auto &direction:returnDirections)
        if (auto *instruction=dyn_cast_or_null<Instruction>(direction)) mark(instruction);
      while (!worklist.empty()) {
        auto *instruction=worklist.pop_back_val();
        for (auto &operand:instruction->operands())
          if (auto *dependency=dyn_cast<Instruction>(operand.get())) mark(dependency);
      }
      for (auto &block:function) for (auto &instruction:block)
        if (!live.count(&instruction)) dead.push_back(&instruction);
      for (auto *instruction:dead) instruction->dropAllReferences();
      for (auto *instruction:dead) instruction->eraseFromParent();
    };
    pruneDeadComputation();
    for (auto &block:function) for (auto &instruction:make_early_inc_range(block)) {
      auto *operation=dyn_cast<BinaryOperator>(&instruction);
      if (!operation || operation->getOpcode()!=Instruction::Xor ||
          !operation->getType()->isIntegerTy(1)) continue;
      auto *constant=dyn_cast<ConstantInt>(operation->getOperand(1));
      auto *comparison=dyn_cast<ICmpInst>(operation->getOperand(0));
      if (!constant || !constant->isOne() || !comparison) continue;
      IRBuilder<> builder(operation);
      auto *inverse=builder.CreateICmp(comparison->getInversePredicate(),
          comparison->getOperand(0),comparison->getOperand(1));
      operation->replaceAllUsesWith(inverse);operation->eraseFromParent();
    }
    FunctionAnalysisManager analyses;PassBuilder passes;
    passes.registerFunctionAnalyses(analyses);
    for (const auto &footprint:repeatedFootprints) {
      auto *count=static_cast<Value *>(footprint.count);
      if (!count || !count->getType()->isIntegerTy(64) ||
          analyses.getResult<ScalarEvolutionAnalysis>(function).getUnsignedRange(
              analyses.getResult<ScalarEvolutionAnalysis>(function).getSCEV(count)).getUnsignedMax().ugt(
                  APInt(64,UINT64_MAX/footprint.bytes)))
        return fail("REP element count lacks a nonoverflowing byte footprint");
    }
    if (!vectors.validateAlignments(error,analyses.getResult<ScalarEvolutionAnalysis>(function))) return fail(error);
    if (!frames.validateIndexed(function,analyses.getResult<ScalarEvolutionAnalysis>(function),
          analyses.getResult<LazyValueAnalysis>(function),tree,error)) return fail(error);
    // Check native vector alignment before scalar replacement can remove a
    // local access. All bytes start as frozen unknowns, so an uninitialized
    // read remains an explicit incoming-state failure after promotion.
    if (frames.hasStorage()) {
      SROAPass(SROAOptions::PreserveCFG).run(function,analyses);
      // Frame promotion can expose dead save/restore SSA cycles. Remove
      // those uses before checking for live incoming register values.
      pruneDeadComputation();
    }
    // WeakVH keeps the identity of each read freeze, clearing on deletion
    // rather than following replacements to an unbound-state freeze. Its
    // operands still participate in the full incoming-state check below.
    SmallPtrSet<Value *,32> loadedWords;
    for (auto &word:memoryWords) if (word) loadedWords.insert(word);
    for (auto &block:function) for (auto &inst:block)
      if (isa<FreezeInst>(inst) && !inst.use_empty() && !loadedWords.count(&inst))
        return fail(inst.getName().starts_with("unbound.koperation.memoryword")?
            "memory AND/OR flag result requires its instruction descriptor contract":
            inst.getName().starts_with("undefined.flag")?
            "function uses architecturally undefined flags":
            Twine("function reads incoming state not bound by its caller ABI: ")+inst.getName());
    for (auto &direction:returnDirections) {
      auto *constant=dyn_cast_or_null<ConstantInt>(direction);
      if (!constant || !constant->isZero()) return fail("C ABI call or return requires a clear direction flag");
    }
    
    return true;
  }
};

inline bool liftObjectFunction(Function &function,const object::ObjectFile &object,
                               object::SymbolRef symbol,const FunctionRegisterABI &abi,
                               ObjectDecoder &decoder,std::string &failure,const MachineFeatures *features=nullptr) {
  if (!function.isDeclaration()) {failure="existing body is not replaced";return false;}
  if (!isa<object::ELF64LEObjectFile>(object) || object.getArch()!=Triple::x86_64) {
    failure="whole-function decoder requires x86-64 ELF";return false;
  }
  auto instructions=decodeObjectFunction(object,symbol,decoder,features);
  if (!instructions) {failure=toString(instructions.takeError());return false;}
  auto *declarationDebug=function.getSubprogram();
  function.setSubprogram(nullptr); // a declaration's non-distinct node is not a definition
  FunctionEmitter emitter(function,decoder,object);
  if (emitter.emit(*instructions,abi,failure)) return true;
  function.setSubprogram(declarationDebug);
  return false;
}
} // namespace asm_lifter
