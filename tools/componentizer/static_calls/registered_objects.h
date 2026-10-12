// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Source effects of pointer registrations collected by the native linker.
// Addresses locate source declarations; native bytes never become BPF data.
#include "llvm/IR/Constants.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Object/ELFObjectFile.h"
#include "../indirect_calls/asm_memory_effects.h"
#include "../plan/koperation_result.h"
#include <map>
#include <optional>
#include <set>
#include <vector>
namespace ebpfos {
struct RegisteredObjectTables {
  struct Table {
    std::string section;
    std::vector<llvm::GlobalVariable *> slots;
    std::set<llvm::GlobalVariable *> begins,ends;
    bool complete=false;
  };
  struct Values {std::vector<llvm::Constant *> objects;bool complete=false;};
  std::vector<Table> tables;
  std::map<llvm::GlobalVariable *,unsigned> starts;
  llvm::Module &module;
  bool assemblyWrites=false;
  bool unindexedAssemblyCallers=false;
  bool noAssemblyEntries(llvm::StringRef source,
                        const std::map<std::string,llvm::GlobalVariable *> &operands={}) {
    using namespace llvm;
    SmallVector<MCInst,16> instructions;
    std::unique_ptr<MCRegisterInfo> registers;
    std::unique_ptr<MCInstrInfo> opcodes;
    bool complete=true;
    // Inspect expressions while the parser's MCContext is alive. Returned
    // MC operands cannot retain references to that temporary context.
    std::function<bool(const MCExpr *,unsigned)> dataReference=[&](const MCExpr *value,unsigned depth) {
      if(depth>24)return false;
      if(auto *symbol=dyn_cast<MCSymbolRefExpr>(value)) {
        if(symbol->getSymbol().isVariable())
          return dataReference(symbol->getSymbol().getVariableValue(),depth+1);
        auto *global=module.getNamedValue(symbol->getSymbol().getName());
        if(global)return !isa<Function>(global->stripPointerCastsAndAliases());
        return operands.count(symbol->getSymbol().getName().str())!=0;
      }
      if(auto *binary=dyn_cast<MCBinaryExpr>(value))
        return dataReference(binary->getLHS(),depth+1) && dataReference(binary->getRHS(),depth+1);
      if(auto *unary=dyn_cast<MCUnaryExpr>(value))return dataReference(unary->getSubExpr(),depth+1);
      return isa<MCConstantExpr>(value);
    };
    bool parsed=asm_lifter::parse(source,instructions,registers,opcodes,
      [&](const MCInst &instruction,const MCInstrInfo &info,const MCRegisterInfo &regs,
          MCContext &,const MCSubtargetInfo &,const Target &) {
        auto &description=info.get(instruction.getOpcode());
        if(description.isCall() || description.isBranch() || description.isReturn() ||
           description.isTrap() || description.hasUnmodeledSideEffects())complete=false;
        auto stack=[&](unsigned number) {
          auto reg=asm_lifter::machineRegister(regs.getName(number));
          return reg && reg->index==4;
        };
        for(auto &operand:instruction) {
          if(operand.isExpr() && !dataReference(operand.getExpr(),0))complete=false;
          if(operand.isReg() && operand.getReg() && stack(operand.getReg()))complete=false;
        }
        for(auto number:description.implicit_defs())if(stack(number))complete=false;
      },false,true);
    // Unsupported memory widths are not themselves caller edges. This
    // proof accepts only a complete instruction stream with no transfer,
    // code reference, stack access or unmodeled machine effect.
    return parsed && complete;
  }
  explicit RegisteredObjectTables(llvm::Module &m,const char *path):module(m) {
    using namespace llvm;
    // Symbolic assembly writes are outside global-use graphs, regardless
    // of whether this query also has a native registration-section image.
    assemblyWrites=!m.getModuleInlineAsm().empty();
    // Module assembly has no LLVM function users. Until its incoming edges
    // are indexed, it can call a private helper or expose its code address.
    unindexedAssemblyCallers=!m.getModuleInlineAsm().empty();
    std::map<std::pair<std::string,unsigned>,std::optional<AssemblyMemoryEffects>> memoryEffects;
    for(auto &owner:m)for(auto &block:owner)for(auto &instruction:block)
      if(auto *call=dyn_cast<CallBase>(&instruction);call && call->isInlineAsm()) {
        // Compiler-recorded KOperations and protected CALLs are BPF calls,
        // not unindexed native entries. Their memory and pointer obligations
        // remain in source effects and the actual compiled callee.
        bool recordedOperation=ebpfos::koperationFunction(instruction) ||
          ebpfos::protectedCallTarget(*call);
        // An empty compiler barrier emits no source instruction. Ordinary
        // stores of its outputs still have their own LLVM destination uses.
        auto *assembly=cast<InlineAsm>(call->getCalledOperand());
        if(assembly->getAsmString().empty())continue;
        unsigned labels=0;auto source=assemblyMemoryEffectsSource(*call,&labels);
        if(source) {
          auto key=std::make_pair(*source,labels);auto found=memoryEffects.find(key);
          if(found==memoryEffects.end())found=memoryEffects.emplace(key,
            assemblyMemoryEffectsFromSource(*source,labels)).first;
          // The complete memory decoder refuses CALL/RET and unproved
          // control transfers. Such a stream cannot certify an IR-only
          // incoming set, even if no callback storage operand names it.
          if(!found->second && !recordedOperation) {
            // Expanded immediate symbols belong to this call's bound values,
            // not to every call sharing its assembly spelling. Recognize only
            // exact bindings to source data globals; code and unknown values
            // remain uncertain. Never infer data from a symbol-name prefix.
            std::map<std::string,GlobalVariable *> operands;
            asm_lifter::InlineBindings inputs;
            if(inputs.bind(*call,*assembly))for(auto &input:inputs.operands)
              if(input.value && input.reg.empty() && StringRef(input.text).starts_with("$"))
                if(auto *data=dyn_cast<GlobalVariable>(input.value->stripPointerCastsAndAliases()))
                  operands[StringRef(input.text).drop_front().str()]=data;
            if(!noAssemblyEntries(*source,operands))unindexedAssemblyCallers=true;
          }
          if(found->second && !found->second->writes && !found->second->unknownWrites &&
             !found->second->requiresNoRedZone)continue;
        }
        else if(!recordedOperation)unindexedAssemblyCallers=true;
        assemblyWrites=true;
      }
    if(!path || m.getDataLayout().getPointerSizeInBits()!=64)return;
    auto file=object::ObjectFile::createObjectFile(path);
    if(!file){consumeError(file.takeError());return;}
    auto *elf=dyn_cast<object::ELFObjectFileBase>(file->getBinary());
    if(!elf || (elf->getEType()!=ELF::ET_EXEC && elf->getEType()!=ELF::ET_DYN))return;
    struct Symbol {uint64_t address,size;};
    std::map<std::string,Symbol> symbols;std::set<std::string> ambiguous;
    for(auto symbol:elf->symbols()) {
      auto name=symbol.getName();auto address=symbol.getAddress();
      if(!name || !address) {
        if(!name)consumeError(name.takeError());
        if(!address)consumeError(address.takeError());
        continue;
      }
      Symbol value{*address,object::ELFSymbolRef(symbol).getSize()};
      auto old=symbols.find(name->str());
      if(old!=symbols.end() && (old->second.address!=value.address || old->second.size!=value.size))
        ambiguous.insert(name->str());
      symbols[name->str()]=value;
    }
    bool unread=llvm::any_of(m,[](auto &f){return f.isMaterializable();});
    // Module assembly can name a slot without an LLVM operand. Unresolved
    // inline assembly can do the same through symbolic/absolute addresses.
    // Keep positive registrations, but do not certify their storage from
    // a use graph that cannot describe those writes.
    for(auto section:elf->sections()) {
      auto name=section.getName();if(!name){consumeError(name.takeError());continue;}
      auto flags=object::ELFSectionRef(section).getFlags();
      uint64_t begin=section.getAddress(),bytes=section.getSize();
      if(!(flags&ELF::SHF_ALLOC) || (flags&ELF::SHF_EXECINSTR) || !bytes || bytes%8 ||
         bytes>UINT64_MAX-begin || bytes/8>m.global_size())continue;
      Table table;table.section=name->str();std::map<uint64_t,GlobalVariable *> slots;
      bool complete=!unread && !assemblyWrites;
      for(auto &g:m.globals()) {
        auto found=symbols.find(g.getName().str());
        if(found==symbols.end() || ambiguous.count(g.getName().str()))continue;
        auto location=found->second.address;
        if(g.isDeclaration()) {
          auto *array=dyn_cast<ArrayType>(g.getValueType());
          if(!array || array->getNumElements() || !array->getElementType()->isPointerTy() ||
             g.isThreadLocal() || g.getAddressSpace())continue;
          if(location==begin)table.begins.insert(&g);
          if(location==begin+bytes)table.ends.insert(&g);
          continue;
        }
        if(g.getSection()!=*name || location<begin || location-begin>=bytes)continue;
        if(!g.hasDefinitiveInitializer() || g.isExternallyInitialized() || g.isThreadLocal() ||
           g.getAddressSpace() || !g.getValueType()->isPointerTy() ||
           cast<PointerType>(g.getValueType())->getAddressSpace() || found->second.size!=8 ||
           (location-begin)%8 || slots.count(location-begin)) {complete=false;continue;}
        auto *value=g.getInitializer()->stripPointerCastsAndAliases();
        if(!isa<GlobalVariable>(value) && !isa<ConstantPointerNull>(value)) {complete=false;continue;}
        slots[location-begin]=&g;
      }
      if(table.begins.empty() || table.ends.empty() || slots.size()!=bytes/8)continue;
      for(uint64_t at=0;at<bytes;at+=8) {
        auto found=slots.find(at);if(found==slots.end()){complete=false;break;}
        table.slots.push_back(found->second);
      }
      if(table.slots.size()!=bytes/8)continue;
      // The section's slots and both linker views must have no executable
      // write/address escape. Compiler retention is not a runtime reader.
      for(auto *root:table.slots) {std::set<Value *> seen;complete &= readOnlyUses(root,seen);}
      for(auto *root:table.begins) {std::set<Value *> seen;complete &= readOnlyUses(root,seen);}
      for(auto *root:table.ends) {std::set<Value *> seen;complete &= readOnlyUses(root,seen);}
      table.complete=complete;
      unsigned index=tables.size();for(auto *root:table.begins)starts[root]=index;
      tables.push_back(std::move(table));
    }
  }
  bool readOnlyUses(llvm::Value *value,std::set<llvm::Value *> &seen) {
    using namespace llvm;
    if(!seen.insert(value).second)return true;
    if(seen.size()>512)return false;
    for(auto *user:value->users()) {
      if(auto *global=dyn_cast<GlobalVariable>(user)) {
        if(global->getName()=="llvm.used" || global->getName()=="llvm.compiler.used")continue;
        return false;
      }
      if(auto *load=dyn_cast<LoadInst>(user)) {
        if(load->getPointerOperand()!=value || load->isAtomic() || load->isVolatile())return false;
      } else if(isa<ICmpInst>(user) ||
                (isa<ConstantExpr>(user) && cast<ConstantExpr>(user)->getOpcode()==Instruction::ICmp))continue;
      else if(auto *call=dyn_cast<IntrinsicInst>(user);call &&
              (isa<DbgInfoIntrinsic>(call) || call->isLifetimeStartOrEnd()))continue;
      else if(isa<GetElementPtrInst>(user) || isa<PHINode>(user) || isa<SelectInst>(user) ||
              isa<ConstantExpr>(user) || isa<ConstantArray>(user)) {
        if(!readOnlyUses(user,seen))return false;
      } else return false;
    }
    return true;
  }
  bool next(llvm::Value *value,llvm::PHINode *phi) {
    auto *gep=llvm::dyn_cast<llvm::GetElementPtrInst>(value);
    auto *index=gep && gep->getNumIndices()==1 ? llvm::dyn_cast<llvm::ConstantInt>(gep->idx_begin()->get()) : nullptr;
    return gep && gep->getPointerOperand()==phi && gep->getSourceElementType()->isPointerTy() &&
      !llvm::cast<llvm::PointerType>(gep->getSourceElementType())->getAddressSpace() &&
      !gep->getPointerAddressSpace() && index && index->isOne();
  }
  bool guardedNext(llvm::PHINode *phi,unsigned incoming,const Table &table) {
    using namespace llvm;
    auto *block=phi->getIncomingBlock(incoming);
    auto *branch=dyn_cast<BranchInst>(block->getTerminator());
    auto *compare=branch && branch->isConditional() ? dyn_cast<ICmpInst>(branch->getCondition()) : nullptr;
    if(!compare || branch->getSuccessor(0)!=phi->getParent() ||
       compare->getPredicate()!=ICmpInst::ICMP_ULT ||
       compare->getOperand(0)!=phi->getIncomingValue(incoming))return false;
    auto *end=dyn_cast<GlobalVariable>(compare->getOperand(1)->stripPointerCastsAndAliases());
    return table.ends.count(end);
  }
  std::optional<Values> values(llvm::LoadInst *load) {
    using namespace llvm;
    if(!load->getType()->isPointerTy() || load->getType()->getPointerAddressSpace() ||
       load->isAtomic() || load->isVolatile())return {};
    auto *address=load->getPointerOperand()->stripPointerCastsAndAliases();
    std::set<Value *> forwarding;
    while(auto *phi=dyn_cast<PHINode>(address)) {
      if(phi->getNumIncomingValues()!=1)break;
      if(!forwarding.insert(phi).second)return {};
      address=phi->getIncomingValue(0)->stripPointerCastsAndAliases();
    }
    Table *table=nullptr;bool first=false;
    if(auto *global=dyn_cast<GlobalVariable>(address);global && starts.count(global))
      {table=&tables[starts.at(global)];first=true;}
    if(auto *phi=dyn_cast<PHINode>(address);phi && phi->getNumIncomingValues()==2) {
      for(unsigned seed=0;seed<2;++seed) {
        auto *global=dyn_cast<GlobalVariable>(phi->getIncomingValue(seed)->stripPointerCastsAndAliases());
        if(!global || !starts.count(global) || !next(phi->getIncomingValue(1-seed),phi))continue;
        auto &candidate=tables[starts.at(global)];
        DominatorTree dominance(*load->getFunction());
        if(!dominance.dominates(phi,load) || !guardedNext(phi,1-seed,candidate))continue;
        table=&candidate;
      }
    }
    if(!table)return {};
    Values result;result.complete=table->complete;
    for(auto *slot:table->slots) {
      result.objects.push_back(slot->getInitializer());if(first)break;
    }
    return result;
  }
};
}
