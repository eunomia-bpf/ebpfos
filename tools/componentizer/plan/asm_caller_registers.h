// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <tuple>

namespace asm_lifter {
// Recover the unspecified high halves of narrow register constraints only
// from the original native callers. A 32-bit constraint by itself is not a
// MOV32 instruction and establishes no such fact.
class NativeCallerRegisters {
  struct Instruction {MCInst inst;uint64_t address,size;std::optional<uint64_t> target;};
  struct Calls {bool valid=false;unsigned count=0;uint16_t zeroHigh=0;};
  const object::ObjectFile &image;
  const std::map<std::string,ObjectSymbol> &symbols;
  const MachineFeatures *features;
  ObjectDecoder decoder;
  std::vector<LinuxSectionRecord> records;
  bool sectionsValid=false;
  std::map<std::tuple<std::string,uint64_t,bool,bool,uint16_t>,Calls> cache;
  std::function<uint16_t(StringRef)> incoming;
  std::map<uint64_t,std::map<std::string,unsigned>> incomingCalls;
  bool incomingIndexed=false,incomingValid=true;
  std::set<uint64_t> escapingAddresses;
  std::map<uint64_t,uint16_t> leafMasks;
  static uint16_t bit(unsigned bank) {return uint16_t(1)<<bank;}
  static bool memoryString(StringRef opcode) {
    return opcode=="MOVSB" || opcode=="MOVSW" || opcode=="MOVSL" || opcode=="MOVSQ" ||
        opcode=="STOSB" || opcode=="STOSW" || opcode=="STOSL" || opcode=="STOSQ";
  }
  uint16_t leafPreserved(uint64_t address) {
    if (leafMasks.count(address)) return leafMasks.at(address);
    uint16_t preserved=UINT16_MAX;bool found=false;
    for (auto &[name,symbol]:symbols) {
      if (symbol.address!=address) continue;
      found=true;
      auto bytes=symbolBytes(image,symbol);
      if (!bytes) {consumeError(bytes.takeError());preserved=0;break;}
      for (const auto &record:records) {
        uint64_t site=record.original.section.getAddress()+record.original.offset;
        if (site>=address && site-address<symbol.size) preserved=0;
      }
      for (uint64_t offset=0;preserved && offset<bytes->size();) {
        MCInst inst;uint64_t size,target;
        if (!decoder.decode(bytes->drop_front(offset),address+offset,inst,size) || size>bytes->size()-offset) {preserved=0;break;}
        const auto &desc=decoder.opcodes->get(inst.getOpcode());
        StringRef opcode=decoder.opcodes->getName(inst.getOpcode());
        if (desc.isCall() || (desc.hasUnmodeledSideEffects() && opcode!="RET64" && opcode!="ENDBR64" && !memoryString(opcode))) {preserved=0;break;}
        if (desc.isBranch() && (!decoder.analysis->evaluateBranch(inst,address+offset,size,target) ||
            target<address || target-address>=symbol.size)) {preserved=0;break;}
        auto clobber=[&](unsigned number) {
          auto reg=machineRegister(decoder.registers->getName(number));
          if (reg) preserved&=~bit(reg->index);
        };
        for (unsigned n=0;n<desc.getNumDefs() && n<inst.getNumOperands();++n)
          if (inst.getOperand(n).isReg()) clobber(inst.getOperand(n).getReg());
        for (unsigned number:desc.implicit_defs()) clobber(number);
        if (memoryString(opcode) && (inst.getFlags()&decoder.repeatPrefix)) preserved&=~bit(1);
        offset+=size;
      }
    }
    return leafMasks[address]=found?preserved:0;
  }
  Calls analyze(StringRef owner,uint64_t callee,bool useConfigured,
                bool tailCalls,uint16_t initial) {
    auto found=symbols.find(owner.str());if (found==symbols.end()) return {};
    const auto &symbol=found->second;
    std::optional<SectionLocation> start;
    for (auto section:image.sections())
      if (section.isText() && symbol.address>=section.getAddress() &&
          symbol.address-section.getAddress()<=section.getSize() &&
          symbol.size<=section.getSize()-(symbol.address-section.getAddress())) {
        start=SectionLocation{section,symbol.address-section.getAddress()};break;
      }
    if (!start) return {};
    // Register facts describe the configured caller, just as the body lifter
    // does. In particular, a replacement CALL has a real call-site state;
    // an inactive replacement neither writes registers nor supplies an edge.
    std::vector<FunctionInstruction> decoded;
    std::vector<AlternativePatch> selected;
    if (useConfigured) {
      auto configured=decodeConfiguredExtent(image,*start,symbol.size,decoder,records,features);
      if (!configured) {consumeError(configured.takeError());return {};}
      decoded=std::move(*configured);
      auto patches=selectAlternatives(records,start->section,start->offset,symbol.size,features);
      if (!patches) {consumeError(patches.takeError());return {};}
      selected=std::move(*patches);
    }
    auto address=[&](SectionLocation location) {
      for (const auto &patch:selected)
        if (location.section==patch.replacement.section && location.offset>=patch.replacement.offset &&
            location.offset-patch.replacement.offset<patch.replacementLength)
          return patch.original.section.getAddress()+patch.original.offset+
              location.offset-patch.replacement.offset;
      return location.section.getAddress()+location.offset;
    };
    std::vector<Instruction> instructions;std::map<uint64_t,unsigned> positions;
    if (useConfigured) for (const auto &item:decoded) {
      Instruction instruction{item.inst,symbol.address+item.offset,item.size,{}};
      if (item.branch) instruction.target=symbol.address+*item.branch;
      else if (item.controlTarget) instruction.target=address(*item.controlTarget);
      positions[instruction.address]=instructions.size();instructions.push_back(instruction);
    }
    else {
      auto bytes=symbolBytes(image,symbol);
      if (!bytes) {consumeError(bytes.takeError());return {};}
      for (uint64_t offset=0;offset<bytes->size();) {
        Instruction item;item.address=symbol.address+offset;
        if (!decoder.decode(bytes->drop_front(offset),item.address,item.inst,item.size) || item.size>bytes->size()-offset) return {};
        uint64_t target;
        if (decoder.analysis->evaluateBranch(item.inst,item.address,item.size,target)) item.target=target;
        positions[item.address]=instructions.size();instructions.push_back(item);offset+=item.size;
      }
    }
    if (instructions.empty()) return {};
    std::map<uint64_t,uint64_t> exceptional,jumps;
    std::map<uint64_t,std::vector<uint64_t>> alternativeEdges;
    struct Alternative {uint64_t start,end;uint16_t clobbered;};
    std::vector<Alternative> alternatives;
    std::map<uint64_t,uint16_t> alternativeClobbers;
    for (const auto &record:records) {
      if (useConfigured && record.kind==".altinstructions") continue;
      uint64_t start=address(record.original);
      if (start<symbol.address || start-symbol.address>=symbol.size) continue;
      uint64_t target=address(record.replacement);
      if (record.kind=="__ex_table" || record.kind=="__jump_table") {
        if (!positions.count(start)) return {};
        if (useConfigured && record.kind=="__ex_table" &&
            nonfaultingExceptionSite(decoded[positions.at(start)],decoder)) continue;
        if (!positions.count(target)) return {};
        (record.kind=="__ex_table"?exceptional:jumps)[start]=target;
      } else if (record.kind==".altinstructions") {
        if (!positions.count(start)) return {};
        auto data=record.replacement.section.getContents();
        if (!data) {consumeError(data.takeError());return {};}
        if (record.replacement.offset>data->size() || record.replacementLength>data->size()-record.replacement.offset) return {};
        ArrayRef<uint8_t> replacement(reinterpret_cast<const uint8_t *>(data->data()+record.replacement.offset),record.replacementLength);
        for (const auto &embedded:records) {
          uint64_t site=embedded.original.section.getAddress()+embedded.original.offset;
          if (site>=target && site-target<replacement.size()) return {};
        }
        uint16_t clobbered=0;
        for (uint64_t offset=0;offset<replacement.size();) {
          MCInst inst;uint64_t size;
          if (!decoder.decode(replacement.drop_front(offset),target+offset,inst,size) || size>replacement.size()-offset) return {};
          const auto &desc=decoder.opcodes->get(inst.getOpcode());
          StringRef opcode=decoder.opcodes->getName(inst.getOpcode());
          if (desc.isCall()) {
            uint64_t destination;
            if (!decoder.analysis->evaluateBranch(inst,target+offset,size,destination)) return {};
            if (destination==callee) return {}; // requires a separate replacement-call ABI proof
          }
          if (desc.isBranch()) {
            uint64_t destination;
            if (!decoder.analysis->evaluateBranch(inst,target+offset,size,destination)) return {};
            if (destination>=target && destination-target<replacement.size()) destination=start+destination-target;
            if (destination>=symbol.address && destination-symbol.address<symbol.size) {
              if (!positions.count(destination)) return {};
              alternativeEdges[start].push_back(destination);
            }
          }
          if (desc.isCall() || (desc.hasUnmodeledSideEffects() && !memoryString(opcode))) clobbered=UINT16_MAX;
          else {
            auto clobber=[&](unsigned number) {
              auto reg=machineRegister(decoder.registers->getName(number));
              if (reg && reg->bits>=32) clobbered|=bit(reg->index);
            };
            for (unsigned n=0;n<desc.getNumDefs() && n<inst.getNumOperands();++n)
              if (inst.getOperand(n).isReg()) clobber(inst.getOperand(n).getReg());
            for (unsigned number:desc.implicit_defs()) clobber(number);
            if (memoryString(opcode) && (inst.getFlags()&decoder.repeatPrefix)) clobbered|=bit(1);
          }
          offset+=size;
        }
        alternatives.push_back({start,start+record.originalLength,clobbered});
        alternativeClobbers[start]|=clobbered;
        if (positions.count(start+record.originalLength)) alternativeEdges[start].push_back(start+record.originalLength);
      }
    }
    std::map<unsigned,uint16_t> entries{{0,initial}};std::vector<unsigned> work{0};
    while (!work.empty()) {
      unsigned index=work.back();work.pop_back();uint16_t state=entries.at(index);
      const auto &item=instructions[index];const auto &inst=item.inst;
      const auto &desc=decoder.opcodes->get(inst.getOpcode());
      StringRef opcode=decoder.opcodes->getName(inst.getOpcode());
      if (desc.isCall()) {
        // A custom leaf may preserve an input across a caller's loop. Prove
        // that directly from all its decoded writes, not from its name or a
        // guessed SysV convention. Every other call loses all register facts.
        state&=item.target==callee?leafPreserved(callee):0;
      } else {
        uint16_t old=state;
        auto define=[&](unsigned number) {
          auto reg=machineRegister(decoder.registers->getName(number));if (!reg) return;
          if (reg->bits==32) {
            state&=~bit(reg->index);
            // These integer instructions write the entire 32-bit destination,
            // clearing its upper half even when the low result is unchanged.
            for (StringRef family:{"MOV32","MOVZX32","MOVSX32","LEA32","XOR32","AND32","OR32","ADD32","SUB32",
                                  "ADC32","SBB32","INC32","DEC32","NEG32","NOT32","IMUL32","BSWAP32"})
              if (opcode.starts_with(family)) state|=bit(reg->index);
            return;
          }
          if (reg->bits<32) return; // partial writes preserve the high half
          state&=~bit(reg->index);
          if (opcode=="MOV64rr" && inst.getNumOperands()==2) {
            auto source=machineRegister(decoder.registers->getName(inst.getOperand(1).getReg()));
            if (source && (old&bit(source->index))) state|=bit(reg->index);
          } else if ((opcode=="XOR64rr" || opcode=="SUB64rr") && inst.getNumOperands()==3 &&
              inst.getOperand(1).isReg() && inst.getOperand(2).isReg() &&
              inst.getOperand(1).getReg()==inst.getOperand(2).getReg()) state|=bit(reg->index);
          else if ((opcode=="MOV64ri" || opcode=="MOV64ri32") && inst.getNumOperands()==2 &&
              inst.getOperand(1).isImm() && uint64_t(inst.getOperand(1).getImm())<=UINT32_MAX) state|=bit(reg->index);
        };
        // A resolved internal branch changes control flow, not GP register
        // bits. MC marks some branches as having unmodeled effects; that
        // flag must not erase facts carried by their actual CFG edges.
        bool internalBranch=desc.isBranch() && !desc.isIndirectBranch() &&
            item.target && positions.count(*item.target) && !inst.getFlags();
        if (desc.hasUnmodeledSideEffects() && !memoryString(opcode) && !internalBranch) state=0;
        else {
          for (unsigned n=0;n<desc.getNumDefs() && n<inst.getNumOperands();++n)
            if (inst.getOperand(n).isReg()) define(inst.getOperand(n).getReg());
          for (unsigned reg:desc.implicit_defs()) define(reg);
          if (memoryString(opcode) && (inst.getFlags()&decoder.repeatPrefix)) state&=~bit(1);
        }
      }
      for (auto [start,end,clobbered]:alternatives)
        if (item.address>=start && item.address<end) state&=~clobbered;
      std::vector<unsigned> successors;
      if (desc.isReturn()) {} // alternatives at a return can still have edges
      else if (desc.isBranch()) {
        if (!item.target) return {}; // an unresolved jump can reach any site
        if (auto target=positions.find(*item.target);target!=positions.end()) successors.push_back(target->second);
        else if (*item.target>=symbol.address && *item.target<symbol.address+symbol.size) return {};
        if (desc.isConditionalBranch() && index+1<instructions.size()) successors.push_back(index+1);
      } else if (index+1<instructions.size()) successors.push_back(index+1);
      auto propagate=[&](unsigned next,uint16_t value) {
        auto [it,added]=entries.emplace(next,value);
        if (added) work.push_back(next);
        else if (uint16_t merged=it->second&value;merged!=it->second) {it->second=merged;work.push_back(next);}
      };
      for (unsigned next:successors) propagate(next,state);
      if (auto edge=exceptional.find(item.address);edge!=exceptional.end()) propagate(positions.at(edge->second),0);
      if (auto edge=jumps.find(item.address);edge!=jumps.end()) {
        propagate(positions.at(edge->second),entries.at(index));
        if (index+1<instructions.size()) propagate(index+1,entries.at(index));
      }
      for (uint64_t target:alternativeEdges[item.address])
        propagate(positions.at(target),entries.at(index)&~alternativeClobbers.at(item.address));
    }
    Calls result;result.valid=true;result.zeroHigh=UINT16_MAX;
    for (unsigned index=0;index<instructions.size();++index) {
      const auto &item=instructions[index];
      const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
      bool transfer=desc.isCall() || (tailCalls && desc.isBranch() &&
          item.target && !positions.count(*item.target));
      if (!entries.count(index) || !transfer || item.target!=callee) continue;
      ++result.count;result.zeroHigh&=entries.at(index);
    }
    return result;
  }
public:
  NativeCallerRegisters(const object::ObjectFile &object,const std::map<std::string,ObjectSymbol> &map,
                        const MachineFeatures *configuredFeatures=nullptr):image(object),symbols(map),features(configuredFeatures) {
    auto parsed=readLinuxSections(object);
    if (parsed) {records=std::move(*parsed);sectionsValid=true;}
    else consumeError(parsed.takeError());
  }
  // Include every native direct caller, including bodies absent from IR.
  // This index is compiler analysis, not a separate code-generation batch.
  const std::map<std::string,unsigned> &callers(uint64_t callee) {
    if (!incomingIndexed) {
      incomingIndexed=true;
      std::set<uint64_t> addresses;
      for (auto &[name,symbol]:symbols) addresses.insert(symbol.address);
      // Linked pointer storage can expose an entry without an LLVM user,
      // including pointers installed by module or file assembly.
      for (auto section:image.sections()) {
        uint64_t flags=object::ELFSectionRef(section).getFlags();
        if (!(flags&ELF::SHF_ALLOC) || (flags&ELF::SHF_EXECINSTR)) continue;
        auto contents=section.getContents();
        if (!contents) {consumeError(contents.takeError());incomingValid=false;continue;}
        for (size_t n=0;n+8<=contents->size();++n) {
          uint64_t address=support::endian::read64le(contents->data()+n);
          if (addresses.count(address)) escapingAddresses.insert(address);
        }
      }
      for (auto native:image.symbols()) {
        auto kind=native.getType();auto section=native.getSection();auto name=native.getName();
        if (!kind || !section || !name) {
          if (!kind) consumeError(kind.takeError());
          if (!section) consumeError(section.takeError());
          if (!name) consumeError(name.takeError());
          incomingValid=false;continue;
        }
        unsigned type=object::ELFSymbolRef(native).getELFType();
        if (*section==image.section_end() ||
            !(object::ELFSectionRef(**section).getFlags()&ELF::SHF_EXECINSTR) ||
            (type!=ELF::STT_FUNC && type!=ELF::STT_NOTYPE) || name->empty()) continue;
        uint64_t size=object::ELFSymbolRef(native).getSize();if (!size) continue;
        ObjectSymbol symbol{name->str(),cantFail(native.getAddress()),size};
        auto bytes=symbolBytes(image,symbol);
        if (!bytes) {consumeError(bytes.takeError());incomingValid=false;continue;}
        for (uint64_t offset=0;offset<bytes->size();) {
          MCInst inst;uint64_t size,target;
          if (!decoder.decode(bytes->drop_front(offset),symbol.address+offset,inst,size) ||
              size>bytes->size()-offset) {
            if (incomingValid) errs()<<"native caller index: undecoded executable extent "<<*name<<" at "<<offset<<"\n";
            incomingValid=false;break;
          }
          const auto &desc=decoder.opcodes->get(inst.getOpcode());
          if ((desc.isCall() || desc.isBranch()) &&
              decoder.analysis->evaluateBranch(inst,symbol.address+offset,size,target) &&
              (desc.isCall() || target<symbol.address || target-symbol.address>=symbol.size))
            ++incomingCalls[target][name->str()];
          if (!desc.isCall() && !desc.isBranch()) {
            for (unsigned n=0;n<inst.getNumOperands();++n) {
              const auto &operand=inst.getOperand(n);
              if (operand.isImm() && addresses.count(uint64_t(operand.getImm())))
                escapingAddresses.insert(uint64_t(operand.getImm()));
              if (operand.isReg() && decoder.registers->getName(operand.getReg())==StringRef("RIP") &&
                  n+3<inst.getNumOperands() && inst.getOperand(n+3).isImm()) {
                uint64_t address=symbol.address+offset+size+inst.getOperand(n+3).getImm();
                if (addresses.count(address)) escapingAddresses.insert(address);
              }
            }
          }
          offset+=size;
        }
      }
    }
    return incomingCalls[callee];
  }
  bool addressEscapes(uint64_t address) {
    callers(address);return escapingAddresses.count(address);
  }
  bool completeIncomingIndex() const {return incomingIndexed && incomingValid;}
  void incomingFacts(std::function<uint16_t(StringRef)> resolver) {incoming=std::move(resolver);}
  bool zeroHigh(StringRef owner,uint64_t callee,unsigned bank,unsigned sourceCalls,
                bool tailCalls=false) {
    if (!sectionsValid) return false;
    auto prove=[&](uint16_t initial) {
      // Also cover source CALLs removed by configured alternatives. The
      // unconfigured analysis conservatively intersects all alternative paths.
      for (bool configured:{true,false}) {
        auto key=std::make_tuple(owner.str(),callee,configured,tailCalls,initial);
        auto [it,added]=cache.try_emplace(key);
        if (added) it->second=analyze(owner,callee,configured,tailCalls,initial);
        if (it->second.valid && it->second.count>=sourceCalls &&
            (it->second.zeroHigh&bit(bank))) return true;
      }
      return false;
    };
    if (prove(0)) return true;
    uint16_t initial=incoming?incoming(owner):0;
    return initial && prove(initial);
  }
};
} // namespace asm_lifter
