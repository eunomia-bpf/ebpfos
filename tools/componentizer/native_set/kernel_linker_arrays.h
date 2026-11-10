// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "static_data_identity.h"
#include "../btf/btf_debug_types.h"
#include "../btf/btf_object_layout.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Object/ELFObjectFile.h"
namespace ebpfos::native_set {
// Linker boundaries are not allocations. Resolve a persistent, gap-free run of
// complete native objects, then index those objects rather than dereferencing
// a fabricated boundary VAR or walking beyond the first object's BTF extent.
class LinkerArrayObjects {
  struct Symbol { unsigned count=0; uint64_t address=0,bytes=0,offset=0; std::string section; bool label=false,object=false; };
  std::map<std::string,Symbol> symbols;
  const char *path;
public:
  explicit LinkerArrayObjects(const char *image):path(image) {
    using namespace llvm;
    auto file=object::ObjectFile::createObjectFile(image);
    if(!file){consumeError(file.takeError());return;}
    auto *elf=dyn_cast<object::ELFObjectFileBase>(file->getBinary());
    if(!elf || (elf->getEType()!=ELF::ET_EXEC && elf->getEType()!=ELF::ET_DYN))return;
    for(auto symbol:elf->symbols()) {
      auto name=symbol.getName();auto area=symbol.getSection();auto address=symbol.getAddress();
      if(!name || !area || !address) {
        if(!name)consumeError(name.takeError());if(!area)consumeError(area.takeError());
        if(!address)consumeError(address.takeError());symbols.clear();return;
      }
      auto &entry=symbols[name->str()];++entry.count;
      if(*area==elf->section_end())continue;
      auto section=(**area).getName();if(!section){consumeError(section.takeError());symbols.clear();return;}
      auto flags=object::ELFSectionRef(**area).getFlags();
      uint64_t start=(**area).getAddress(),bytes=(**area).getSize();
      object::ELFSymbolRef native(symbol);entry.address=*address;entry.bytes=native.getSize();entry.section=section->str();
      if(!(flags&ELF::SHF_ALLOC) || flags&(ELF::SHF_TLS|ELF::SHF_EXECINSTR) ||
          *address<start || *address-start>bytes || entry.bytes>bytes-(*address-start))continue;
      entry.offset=*address-start;
      entry.label=native.getELFType()==ELF::STT_NOTYPE && !entry.bytes && native.getBinding()==ELF::STB_GLOBAL;
      entry.object=native.getELFType()==ELF::STT_OBJECT && entry.bytes;
    }
  }
  struct Item { std::string name; unsigned type; };
  std::vector<Item> between(llvm::StringRef first,llvm::StringRef last,uint64_t bytes,ImageTypes &types)const {
    auto a=symbols.find(first.str()),z=symbols.find(last.str());
    if(a==symbols.end() || z==symbols.end() || !bytes)return {};
    const auto &start=a->second,&end=z->second;
    if(start.count!=1 || end.count!=1 || !start.label || !end.label ||
        start.section!=end.section || start.address>=end.address ||
        (end.address-start.address)%bytes || (end.address-start.address)/bytes>UINT32_MAX ||
        start.section.rfind(".init",0)==0 || start.section.rfind(".exit",0)==0 ||
        start.section.find("percpu")!=std::string::npos)return {};
    std::map<uint64_t,std::pair<std::string,const Symbol *>> ordered;
    for(auto &[name,symbol]:symbols)if(symbol.object && symbol.section==start.section &&
        symbol.address<end.address && start.address<symbol.address+symbol.bytes) {
      if(symbol.count!=1 || symbol.bytes!=bytes || symbol.address<start.address ||
          symbol.address-start.address> end.address-start.address-bytes ||
          (symbol.address-start.address)%bytes || !ordered.emplace(symbol.address,std::make_pair(name,&symbol)).second)return {};
    }
    if(ordered.size()!=(end.address-start.address)/bytes)return {};
    const auto &allocations=types.storageIdentities(path);std::vector<Item> result;unsigned nominal=0;
    for(auto &[address,entry]:ordered) {
      auto &[name,symbol]=entry;auto ids=types.image.storageVariables(name);
      if(ids.size()!=1 || types.declarationTags.count(ids.front()))return {};
      auto *var=types.image.type(ids.front());unsigned type=var->type;
      if(btf_var(var)->linkage==BTF_VAR_GLOBAL_EXTERN || btf__resolve_size(types.image.data,type)!=int64_t(bytes) ||
          !btf_is_struct(types.image.type(types.image.strip(type))) ||
          (nominal && nominal!=type))return {};
      // The existing local-allocation resolver rejects whole/interior aliases.
      auto actual=allocations.allocationAt(address,bytes);
      if(!actual || actual->name!=name || actual->section!=start.section || actual->offset!=symbol->offset)return {};
      unsigned occurrences=0;
      for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
        auto *section=types.image.type(id);if(!btf_is_datasec(section))continue;
        for(unsigned k=0;k<btf_vlen(section);++k) {
          auto cell=btf_var_secinfos(section)[k];if(cell.type!=ids.front())continue;
          if(types.image.name(id)!=start.section || cell.offset!=symbol->offset || cell.size!=bytes)return {};
          ++occurrences;
        }
      }
      if(occurrences!=1)return {};
      nominal=type;result.push_back({name,type});
    }
    return result;
  }
};

template<class StorageMatches>
unsigned lowerKernelLinkerArrays(llvm::Module &module,ImageTypes &types,const char *image,
    StorageMatches matches) {
  using namespace llvm;
  if(module.getDataLayout().getPointerSizeInBits()!=64)return 0;
  std::optional<LinkerArrayObjects> objects;unsigned count=0;
  for(Function &function:module) {
    if(function.isDeclaration())continue;
    DominatorTree dominance(function);LoopInfo loops(dominance);
    SmallVector<PHINode *,8> candidates;
    for(BasicBlock &block:function)for(PHINode &phi:block.phis())if(phi.getType()->isPointerTy())candidates.push_back(&phi);
    for(PHINode *phi:candidates) {
      if(phi->getNumIncomingValues()!=2)continue;
      auto *start=dyn_cast<GlobalVariable>(phi->getIncomingValue(0));unsigned initial=0;
      if(!start){initial=1;start=dyn_cast<GlobalVariable>(phi->getIncomingValue(1));}
      auto *step=dyn_cast<GetElementPtrInst>(phi->getIncomingValue(1-initial));
      auto *array=start?dyn_cast<ArrayType>(start->getValueType()):nullptr;
      auto *element=array?dyn_cast<StructType>(array->getElementType()):nullptr;
      auto *loop=loops.getLoopFor(phi->getParent());
      if(!start || !start->isDeclaration() || !start->hasExternalLinkage() || start->getAddressSpace() ||
          start->isThreadLocal() || !array || array->getNumElements() || !element || element->isOpaque() ||
          !step || step->getPointerOperand()!=phi || step->getSourceElementType()!=element ||
          step->getNumIndices()!=1 || !isa<ConstantInt>(step->idx_begin()->get()) ||
          !cast<ConstantInt>(step->idx_begin()->get())->isOne() ||
          !loop || loop->getHeader()!=phi->getParent() || loop->getLoopLatch()!=step->getParent() ||
          loop->getLoopPredecessor()!=phi->getIncomingBlock(initial) ||
          phi->getIncomingBlock(1-initial)!=step->getParent())continue;
      ICmpInst *bound=nullptr;bool valid=true;
      for(User *user:step->users()) {
        if(user==phi || isa<DbgInfoIntrinsic>(user))continue;
        auto *compare=dyn_cast<ICmpInst>(user);
        if(!compare || bound || compare->getOperand(0)!=step ||
            (compare->getPredicate()!=ICmpInst::ICMP_ULT && compare->getPredicate()!=ICmpInst::ICMP_EQ)) {valid=false;break;}
        bound=compare;
      }
      auto *end=bound?dyn_cast<GlobalVariable>(bound->getOperand(1)):nullptr;
      auto *endArray=end?dyn_cast<ArrayType>(end->getValueType()):nullptr;
      auto *branch=dyn_cast<BranchInst>(step->getParent()->getTerminator());
      if(!valid || !bound || !end || end==start || endArray!=array || !end->isDeclaration() ||
          !end->hasExternalLinkage() || end->getAddressSpace() || end->isThreadLocal() ||
          !branch || !branch->isConditional() || branch->getCondition()!=bound ||
          branch->getSuccessor(bound->getPredicate()==ICmpInst::ICMP_ULT?0:1)!=phi->getParent() ||
          loop->contains(branch->getSuccessor(bound->getPredicate()==ICmpInst::ICMP_ULT?1:0)))continue;
      for(User *user:phi->users())if(user!=step && !isa<DbgInfoIntrinsic>(user)) {
        auto *instruction=dyn_cast<Instruction>(user);
        if(!instruction || isa<PHINode>(instruction) || !loop->contains(instruction) ||
            !dominance.dominates(phi,instruction))valid=false;
      }
      // A source local describes the actual complete element type, including
      // qualifiers and pointer tags. Physical layout alone is insufficient.
      SmallVector<DbgVariableIntrinsic *,4> debugUses;findDbgUsers(debugUses,phi);
      auto bytes=module.getDataLayout().getTypeAllocSize(element);
      if(!valid || bytes.isScalable() || debugUses.empty())continue;
      if(!objects)objects.emplace(image);
      auto items=objects->between(start->getName(),end->getName(),bytes.getFixedValue(),types);
      if(items.empty() || !matches(element,items.front().type))continue;
      DIType *source=nullptr;
      for(auto *use:debugUses) {
        auto *pointer=dyn_cast_or_null<DIDerivedType>(use->getVariable()->getType());
        if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || pointer->getDWARFAddressSpace() ||
            !pointer->getAnnotations().empty() || use->getExpression()->getNumElements() ||
            !objectParameterLayout(types,items.front().type,pointer->getBaseType())) {valid=false;break;}
        source=pointer->getBaseType();
      }
      for(GlobalVariable *label:{start,end}) {
        SmallVector<DIGlobalVariableExpression *,2> descriptions;sourceGlobalDebug(*label,descriptions);
        for(auto *d:descriptions)if(d->getExpression()->getNumElements() ||
            !d->getVariable()->getAnnotations().empty())valid=false;
      }
      // Do not replace an existing source definition or a different source
      // declaration with compiler-generated metadata.
      for(auto &item:items)if(module.getNamedValue(item.name)) {
        auto *global=module.getGlobalVariable(item.name,true);
        if(!global || !global->isDeclaration() || global->getValueType()!=element ||
            global->getAddressSpace() || global->isThreadLocal()) {valid=false;break;}
        SmallVector<DIGlobalVariableExpression *,2> descriptions;sourceGlobalDebug(*global,descriptions);
        if(descriptions.empty())valid=false;
        for(auto *d:descriptions)if(d->getExpression()->getNumElements() ||
            !d->getVariable()->getAnnotations().empty() ||
            !objectParameterLayout(types,item.type,d->getVariable()->getType()))valid=false;
      }
      if(!valid || !source)continue;
      DIBuilder debug(module,true);auto *file=debug.createFile("native-linker-array","/");
      auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"complete native linker objects",true,"",0);
      SmallVector<Constant *,8> values;
      for(auto &item:items) {
        auto *global=module.getGlobalVariable(item.name,true);
        if(!global) {
          unsigned value=item.type;
          while(btf_is_typedef(types.image.type(value)))value=types.image.type(value)->type;
          bool constant=btf_is_const(types.image.type(value));
          global=new GlobalVariable(module,element,constant,GlobalValue::ExternalLinkage,nullptr,item.name);
          global->addDebugInfo(debug.createGlobalVariableExpression(unit,item.name,item.name,file,0,source,false,false,debug.createExpression()));
        }
        values.push_back(global);
      }
      debug.finalize();
      auto *index=PHINode::Create(Type::getInt32Ty(module.getContext()),2,"kernel.object.index",phi);
      IRBuilder<> body(&*phi->getParent()->getFirstInsertionPt());Value *selected=values.back();
      for(unsigned i=values.size()-1;i-->0;)
        selected=body.CreateSelect(body.CreateICmpEQ(index,body.getInt32(i)),values[i],selected,"kernel.object");
      IRBuilder<> latch(step);auto *next=latch.CreateAdd(index,latch.getInt32(1),"kernel.object.next",true);
      index->addIncoming(body.getInt32(0),phi->getIncomingBlock(initial));index->addIncoming(next,step->getParent());
      Value *condition=latch.CreateICmp(bound->getPredicate(),next,latch.getInt32(values.size()));
      bound->replaceAllUsesWith(condition);bound->eraseFromParent();
      phi->replaceAllUsesWith(selected);
      // The source debug values still point to the real selected object.
      for(auto *use:debugUses)use->replaceVariableLocationOp(phi,selected);
      SmallVector<DbgVariableIntrinsic *,4> stepDebug;findDbgUsers(stepDebug,step);
      for(auto *use:stepDebug)use->replaceVariableLocationOp(step,PoisonValue::get(step->getType()));
      phi->dropAllReferences();step->eraseFromParent();phi->eraseFromParent();
      // Fold only the boundary-to-boundary comparison; neither numeric native
      // addresses nor a boundary's alleged allocation enter the generated IR.
      SmallVector<ConstantExpr *,4> comparisons;
      for(User *user:start->users())if(auto *expression=dyn_cast<ConstantExpr>(user))
        if(expression->getOpcode()==Instruction::ICmp && expression->getOperand(0)==start && expression->getOperand(1)==end)comparisons.push_back(expression);
      for(auto *expression:comparisons) {
        auto predicate=expression->getPredicate();
        bool result=predicate==ICmpInst::ICMP_ULT || predicate==ICmpInst::ICMP_ULE || predicate==ICmpInst::ICMP_NE;
        if(predicate==ICmpInst::ICMP_ULT || predicate==ICmpInst::ICMP_ULE || predicate==ICmpInst::ICMP_EQ || predicate==ICmpInst::ICMP_NE || predicate==ICmpInst::ICMP_UGT || predicate==ICmpInst::ICMP_UGE)
          expression->replaceAllUsesWith(ConstantInt::get(Type::getInt1Ty(module.getContext()),result));
      }
      ++count;
    }
  }
  return count;
}
} // namespace ebpfos::native_set
