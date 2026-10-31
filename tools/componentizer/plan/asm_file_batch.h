// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_file_binding.h"
#include "asm_object_assembler.h"
#include "asm_register_results.h"
#include "asm_caller_registers.h"
#include "asm_protected_call.h"
#include "asm_argument_roles.h"
#include "../indirect/runtime_constants.h"
#include "../idioms/unsigned_result_bounds.h"
#include "llvm/ADT/StringMap.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/JSON.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"

namespace asm_lifter {
struct AssemblyBatchResult {
  json::Array functions;
  unsigned nativeInlineRegisterSites=0;
  json::Object nativeInlineRegisterOwners;
  SmallVector<Function *,16> definitions;
  SmallVector<Function *,8> auxiliaries;
  SmallVector<std::string,16> reboundCallers;
};

// Memory intrinsics retain the runtime C ABI even when LTO has removed the
// original library declaration. Recover that prototype, not an implementation:
// the selected ELF body still goes through the ordinary MC translator. TLI
// supplies the target's library names; arbitrary assembly entries acquire no
// convention from this rule, and existing source declarations take precedence.
inline std::set<std::string> memoryLibcallPrototypes(Module &module,
    const std::set<std::string> &selection) {
  std::set<LibFunc> operations;
  Triple target(module.getTargetTriple());
  if (target.getArch()!=Triple::x86_64 || !target.isOSLinux() ||
      module.getDataLayout().getPointerSizeInBits()!=64) return {};
  for (auto &function:module) for (auto &instruction:instructions(function)) {
    auto *memory=dyn_cast<MemIntrinsic>(&instruction);
    if (!memory || memory->getDestAddressSpace()) continue;
    if (isa<MemSetInst>(memory)) operations.insert(LibFunc_memset);
    else if (auto *transfer=dyn_cast<MemTransferInst>(memory)) {
      if (transfer->getSourceAddressSpace()) continue;
      operations.insert(isa<MemMoveInst>(memory)?LibFunc_memmove:LibFunc_memcpy);
    }
  }
  TargetLibraryInfoImpl implementation(Triple(module.getTargetTriple()));
  TargetLibraryInfo library(implementation);
  auto &context=module.getContext();auto *pointer=PointerType::getUnqual(context);
  auto *size=module.getDataLayout().getIntPtrType(context);
  std::set<std::string> recovered;
  for (auto operation:operations) {
    StringRef name=library.getName(operation);
    if (!library.has(operation) || !selection.count(name.str()) || module.getNamedValue(name)) continue;
    Type *second=pointer;
    if (operation==LibFunc_memset) second=Type::getInt32Ty(context);
    auto *type=FunctionType::get(pointer,{pointer,second,size},false);
    auto *prototype=Function::Create(type,GlobalValue::ExternalLinkage,name,module);
    LibFunc validated;
    if (!library.getLibFunc(*prototype,validated) || validated!=operation) {
      prototype->eraseFromParent();continue;
    }
    recovered.insert(name.str());
  }
  return recovered;
}

// Parse each distinct template once. Symbolic operands are inspected while
// the MCContext still owns them; no assembly spelling selects a translation.
struct AssemblyCallIndex {
  struct Template {std::set<std::string> targets,abiTargets;bool singleCall=false,protectedCall=false;};
  StringMap<Template> templates;
  std::map<std::string,std::vector<CallInst *>> calls;
  std::set<CallInst *> singleCalls;
  std::set<CallInst *> protectedCalls;
  std::map<CallInst *,std::set<std::string>> abiCalls;
  explicit AssemblyCallIndex(Module &module,const std::set<std::string> &selection,
                             const MachineFeatures &features) {
    ObjectDecoder decoder;
    for (auto &owner:module) for (auto &block:owner) for (auto &instruction:block) {
      auto *call=dyn_cast<CallInst>(&instruction);
      auto *assembly=call?dyn_cast<InlineAsm>(call->getCalledOperand()):nullptr;
      if (!assembly || assembly->getDialect()!=InlineAsm::AD_ATT) continue;
      // Constants can select a symbol inside an operand-bearing template.
      // Cache the expanded MC input, not the spelling shared by distinct
      // constant operands. Register allocation still comes from constraints.
      std::string text;if (!directionAssembly(*call,*assembly,text)) continue;
      auto [it,inserted]=templates.try_emplace(text);
      auto &item=it->second;
      if (inserted) {
        SmallVector<MCInst> instructions;
        std::unique_ptr<MCRegisterInfo> registers;
        std::unique_ptr<MCInstrInfo> opcodes;
        auto inspect=[&](const MCInst &inst,const MCInstrInfo &info,const MCRegisterInfo &,
                         MCContext &,const MCSubtargetInfo &,const Target &) {
          if (!info.get(inst.getOpcode()).isCall() || inst.getNumOperands()!=1 || !inst.getOperand(0).isExpr()) return;
          if (auto *target=dyn_cast<MCSymbolRefExpr>(inst.getOperand(0).getExpr()))
            if (selection.count(target->getSymbol().getName().str()))
              item.targets.insert(target->getSymbol().getName().str());
        };
        parse(text,instructions,registers,opcodes,inspect,true);
        if (!item.targets.empty()) {
          auto assembled=assembleTemplate(text);
          if (!assembled) {consumeError(assembled.takeError());continue;}
          auto &object=*assembled->getBinary();
          auto records=readLinuxSections(object);
          if (!records) {consumeError(records.takeError());continue;}
          bool ancillary=false,onlyAlternatives=true;
          for (auto section:object.sections())
            if (section.getSize() && cantFail(section.getName())!=".text" &&
                (object::ELFSectionRef(section).getFlags()&ELF::SHF_ALLOC)) {
              ancillary=true;
              StringRef name=cantFail(section.getName());
              onlyAlternatives&=name==".altinstructions" || name==".altinstr_replacement";
            }
          std::string configuredTarget;
          for (auto section:object.sections()) {
            if (!section.isText() || cantFail(section.getName())!=".text" || !section.getSize()) continue;
            auto discover=[&](Expected<std::vector<FunctionInstruction>> decoded,bool configured) {
              if (!decoded) {consumeError(decoded.takeError());return;}
              std::string target;bool pure=true;uint64_t callOffset=0,callEnd=0;
              for (const auto &instruction:*decoded) {
                StringRef opcode=decoder.opcodes->getName(instruction.inst.getOpcode());
                if ((opcode=="NOOP" || opcode=="NOOPL" || opcode=="NOOPW") && !instruction.hasRelocation) continue;
                if (opcode!="CALL64pcrel32" || instruction.inst.getFlags() || !target.empty() ||
                    instruction.branch || !selection.count(instruction.externalFunction)) {pure=false;break;}
                target=instruction.externalFunction;
                callOffset=instruction.offset;callEnd=instruction.offset+instruction.size;
              }
              // ABI discovery may observe a configured CALL protected by the
              // register-preserving UA handler. Its fixup must skip only the
              // padding after that CALL. No caller is rebound across metadata;
              // the normal lifter still owns its effects and recovery.
              for (const auto &record:*records) {
                if (record.kind==".altinstructions") continue;
                pure&=record.kind=="__ex_table" && record.data==3 &&
                    record.original.section==section && record.original.offset==callOffset &&
                    record.replacement.section==section && record.replacement.offset>=callEnd &&
                    record.replacement.offset<=section.getSize();
              }
              if (pure && !target.empty()) {
                if (configured) configuredTarget=target;
                if (configured && llvm::count_if(*records,[](const auto &record) {
                      return record.kind=="__ex_table";
                    })==1) item.protectedCall=true;
                item.abiTargets.insert(std::move(target));
              }
            };
            // A replaced CALL still establishes its assembly entry's ABI.
            // It supplies no permission to execute inactive bytes or to drop
            // the alternative at its caller. Also inspect configured CALLs
            // introduced by replacement of an original non-CALL instruction.
            discover(decodeFunctionRange(object,{section,0},section.getSize(),0,
                {section,0},section.getSize(),decoder),false);
            discover(decodeConfiguredExtent(object,{section,0},section.getSize(),decoder,*records,&features),true);
          }
          // A configured lone CALL plus NOP padding can bind directly when
          // the only metadata is fixed machine-feature alternatives. Keep
          // exception recovery, jump labels and every other allocated section
          // for the ordinary lifter. One named target prevents two bindings
          // from trying to replace the same source site.
          bool fixedAlternativeCall=onlyAlternatives && item.targets.size()==1 &&
              !configuredTarget.empty() && configuredTarget==*item.targets.begin() &&
              llvm::all_of(*records,[](const auto &record) {return record.kind==".altinstructions";});
          item.singleCall=fixedAlternativeCall || (!item.abiTargets.empty() && records->empty() && !ancillary &&
              instructions.size()==1 &&
              opcodes->getName(instructions.front().getOpcode())=="CALL64pcrel32");
        }
      }
      for (auto &name:item.targets) calls[name].push_back(call);
      if (!item.abiTargets.empty()) abiCalls[call]=item.abiTargets;
      if (item.singleCall) singleCalls.insert(call);
      if (item.protectedCall) protectedCalls.insert(call);
    }
  }
};

// A configured alternative can replace a pure assembly CALL with ordinary
// instructions that consume the same physical input registers. Keep the
// native caller's proved high halves on that source site, independently of
// whether the named assembly body itself can be lifted or rebound.
inline unsigned bindNativeInlineRegisters(AssemblyCallIndex &index,
    NativeCallerRegisters &facts,const std::map<std::string,ObjectSymbol> &symbols,
    json::Object &owners) {
  unsigned sites=0;
  for (auto &[call,targets]:index.abiCalls) {
    if (targets.size()!=1) continue;
    const auto &name=*targets.begin();auto target=symbols.find(name);
    FunctionRegisterABI abi;
    if (target==symbols.end() || !inlineABI(*call,abi)) continue;
    unsigned sourceCalls=0;
    for (auto *other:index.calls[name])
      sourceCalls+=other->getFunction()==call->getFunction();
    SmallVector<Metadata *> banks;
    std::set<unsigned> seen;
    for (unsigned argument=0;argument<call->arg_size();++argument) {
      if (!call->getArgOperand(argument)->getType()->isIntegerTy(32)) continue;
      auto reg=machineRegister(abi.inputs[argument]);
      if (!reg || reg->shift || !seen.insert(reg->index).second) continue;
      if (facts.zeroHigh(call->getFunction()->getName(),target->second.address,
                         reg->index,sourceCalls))
        banks.push_back(ConstantAsMetadata::get(ConstantInt::get(
            Type::getInt32Ty(call->getContext()),reg->index)));
    }
    call->setMetadata("ebpfos.asm.zero-high-banks",banks.empty()?nullptr:
        MDNode::get(call->getContext(),banks));
    sites+=!banks.empty();
    if (!banks.empty()) {
      auto owner=call->getFunction()->getName();
      owners[owner]=owners.getInteger(owner).value_or(0)+1;
    }
  }
  return sites;
}

// A C wrapper can tail-forward a narrow argument without defining its high
// half. Derive its entry state from every actual native direct caller. Source
// address escapes retain unknown state; discarded addressability markers do
// not create runtime calls in the linked image. Cycles start with no facts.
class NativeCEntryRegisters {
  Module &module;
  NativeCallerRegisters &facts;
  const std::map<std::string,ObjectSymbol> &symbols;
  std::map<std::string,uint16_t> cache;
  std::set<std::string> active;
  bool discardedAddressability=true;
public:
  NativeCEntryRegisters(Module &module,NativeCallerRegisters &facts,
      const object::ObjectFile &image,const std::map<std::string,ObjectSymbol> &symbols):
      module(module),facts(facts),symbols(symbols) {
    for (auto section:image.sections()) {
      auto name=section.getName();
      if (!name) {consumeError(name.takeError());discardedAddressability=false;continue;}
      if (*name==".discard.addressable" && section.getSize()) discardedAddressability=false;
    }
  }
  bool callableOnly(Function &function) const {
    for (auto *user:function.users()) {
      if (auto *call=dyn_cast<CallBase>(user)) {
        if (call->getCalledOperand()==&function &&
            call->getFunctionType()==function.getFunctionType() &&
            call->getCallingConv()==CallingConv::C) continue;
      }
      if (auto *global=dyn_cast<GlobalVariable>(user))
        if (discardedAddressability && global->hasSection() &&
            global->getSection()==".discard.addressable") continue;
      return false;
    }
    auto target=symbols.find(function.getName().str());
    return target!=symbols.end() && !facts.addressEscapes(target->second.address);
  }
  uint16_t incoming(StringRef name) {
    auto known=cache.find(name.str());if (known!=cache.end()) return known->second;
    if (!active.insert(name.str()).second) return 0;
    uint16_t mask=0;
    auto *function=module.getFunction(name);auto target=symbols.find(name.str());
    FunctionRegisterABI abi;
    if (function && target!=symbols.end() && cABI(*function,abi) && callableOnly(*function)) {
      auto callers=facts.callers(target->second.address);
      if (facts.completeIncomingIndex() && !callers.empty()) for (auto &arg:function->args()) {
        if (!arg.getType()->isIntegerTy() || arg.getType()->getIntegerBitWidth()>64) continue;
        auto reg=machineRegister(abi.inputs[arg.getArgNo()]);if (!reg || reg->shift) continue;
        bool zero=true;
        for (auto &[owner,count]:callers)
          if (!facts.zeroHigh(owner,target->second.address,reg->index,count,true)) {zero=false;break;}
        if (zero) mask|=uint16_t(1)<<reg->index;
      }
    }
    active.erase(name.str());return cache[name.str()]=mask;
  }
};

// An original entry tail jump forwards the declared C argument registers
// unchanged, even when configured alternatives remove that jump. Inspect
// original object bytes only for ABI discovery; body translation still uses
// the configured sections. Any instruction changing state stops this rule.
inline std::string entryTailTarget(const object::ObjectFile &object,
    SectionLocation start,uint64_t length,ObjectDecoder &decoder) {
  if (!length) return {};
  auto stream=decodeFunctionRange(object,start,length,0,start,length,decoder);
  if (!stream) {consumeError(stream.takeError());return {};}
  for (const auto &item:*stream) {
    StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
    if (item.inst.getFlags()) return {};
    if ((opcode=="ENDBR64" || opcode=="NOOP" || opcode=="NOOPL" || opcode=="NOOPW") &&
        !item.hasRelocation) continue;
    if ((opcode=="JMP_1" || opcode=="JMP_4") && !item.branch &&
        item.externalFunctionDefined) return item.externalFunction;
    return {};
  }
  return {};
}
inline std::string entryTailTarget(const object::ObjectFile &object,
    object::SymbolRef symbol,ObjectDecoder &decoder) {
  auto section=symbol.getSection();
  if (!section) {consumeError(section.takeError());return {};}
  if (*section==object.section_end()) return {};
  return entryTailTarget(object,{**section,cantFail(symbol.getAddress())-(**section).getAddress()},
      object::ELFSymbolRef(symbol).getSize(),decoder);
}

// Operates on WK's original module in memory, before per-function extraction.
// Successful fixed-register calls are rebound here, where their original
// pointer operands and globals still have the correct LLVM identity.
inline Expected<AssemblyBatchResult> liftAssemblyBatch(
    Module &module,const json::Array &catalog,const MachineFeatures &features,
    const object::ObjectFile *image=nullptr,const std::map<std::string,ObjectSymbol> *nativeSymbols=nullptr) {
  runtime_constants::lower(module);
  std::vector<const json::Object *> rows;
  std::set<std::string> selection;
  for (auto &value:catalog) {
    auto *row=value.getAsObject();
    if (!row) return createStringError(inconvertibleErrorCode(),"assembly catalog row is not an object");
    auto name=row->getString("function");auto size=row->getInteger("size");
    if (!name || !size || *size<=0 || name->starts_with("__SCT__") || row->getString("ir_alias_source")) continue;
    if (!selection.insert(name->str()).second)
      return createStringError(inconvertibleErrorCode(),"duplicate assembly catalog function");
    rows.push_back(row);
  }
  std::stable_sort(rows.begin(),rows.end(),[](auto *a,auto *b) {
    return a->getInteger("closures_blocked").value_or(0)>b->getInteger("closures_blocked").value_or(0);
  });
  auto memoryPrototypes=memoryLibcallPrototypes(module,selection);
  AssemblyCallIndex index(module,selection,features);
  auto directionSummaries=image && nativeSymbols?
      nativeDirectionSummaries(module,selection,*image,*nativeSymbols,features):std::set<std::string>{};
  SourceDirectionFlags directions(directionSummaries,&features);
  struct Binding {
    Function *function=nullptr;FunctionRegisterABI abi;
    DISubroutineType *prototype=nullptr;
    std::vector<CallInst *> calls;std::string failure;
    std::set<CallInst *> clearCallers;
    std::map<CallInst *,std::set<unsigned>> cZeroHigh;
    std::map<std::string,std::pair<FunctionRegisterABI,std::vector<CallInst *>>> cContexts;
    unsigned unresolved=0;bool created=false,nativeEntry=false;
  };
  std::map<std::string,Binding> bindings;
  SmallVector<StringRef> metadataKinds;module.getContext().getMDKindNames(metadataKinds);
  unsigned nativeEntryKind=~0U;
  for (unsigned kind=0;kind<metadataKinds.size();++kind)
    if (metadataKinds[kind]=="ebpfos.native.entry") nativeEntryKind=kind;
  // Establish all prototypes before emitting anything, including callees
  // referenced by another assembly function. Never guess a missing ABI.
  for (auto *row:rows) {
    std::string name=row->getString("function")->str();
    auto &binding=bindings[name];binding.function=module.getFunction(name);
    if (binding.function && binding.function->getSubprogram())
      binding.prototype=binding.function->getSubprogram()->getType();
    if (binding.function && !binding.function->isDeclaration()) continue;
    // NativeSet has already checked this declaration against the selected
    // image. Lifting its machine body would recreate a definition in .ksyms
    // and invalidate the declaration-only native inventory.
    if (binding.function && binding.function->getSection()==".ksyms" &&
        nativeEntryKind!=~0U) {
      auto *entry=binding.function->getMetadata(nativeEntryKind);
      auto *symbol=entry && entry->getNumOperands()==4 ?
          dyn_cast<MDString>(entry->getOperand(1)) : nullptr;
      if (symbol && symbol->getString()==binding.function->getName()) {
        binding.nativeEntry=true;continue;
      }
    }
    if (binding.function && !cABI(*binding.function,binding.abi)) binding.failure="unsupported declared ABI";
    for (auto *call:index.calls[name]) {
      FunctionRegisterABI observed;
      auto eligible=index.abiCalls.find(call);
      if (eligible==index.abiCalls.end() || !eligible->second.count(name) || !inlineABI(*call,observed)) {++binding.unresolved;continue;}
      observed.directionFlagClear=directions.clearBefore(*call);
      auto *assembly=cast<InlineAsm>(call->getCalledOperand());
      if (!binding.function) {
        if (module.getNamedValue(name)) {binding.failure="name already bound to a non-function";continue;}
        binding.abi=observed;binding.abi.directionFlagClear=false;
        binding.function=Function::Create(assembly->getFunctionType(),GlobalValue::ExternalLinkage,name,module);
        binding.function->addFnAttr("ebpfos.asm.register-abi");binding.created=true;
      }
      if (binding.function->getFunctionType()!=assembly->getFunctionType() ||
          binding.abi.inputs!=observed.inputs || binding.abi.outputs!=observed.outputs) {
        ++binding.unresolved;
        if (binding.created) binding.failure="incompatible single-call register ABIs";
        continue;
      }
      if (!binding.created) binding.abi.directionFlagClear&=observed.directionFlagClear;
      if (observed.directionFlagClear) binding.clearCallers.insert(call);
      if (index.singleCalls.count(call) || (index.protectedCalls.count(call) &&
          koperation_data::descriptorId(module,"fault_call"))) {
        binding.calls.push_back(call);
      }
      else ++binding.unresolved;
    }
    if (!binding.function && binding.failure.empty()) binding.failure="no observed caller ABI";
  }
  unsigned nativeInlineRegisterSites=0;
  json::Object nativeInlineRegisterOwners;
  if (image && nativeSymbols) {
    NativeCallerRegisters facts(*image,*nativeSymbols,&features);
    NativeCEntryRegisters incoming(module,facts,*image,*nativeSymbols);
    facts.incomingFacts([&](StringRef name) {return incoming.incoming(name);});
    nativeInlineRegisterSites=bindNativeInlineRegisters(index,facts,*nativeSymbols,nativeInlineRegisterOwners);
    for (auto &[name,binding]:bindings) {
      if (!binding.function || !binding.function->isDeclaration() || binding.nativeEntry || !binding.failure.empty()) continue;
      auto target=nativeSymbols->find(name);if (target==nativeSymbols->end()) continue;
      std::map<std::string,unsigned> owners;
      bool compatible=true;
      if (!binding.created) {
        // A C ABI does not define the high half of an i32 argument. A
        // particular native caller can still establish it. Preserve that
        // context independently of unknown exported or indirect callers;
        // only these direct source calls may use the resulting MC variant.
        std::map<std::string,std::vector<CallInst *>> cCallers;
        for (auto *user:binding.function->users())
          if (auto *call=dyn_cast<CallInst>(user);call &&
              call->getCalledOperand()==binding.function &&
              call->getFunctionType()==binding.function->getFunctionType() &&
              call->getCallingConv()==CallingConv::C)
            cCallers[call->getFunction()->getName().str()].push_back(call);
        for (auto &[owner,calls]:cCallers) {
          std::set<unsigned> zeroHigh;
          for (auto &argument:binding.function->args()) {
            if (!argument.getType()->isIntegerTy(32)) continue;
            auto reg=machineRegister(binding.abi.inputs[argument.getArgNo()]);
            if (reg && !reg->shift && facts.zeroHigh(owner,target->second.address,
                reg->index,calls.size(),true)) zeroHigh.insert(argument.getArgNo());
          }
          if (!zeroHigh.empty()) {
            for (auto *call:calls) binding.cZeroHigh[call]=zeroHigh;
          }
        }

        compatible=incoming.callableOnly(*binding.function);
        owners=facts.callers(target->second.address);
        compatible&=facts.completeIncomingIndex();
      }
      for (auto *call:index.calls[name]) {
        FunctionRegisterABI observed;
        auto eligible=index.abiCalls.find(call);
        compatible&=eligible!=index.abiCalls.end() && eligible->second.count(name) && inlineABI(*call,observed) &&
            call->getFunctionType()==binding.function->getFunctionType() && observed.inputs==binding.abi.inputs;
        if (binding.created) ++owners[call->getFunction()->getName().str()];
        else compatible&=owners.count(call->getFunction()->getName().str());
      }
      if (!compatible || owners.empty()) continue;
      for (auto &argument:binding.function->args()) {
        if (!argument.getType()->isIntegerTy(32)) continue;
        auto reg=machineRegister(binding.abi.inputs[argument.getArgNo()]);if (!reg || reg->shift) continue;
        bool zero=true;
        for (auto &[owner,count]:owners) zero&=facts.zeroHigh(owner,target->second.address,reg->index,count,!binding.created);
        if (zero) binding.abi.zeroHighInputs.insert(argument.getArgNo());
      }
    }
  }
  // Keep source argument ranges local to direct calls. Exported and indirect
  // entries still use the unconstrained body; grouping never joins facts from
  // a caller that does not establish them. Native upper-register facts are a
  // separate requirement, not a consequence of a narrow C argument type.
  FunctionAnalysisManager callerAnalyses;PassBuilder callerPasses;
  callerPasses.registerFunctionAnalyses(callerAnalyses);
  for (auto &[name,binding]:bindings) {
    if (!binding.function || !binding.function->isDeclaration() ||
        binding.created || binding.nativeEntry || !binding.failure.empty()) continue;
    for (auto *user:binding.function->users()) {
      auto *call=dyn_cast<CallInst>(user);
      if (!call || call->getCalledOperand()!=binding.function ||
          call->getFunctionType()!=binding.function->getFunctionType() ||
          call->getCallingConv()!=CallingConv::C) continue;
      FunctionRegisterABI context=binding.abi;
      if (auto found=binding.cZeroHigh.find(call);found!=binding.cZeroHigh.end())
        context.zeroHighInputs.insert(found->second.begin(),found->second.end());
      auto &ranges=callerAnalyses.getResult<LazyValueAnalysis>(*call->getFunction());
      for (unsigned i=0;i<call->arg_size();++i) {
        auto *value=call->getArgOperand(i);
        if (!value->getType()->isIntegerTy()) continue;
        auto range=ranges.getConstantRange(value,call,false);
        if (!range.isEmptySet() && !range.isFullSet()) context.inputRanges.emplace(i,range);
      }
      if (context.zeroHighInputs.empty() && context.inputRanges.empty()) continue;
      std::string key="zh";
      for (unsigned input:context.zeroHighInputs) key+="_"+std::to_string(input);
      for (const auto &[input,range]:context.inputRanges) {
        key+="_ar_"+std::to_string(input)+"_"+std::to_string(range.getBitWidth());
        for (const auto &bound:{range.getLower(),range.getUpper()}) {
          SmallString<32> text;bound.toString(text,16,false);
          key+="_"+text.str().str();
        }
      }
      auto [found,inserted]=binding.cContexts.try_emplace(key,context,std::vector<CallInst *>{});
      found->second.second.push_back(call);
    }
  }
  ObjectDecoder decoder;
  decoder.bindRuntimeCapture=[&](StringRef group,unsigned bits,uint64_t initial) {
    return runtime_capture::bind(module,group,bits,initial)!=nullptr;
  };
  std::map<std::string,std::pair<SectionLocation,uint64_t>> linkedExtents;
  std::map<uint64_t,std::set<std::string>> linkedEntries;
  if (image && nativeSymbols) {
    for (const auto &[name,extent]:*nativeSymbols) {
      if ((!selection.count(name) && !module.getFunction(name)) || !extent.size) continue;
      for (auto section:image->sections()) {
        if (!(object::ELFSectionRef(section).getFlags()&ELF::SHF_EXECINSTR) ||
            extent.address<section.getAddress()) continue;
        uint64_t offset=extent.address-section.getAddress();
        if (offset>=section.getSize() || extent.size>section.getSize()-offset) continue;
        linkedExtents.emplace(name,std::make_pair(SectionLocation{section,offset},extent.size));
        linkedEntries[extent.address].insert(name);break;
      }
    }
    decoder.linkedEntry=[&](const object::ObjectFile &object,object::SectionRef section,uint64_t offset) {
      if (&object!=image) return std::string{};
      auto entry=linkedEntries.find(section.getAddress()+offset);
      // Ambiguous address aliases need their own compatible ABI binding.
      return entry!=linkedEntries.end() && entry->second.size()==1?*entry->second.begin():std::string{};
    };
  }
  std::map<std::string,object::OwningBinary<object::ObjectFile>> objects;
  std::optional<object::OwningBinary<object::ObjectFile>> moduleObject;
  bool assembledModule=false;
  std::string moduleFailure;
  std::set<const object::ObjectFile *> indexedOriginalTails;
  AssemblyBatchResult result;
  result.nativeInlineRegisterSites=nativeInlineRegisterSites;
  result.nativeInlineRegisterOwners=std::move(nativeInlineRegisterOwners);
  std::set<std::string> reboundOwners;
  std::unique_ptr<AsmArgumentRoleSpecializer> argumentRoles;
  std::map<std::string,size_t> reportSlots;
  auto record=[&](const std::string &name,json::Object outcome) {
    auto [it,inserted]=reportSlots.emplace(name,result.functions.size());
    if (inserted) result.functions.push_back(std::move(outcome));
    else result.functions[it->second]=std::move(outcome);
  };
  bool changedBindings;
  do {
  changedBindings=false;
  std::vector<const json::Object *> deferred;
  for (auto *row:rows) {
    std::string name=row->getString("function")->str();auto &binding=bindings[name];
    json::Object outcome{{"function",name},{"closures_blocked",row->getInteger("closures_blocked").value_or(0)},
      {"size",*row->getInteger("size")},{"lifted",false},
      {"unresolved_inline_call_sites",binding.unresolved},{"rebound_single_call_sites",0}};
    if (!binding.abi.zeroHighInputs.empty()) {
      json::Array inputs;for (unsigned input:binding.abi.zeroHighInputs) inputs.push_back(input);
      outcome["native_caller_zero_high_inputs"]=std::move(inputs);
    }
    if (binding.function && !binding.function->isDeclaration()) {
      outcome["status"]="existing IR body";record(name,std::move(outcome));continue;
    }
    if (binding.nativeEntry) {
      outcome["status"]="declared native entry";record(name,std::move(outcome));continue;
    }
    // Weak .set aliases are C definitions, not independent machine bodies.
    // Preserve their target and prototype obligation for the normal linker.
    if (auto target=row->getString("module_asm_alias_target")) {
      outcome["alias_target"]=target->str();
      outcome["status"]="assembly alias";
      auto *definition=module.getFunction(*target);
      outcome["target_has_ir_body"]=definition && !definition->isDeclaration();
      outcome["failure"]="alias requires prototype-compatible linking to existing IR body";
      record(name,std::move(outcome));continue;
    }
    const object::ObjectFile *object=nullptr;
    std::optional<object::SymbolRef> symbol;
    std::string path,decodeFailure;
    bool missingObject=false;
    if (auto *sources=row->getArray("source_candidates")) for (auto &value:*sources) {
      auto *source=value.getAsObject();
      if (source && source->getBoolean("nonrelocated_bytes_match").value_or(false)) {
        auto candidate=source->getString("object");if (candidate) {path=candidate->str();break;}
      }
    }
    if (!path.empty()) {
      outcome["object"]=path;
      auto found=objects.find(path);
      if (found==objects.end()) {
        auto input=object::ObjectFile::createObjectFile(path);
        if (!input) {
          auto error=input.takeError();
          handleAllErrors(std::move(error),[&](const ErrorInfoBase &info) {
            missingObject=info.convertToErrorCode()==std::errc::no_such_file_or_directory;
            decodeFailure=info.message();
          });
        }
        else found=objects.emplace(path,std::move(*input)).first;
      }
      if (decodeFailure.empty()) {
        object=found->second.getBinary();
        for (auto candidate:object->symbols())
          if (cantFail(candidate.getName())==name && cantFail(candidate.getType())==object::SymbolRef::ST_Function) {
            symbol=candidate;break;
          }
        if (!symbol) decodeFailure="function missing from matched assembled object";
      }
    } else {object=image;outcome["object"]="linked image extent";}
    // Census-time objects for module assembly can be temporary. The original
    // source is still part of this LLVM module: assemble it with MC rather
    // than requiring that old file or discarding its metadata sections.
    if (missingObject && !module.getModuleInlineAsm().empty()) {
      if (!assembledModule) {
        assembledModule=true;
        auto assembled=assembleTemplate(module.getModuleInlineAsm());
        if (assembled) moduleObject.emplace(std::move(*assembled));
        else moduleFailure=toString(assembled.takeError());
      }
      if (!moduleFailure.empty()) outcome["module_assembly_failure"]=moduleFailure;
      if (moduleObject) for (auto candidate:moduleObject->getBinary()->symbols())
        if (cantFail(candidate.getName())==name &&
            cantFail(candidate.getType())==object::SymbolRef::ST_Function) {
          object=moduleObject->getBinary();symbol=candidate;decodeFailure.clear();
          outcome["object"]="LLVM module assembly";
          outcome["missing_source_object"]=path;
          break;
        }
    }
    // A census can outlive its temporary relocatable objects. The linked
    // image is still the assembled source, including alternatives and
    // exception/jump tables. Decode the recorded extent through the same
    // section-aware path as unattributed bodies; a missing file is neither
    // an unavailable instruction nor permission to fabricate a replacement.
    if (missingObject && !symbol && image) {
      object=image;decodeFailure.clear();
      outcome["object"]="linked image extent";
      outcome["missing_source_object"]=path;
    }
    if (object && (symbol || (object==image && nativeSymbols)) && indexedOriginalTails.insert(object).second) {
      // Collect every source prototype before creating any declaration: two
      // entry jumps with different C signatures cannot choose an ABI by row
      // order. Propagation through unchanged entry jumps is a finite worklist.
      std::map<std::string,std::string> edges;
      std::map<std::string,std::set<Function *>> prototypes;
      auto observe=[&](const std::string &source,std::string target) {
        if (target.empty()) return;
        edges[source]=target;
        if (auto *known=module.getFunction(source)) {
          FunctionRegisterABI standard;
          if (cABI(*known,standard)) prototypes[source].insert(known);
        }
      };
      if (object==image && nativeSymbols) {
        // Only the assembly catalog needs entry-jump prototype discovery;
        // this is not another whole-image instruction scan.
        for (const auto &source:selection) {
          auto extent=linkedExtents.find(source);
          if (extent!=linkedExtents.end())
            observe(source,entryTailTarget(*object,extent->second.first,extent->second.second,decoder));
        }
      } else for (auto candidate:object->symbols()) {
        if (cantFail(candidate.getType())!=object::SymbolRef::ST_Function) continue;
        observe(cantFail(candidate.getName()).str(),entryTailTarget(*object,candidate,decoder));
      }
      bool changed;
      do {
        changed=false;
        for (auto &[source,target]:edges) for (auto *prototype:prototypes[source])
          changed|=prototypes[target].insert(prototype).second;
      } while (changed);
      for (auto &[target,observed]:prototypes) {
        if (!selection.count(target) || observed.empty() || module.getNamedValue(target)) continue;
        // Equal register signatures may carry distinct debug qualifiers.
        // Choose reproducibly, never by allocator addresses or catalog order.
        auto *prototype=*std::min_element(observed.begin(),observed.end(),[](Function *a,Function *b) {
          return a->getName()<b->getName();
        });
        auto &callee=bindings.at(target);
        if (llvm::any_of(observed,[&](Function *other) {
              return other->getFunctionType()!=prototype->getFunctionType();
            })) {callee.failure="original entry tail jumps have incompatible observed prototypes";continue;}
        Function::Create(prototype->getFunctionType(),GlobalValue::ExternalLinkage,target,module);
        if (prototype->getSubprogram()) callee.prototype=prototype->getSubprogram()->getType();
        else if (auto known=bindings.find(prototype->getName().str());known!=bindings.end())
          callee.prototype=known->second.prototype;
        changedBindings=true;
      }
    }
    if (!binding.function && binding.failure=="no observed caller ABI") {
      // A preceding lifted tail transfer can have established this ordinary
      // prototype. Its body remains a separate compilation obligation.
      if (auto *callee=module.getFunction(name)) {
        FunctionRegisterABI observed;
        if (cABI(*callee,observed)) {
          binding.function=callee;binding.abi=std::move(observed);binding.failure.clear();
          changedBindings=true;
          outcome["abi_source"]="prototype established by assembly tail transfer";
        }
      }
    }
    if (!binding.function && symbol && binding.failure=="no observed caller ABI") {
      // ELF aliases have the same entry, extent and register behavior. Reuse
      // an observed prototype only when every available prototype agrees;
      // neither a symbol spelling nor a nearby function establishes an ABI.
      Function *prototype=nullptr;FunctionRegisterABI prototypeABI;bool conflict=false;
      auto section=cantFail(symbol->getSection());
      for (auto candidate:object->symbols()) {
        if (cantFail(candidate.getType())!=object::SymbolRef::ST_Function ||
            cantFail(candidate.getAddress())!=cantFail(symbol->getAddress()) ||
            object::ELFSymbolRef(candidate).getSize()!=object::ELFSymbolRef(*symbol).getSize()) continue;
        auto candidateSection=candidate.getSection();
        if (!candidateSection) {consumeError(candidateSection.takeError());continue;}
        if (*candidateSection!=section) continue;
        StringRef candidateName=cantFail(candidate.getName());
        auto *known=module.getFunction(candidateName);
        FunctionRegisterABI observed;
        if (!known) continue;
        auto found=bindings.find(candidateName.str());
        if (found!=bindings.end() && found->second.function==known && found->second.failure.empty())
          observed=found->second.abi;
        else if (!cABI(*known,observed)) continue;
        if (prototype && (prototype->getFunctionType()!=known->getFunctionType() ||
            prototypeABI.inputs!=observed.inputs || prototypeABI.outputs!=observed.outputs)) conflict=true;
        else {
          if (prototype) observed.directionFlagClear&=prototypeABI.directionFlagClear;
          prototype=known;prototypeABI=std::move(observed);
        }
      }
      if (conflict) binding.failure="ELF extent has incompatible observed prototypes";
      else if (prototype && !module.getNamedValue(name)) {
        binding.function=Function::Create(prototype->getFunctionType(),GlobalValue::ExternalLinkage,name,module);
        if (prototype->hasFnAttribute("ebpfos.asm.register-abi"))
          binding.function->addFnAttr("ebpfos.asm.register-abi");
        binding.abi=std::move(prototypeABI);binding.created=true;binding.failure.clear();
        if (prototype->getSubprogram()) binding.prototype=prototype->getSubprogram()->getType();
        changedBindings=true;
        outcome["abi_source"]=json::Object{{"kind","same ELF entry and extent"},{"function",prototype->getName().str()}};
      }
    }
    std::vector<FunctionInstruction> instructions;
    InstructionRefusal refusal;
    if (decodeFailure.empty() && object) {
      Expected<std::vector<FunctionInstruction>> decoded=createStringError(inconvertibleErrorCode(),"image extent not in a code section");
      if (symbol) {
        consumeError(decoded.takeError());decoded=decodeObjectFunction(*object,*symbol,decoder,&features,&refusal);
      } else {
        uint64_t address=0;auto text=row->getString("address");
        if (text && !text->getAsInteger(16,address)) for (auto section:object->sections()) {
          if (!section.isText() || address<section.getAddress() || address-section.getAddress()>=section.getSize()) continue;
          consumeError(decoded.takeError());
          decoded=decodeObjectExtent(*object,{section,address-section.getAddress()},*row->getInteger("size"),decoder,&features,true,&refusal);break;
        }
      }
      if (!decoded) decodeFailure=toString(decoded.takeError());else instructions=std::move(*decoded);
    } else if (decodeFailure.empty()) decodeFailure="linked image extent requires original image bytes";
    json::Object opcodes;
    for (auto &item:instructions) {
      StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
      opcodes[opcode]=opcodes.getInteger(opcode).value_or(0)+1;
    }
    outcome["opcodes"]=std::move(opcodes);
    outcome["decoded_instructions"]=int64_t(instructions.size());
    outcome["decode_failure"]=decodeFailure;
    outcome["abi_failure"]=binding.failure;
    if (memoryPrototypes.count(name)) outcome["abi_source"]="LLVM memory intrinsic runtime C ABI";
    std::string failure=decodeFailure.empty()?binding.failure:decodeFailure;
    bool success=false;unsigned reboundCalls=0;
    if (failure.empty()) {
      // Protected native CALLs use the normal compiled-function ABI. Prove
      // its DF=0 entry/return contract at each eligible source call, rather
      // than exporting an unknown or set architectural DF across that CALL.
      if (binding.created && llvm::any_of(binding.calls,[&](CallInst *call) {
            return index.protectedCalls.count(call);
          })) {
        binding.abi.directionFlagClear=true;
        binding.function->addFnAttr("ebpfos.asm.requires-clear-df");
        llvm::erase_if(binding.calls,[&](CallInst *call) {
          if (binding.clearCallers.count(call)) return false;
          ++binding.unresolved;return true;
        });
        outcome["direction_flag_clear_on_entry"]=true;
      }
      auto *declarationDebug=binding.function->getSubprogram();binding.function->setSubprogram(nullptr);
      FunctionEmitter emitter(*binding.function,decoder,*object);
      success=emitter.emit(instructions,binding.abi,failure,&refusal);
      // A register convention need not impose DF=0 on all callers. First
      // translate without it. If the body needs the C DF precondition, retry
      // under the fact proved at specific source sites and bind only those
      // sites. Unproved callers keep their original unavailable assembly.
      if (!success && binding.created && !binding.abi.directionFlagClear && !binding.clearCallers.empty()) {
        binding.abi.directionFlagClear=true;
        failure.clear();
        FunctionEmitter conditioned(*binding.function,decoder,*object);
        success=conditioned.emit(instructions,binding.abi,failure,&refusal);
        if (success) {
          binding.function->addFnAttr("ebpfos.asm.requires-clear-df");
          auto end=std::remove_if(binding.calls.begin(),binding.calls.end(),[&](CallInst *call) {
            if (binding.clearCallers.count(call)) return false;
            ++binding.unresolved;return true;
          });
          binding.calls.erase(end,binding.calls.end());
          outcome["unresolved_inline_call_sites"]=binding.unresolved;
        }
      }
      if (!success) binding.function->setSubprogram(declarationDebug);
      else {
        // This contract belongs to the translated definition, not a caller
        // name list. Extraction copies it onto the real callee declaration
        // when its hidden source C prototype is no longer in the unit.
        if (directionSummaries.count(name))
          binding.function->addFnAttr("ebpfos.asm.df-preserves-if-clear");
        if (llvm::none_of(instructions,[&](const auto &item) {
              StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
              return decoder.opcodes->get(item.inst.getOpcode()).isCall() ||
                  opcode.starts_with("POPF") || opcode.starts_with("IRET") ||
                  opcode=="STAC" || opcode=="CLAC";
            })) binding.function->addFnAttr("ebpfos.asm.preserves-ac");
        auto *entry=binding.function;
        binding.function=registerCallView(*entry,binding.abi);
        if (binding.function!=entry) {
          debugInfo(*entry,*object,symbol,binding.prototype);
          result.definitions.push_back(entry);
        }
        if (binding.created && llvm::any_of(binding.calls,[&](CallInst *call) {
              return index.protectedCalls.count(call);
            })) discardUnobservedRegisterResults(*binding.function,binding.calls);
        auto projection=binding.prototype?RegisterResultProjection{}:
            projectRegisterResults(binding.function,binding.abi);
        ebpfos::describeUnsignedResultBounds(*binding.function);
        // The MC body and every return proved the stack-register identity.
        // Inlining keeps that identity in the caller's register transport,
        // allowing the existing merged-identity proof to close the pair.
        if (projection.stackIdentity) {
          binding.function->addFnAttr("ebpfos.asm.stack-identity");
          binding.function->addFnAttr(Attribute::AlwaysInline);
        }
        debugInfo(*binding.function,*object,symbol,binding.prototype);
        result.definitions.push_back(binding.function);
        changedBindings=true;
        unsigned protectedBindings=0;
        std::set<std::string> roleVariants;
        for (auto *call:binding.calls) {
          Function *selected=binding.function;
          if (binding.function->hasFnAttribute("ebpfos.asm.register-abi")) {
            if (!argumentRoles)argumentRoles=std::make_unique<AsmArgumentRoleSpecializer>(module);
            selected=argumentRoles->select(*call,*binding.function,projection);
            if (selected!=binding.function) {
              roleVariants.insert(selected->getName().str());
              if (!llvm::is_contained(result.definitions,selected))result.definitions.push_back(selected);
            }
          }
          if (index.protectedCalls.count(call)) {
            std::string owner=call->getFunction()->getName().str();
            if (rebindProtectedCall(*call,*selected,projection,
                    koperation_data::descriptorId(module,"fault_call"),&features)) {
              ++protectedBindings;++reboundCalls;
              reboundOwners.insert(std::move(owner));
            } else ++binding.unresolved;
            continue;
          }
          reboundOwners.insert(call->getFunction()->getName().str());
          auto stack=projectedStackIdentity(*call,projection);
          IRBuilder<> builder(call);
          SmallVector<Value *> arguments;
          if (projection.inputs.empty()) arguments.append(call->arg_begin(),call->arg_end());
          else for (unsigned original:projection.arguments) arguments.push_back(call->getArgOperand(original));
          auto *direct=builder.CreateCall(selected,arguments);
          direct->setDebugLoc(call->getDebugLoc());
          call->replaceAllUsesWith(projection.reconstruct(builder,*call,direct));call->eraseFromParent();
          ++reboundCalls;
          if (stack.first) {stack.second->eraseFromParent();if (stack.first->use_empty()) stack.first->eraseFromParent();}
        }
        if (protectedBindings) outcome["rebound_protected_call_sites"]=protectedBindings;
        if (!roleVariants.empty()) {
          json::Array names;for (auto &variant:roleVariants)names.push_back(variant);
          outcome["argument_role_variants"]=std::move(names);
        }
        outcome["unresolved_inline_call_sites"]=binding.unresolved;
        if (!projection.inputs.empty()) {
          json::Array identity;
          for (int input:projection.inputs) identity.push_back(input);
          outcome["result_identity_inputs"]=std::move(identity);
          json::Array constants;
          for (unsigned i=0;i<projection.constants.size();++i) if (auto *constant=projection.constants[i]) {
            std::string text;raw_string_ostream output(text);constant->printAsOperand(output,false);
            constants.push_back(json::Object{{"output",i},{"value",text}});
          }
          if (!constants.empty()) outcome["result_constants"]=std::move(constants);
        }
      }
    }
    if (!success && decodeFailure.empty() && binding.failure.empty() &&
        binding.function && !binding.created && !binding.cContexts.empty()) {
      json::Array variants;
      unsigned rebound=0;
      for (auto &[key,entry]:binding.cContexts) {
        auto &[context,calls]=entry;
        auto *variant=Function::Create(binding.function->getFunctionType(),
            GlobalValue::ExternalLinkage,"__ebpfos_asm_call_"+name+"_"+key,module);
        variant->copyAttributesFrom(binding.function);
        std::string variantFailure;
        FunctionEmitter emitter(*variant,decoder,*object);
        if (!emitter.emit(instructions,context,variantFailure)) {
          variant->eraseFromParent();continue;
        }
        debugInfo(*variant,*object,symbol,binding.prototype);
        result.definitions.push_back(variant);
        json::Array facts;
        for (unsigned input:context.zeroHighInputs) facts.push_back(input);
        json::Array argumentRanges;
        for (const auto &[input,range]:context.inputRanges) {
          std::string text;raw_string_ostream output(text);range.print(output);
          argumentRanges.push_back(json::Object{{"argument",input},{"range",text}});
        }
        variants.push_back(json::Object{{"function",variant->getName()},
            {"zero_high_inputs",std::move(facts)},{"argument_ranges",std::move(argumentRanges)},
            {"rebound_c_calls",int64_t(calls.size())}});
        for (auto *call:calls) {
          reboundOwners.insert(call->getFunction()->getName().str());
          call->setCalledFunction(variant);++rebound;
        }
      }
      if (!variants.empty()) {
        outcome["caller_variants"]=std::move(variants);
        outcome["rebound_c_call_sites"]=rebound;
      }
    }
    outcome["lifted"]=success;outcome["failure"]=failure;
    // Use the actual failed decode/emission, not the first opcode in the
    // extent. ABI and whole-function proofs have no instruction attribution.
    if (!success && !refusal.opcode.empty() &&
        (!decodeFailure.empty() || binding.failure.empty()))
      outcome["refused_instruction"]=json::Object{{"opcode",refusal.opcode},
          {"prefixes",int64_t(refusal.flags)}};
    outcome["status"]=success?"lifted":"unavailable";
    outcome["direction_flag_clear_on_entry"]=binding.abi.directionFlagClear;
    outcome["rebound_single_call_sites"]=int64_t(reboundCalls);
    if (!binding.function && binding.failure=="no observed caller ABI") deferred.push_back(row);
    record(name,std::move(outcome));
  }
  // A finite prototype worklist, not a new image scan: retry only missing
  // bindings when another body or exact ELF alias established a prototype.
  rows=std::move(deferred);
  } while (changedBindings && !rows.empty());
  for (auto &[name,binding]:bindings)
    if (binding.created && binding.function->isDeclaration() && binding.function->use_empty()) binding.function->eraseFromParent();
  for (auto &name:reboundOwners) {
    if (auto *function=module.getFunction(name)) closeMergedStackIdentities(*function);
    result.reboundCallers.push_back(name);
  }
  if (!result.definitions.empty() && !module.getModuleFlag("Debug Info Version"))
    module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  SmallPtrSet<Function *,16> seen;
  SmallVector<Function *,16> pending(result.definitions.begin(),result.definitions.end());
  for (auto *function:result.definitions) seen.insert(function);
  for (unsigned i=0;i<pending.size();++i) for (auto &instruction:instructions(*pending[i]))
    if (auto *call=dyn_cast<CallBase>(&instruction))
      if (auto *callee=call->getCalledFunction();callee && !callee->isDeclaration() && callee->hasLocalLinkage() && seen.insert(callee).second) {
        result.auxiliaries.push_back(callee);pending.push_back(callee);
      }
  runtime_capture::widenReaders(module);
  return result;
}

// Emit only assembly bodies and their referenced declarations/constants.
// In-memory caller rebinding stays with WK's original module. Do not serialize
// the canonical C bodies, data, or debug inventories into an overlay.
inline std::unique_ptr<Module> assemblyOverlay(Module &source,ArrayRef<Function *> definitions) {
  auto overlay=std::make_unique<Module>("assembly-file bodies",source.getContext());
  overlay->setDataLayout(source.getDataLayout());overlay->setTargetTriple(source.getTargetTriple());
  overlay->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  class References : public ValueMaterializer {
    Module &output;
    SmallPtrSet<Function *,16> selected;
  public:
    SmallVector<std::pair<Function *,Function *>,8> localBodies;
    References(Module &module,ArrayRef<Function *> definitions):output(module) {
      for (auto *function:definitions) selected.insert(function);
    }
    Value *materialize(Value *value) override {
      if (auto *function=dyn_cast<Function>(value)) {
        auto *copy=Function::Create(function->getFunctionType(),GlobalValue::ExternalLinkage,
            function->getAddressSpace(),function->getName(),&output);
        copy->copyAttributesFrom(function);copy->setLinkage(GlobalValue::ExternalLinkage);
        copy->setComdat(nullptr);copy->setSection("");
        if (function->hasLocalLinkage() && !function->isDeclaration()) {
          copy->setLinkage(function->getLinkage());
          if (!selected.count(function)) localBodies.push_back({function,copy});
        }
        return copy;
      }
      if (auto *global=dyn_cast<GlobalVariable>(value)) {
        auto *copy=new GlobalVariable(output,global->getValueType(),global->isConstant(),
            GlobalValue::ExternalLinkage,nullptr,global->getName(),nullptr,
            global->getThreadLocalMode(),global->getAddressSpace());
        copy->setAlignment(global->getAlign());
        if (global->getMetadata("ebpfos.asm.section") && global->hasInitializer()) {
          copy->setLinkage(GlobalValue::PrivateLinkage);copy->setInitializer(global->getInitializer());
        }
        return copy;
      }
      return nullptr;
    }
  } references(*overlay,definitions);
  ValueToValueMapTy mapping;
  for (auto *function:definitions) mapping[function]=references.materialize(function);
  for (auto *function:definitions) {
    auto *copy=cast<Function>(mapping[function]);auto dest=copy->arg_begin();
    for (auto &argument:function->args()) {dest->setName(argument.getName());mapping[&argument]=&*dest++;}
    SmallVector<ReturnInst *,8> returns;
    CloneFunctionInto(copy,function,mapping,CloneFunctionChangeType::DifferentModule,returns,
        "",nullptr,nullptr,&references);
  }
  for (unsigned i=0;i<references.localBodies.size();++i) {
    auto [function,copy]=references.localBodies[i];auto dest=copy->arg_begin();
    for (auto &argument:function->args()) {dest->setName(argument.getName());mapping[&argument]=&*dest++;}
    SmallVector<ReturnInst *,8> returns;
    CloneFunctionInto(copy,function,mapping,CloneFunctionChangeType::DifferentModule,returns,
        "",nullptr,nullptr,&references);
  }
  return overlay;
}
} // namespace asm_lifter
