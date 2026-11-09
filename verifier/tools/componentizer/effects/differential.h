// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Paired source IR, forward dependence slicing, and the existing source resolver.
#include "source_effects_core.h"
#include "protocol_uses.h"
#include "source_memory.h"
#include "../../../../../tools/componentizer/plan/asm_module_symbols.h"
#include "llvm/Analysis/PostDominators.h"
#include "llvm/Analysis/CaptureTracking.h"
#include "llvm/Analysis/MemorySSA.h"
#include "llvm/Support/Base64.h"
#include "llvm/ADT/SmallString.h"
#include "llvm/IR/Mangler.h"
#include "llvm/ADT/StringExtras.h"
#include <numeric>
#include <unordered_map>

namespace ebpfos::effects::differential {
using namespace llvm;
using source::codeType;
inline std::string string(const json::Value &value) {
  std::string result;raw_string_ostream out(result);out<<value;return result;
}
inline std::string shape(const Instruction &instruction) {
  Instruction *copy=instruction.clone();copy->setName("");
  SmallVector<std::pair<unsigned,MDNode *>,8> metadata;copy->getAllMetadata(metadata);
  for(auto &entry:metadata)copy->setMetadata(entry.first,nullptr);
  BasicBlock *block=BasicBlock::Create(instruction.getContext(),"block");
  for(unsigned i=0;i<copy->getNumOperands();++i) {
    auto *type=copy->getOperand(i)->getType();
    if(type->isLabelTy())copy->setOperand(i,block);
    else if(type->isMetadataTy())copy->setOperand(i,MetadataAsValue::get(instruction.getContext(),MDNode::get(instruction.getContext(),{})));
    else if(type->isTokenTy())copy->setOperand(i,ConstantTokenNone::get(instruction.getContext()));
    else copy->setOperand(i,UndefValue::get(type));
  }
  std::string result;raw_string_ostream out(result);copy->print(out);
  if(auto *gep=dyn_cast<GEPOperator>(&instruction))out<<";source="<<codeType(gep->getSourceElementType());
  source::Reader reader(*const_cast<Module *>(instruction.getModule()));
  SmallVector<StringRef,32> metadataNames;instruction.getContext().getMDKindNames(metadataNames);
  for(auto &entry:metadata)if(entry.first!=LLVMContext::MD_dbg && entry.first!=instruction.getContext().getMDKindID("srcloc")) {
    SmallVector<const Metadata *,8> active;
    out<<";metadata="<<metadataNames[entry.first]<<":"<<reader.primitiveMetadata(entry.second,active);
  }
  if(auto *call=dyn_cast<CallBase>(&instruction)){out<<";attributes=";call->getAttributes().print(out);}
  copy->deleteValue();block->deleteValue();return result;
}
inline json::Object interface(Function &function) {
  source::Reader reader(*function.getParent(),{function.getName().str(),true,false,{},{},{},{}});
  json::Array types,details;
  if(auto *debug=function.getSubprogram();debug && debug->getType()) {
    for(DIType *type:debug->getType()->getTypeArray()) {
      SmallPtrSet<DIType *,16> active;types.push_back(source::sharedType(type,active));
      active.clear();reader.overlapTypes(type,"",details,active,false,false);
    }
  }
  // Body inference is checked by the dependence/effect graph below. It is
  // not a caller ABI: changing a body from readonly to pure must not fail
  // solely because LLVM inferred memory(none), willreturn or nocapture.
  // Keep ABI/precondition attributes (including argument noundef, noalias, alignment,
  // byval and pointer contracts) and all source/context annotations exact.
  auto abi=function.getAttributes();auto &context=function.getContext();
  for(auto kind:{Attribute::NoFree,Attribute::NoRecurse,Attribute::NoSync,
                 Attribute::MustProgress,Attribute::WillReturn,Attribute::Memory})
    abi=abi.removeFnAttribute(context,kind);
  for(unsigned i=0;i<function.arg_size();++i)
    for(auto kind:{Attribute::NoCapture,Attribute::ReadNone,Attribute::ReadOnly,Attribute::WriteOnly})
      abi=abi.removeParamAttribute(context,i,kind);
  // A stronger defined-result guarantee changes no caller precondition.
  abi=abi.removeRetAttribute(context,Attribute::NoUndef);
  std::string attributes;raw_string_ostream out(attributes);abi.print(out);
  json::Object extras{{"linkage",unsigned(function.getLinkage())},{"visibility",unsigned(function.getVisibility())},
    {"section",function.getSection()},{"alignment",function.getAlign().valueOrOne().value()},
    {"dso_local",function.isDSOLocal()}};
  if(function.hasPersonalityFn())extras["personality"]=source::codeConstant(function.getPersonalityFn());
  if(function.hasPrefixData())extras["prefix"]=source::codeConstant(function.getPrefixData());
  if(function.hasPrologueData())extras["prologue"]=source::codeConstant(function.getPrologueData());
  SmallVector<std::pair<unsigned,MDNode *>,8> attachments;function.getAllMetadata(attachments);
  SmallVector<StringRef,32> metadataNames;function.getContext().getMDKindNames(metadataNames);
  for(auto &attachment:attachments)if(attachment.first!=LLVMContext::MD_dbg) {
    SmallVector<const Metadata *,8> active;extras["metadata:"+metadataNames[attachment.first].str()]=reader.primitiveMetadata(attachment.second,active);
  }
  if(auto *debug=function.getSubprogram();debug && debug->getRawAnnotations()) {
    SmallVector<const Metadata *,8> active;extras["source_annotations"]=reader.primitiveMetadata(debug->getRawAnnotations(),active);
  }
  return json::Object{{"type",codeType(function.getFunctionType())},{"source",std::move(types)},{"extras",std::move(extras)},
    {"source_details",std::move(details)},{"attributes",attributes},{"convention",unsigned(function.getCallingConv())},
    {"address_space",function.getAddressSpace()}};
}

inline bool undefined(const Value *value,SmallPtrSetImpl<const Value *> &seen) {
  if(!seen.insert(value).second)return false;
  if(isa<UndefValue>(value) || isa<PoisonValue>(value))return true;
  if(auto *instruction=dyn_cast<Instruction>(value))for(auto &operand:instruction->operands())if(undefined(operand,seen))return true;
  return false;
}


struct Graph {
  Function &function;
  SourceMemory memoryBehavior;
  std::vector<const Instruction *> nodes;
  DenseMap<const Instruction *,unsigned> ids;
  DenseMap<const BasicBlock *,unsigned> blocks;
  std::vector<std::string> shapes;
  std::vector<std::vector<unsigned>> users,controlUsers,memoryUsers;
  std::vector<std::vector<unsigned>> memoryInputs;
  DenseMap<const LoadInst *,const StoreInst *> reachingStores;
  std::vector<std::set<unsigned>> controls;
  std::set<unsigned> effects;
  std::map<const GlobalValue *,std::string> symbolCache;
  bool addressEscapes() {
    // Address publication can occur outside this body's operand graph: an
    // ops-table initializer, another function's registration or an alias.
    // Only a direct callee operand is known not to expose the address.
    for(auto &use:function.uses()) {
      auto *call=dyn_cast<CallBase>(use.getUser());
      if(call && &use==&call->getCalledOperandUse() && call->getCalledFunction()==&function)continue;
      return true;
    }
    // Module assembly has no ordinary LLVM Use edges. Reuse the source
    // compiler's MC symbol reader, including data, aliases and bindings.
    auto &module=*function.getParent();
    if(module.getModuleInlineAsm().empty())return false;
    if(Triple(module.getTargetTriple()).getArch()!=Triple::x86_64)return true;
    auto symbols=asm_lifter::readModuleSymbols(module.getModuleInlineAsm());
    if(symbols.parseFailed)return true;
    SmallString<128> spelling;Mangler().getNameWithPrefix(spelling,&function,false);
    auto name=spelling.str().str();
    return symbols.references.count(name) || symbols.bindings.count(name);
  }
  explicit Graph(Function &function):function(function),memoryBehavior(*function.getParent()) {
    bool escaped=addressEscapes();
    DenseMap<const AllocaInst *,bool> privateAllocations;
    auto privateMemory=[&](const Value *pointer) {
      auto *allocation=dyn_cast<AllocaInst>(getUnderlyingObject(pointer));if(!allocation)return false;
      auto found=privateAllocations.find(allocation);
      if(found==privateAllocations.end())found=privateAllocations.try_emplace(allocation,!PointerMayBeCaptured(allocation,true,true)).first;
      return found->second;
    };
    unsigned n=0;for(auto &block:function)blocks[&block]=n++;
    for(auto &instruction:instructions(function))if(!ignored(instruction)) {
      ids[&instruction]=nodes.size();nodes.push_back(&instruction);shapes.push_back(shape(instruction));
    }
    users.resize(nodes.size());controlUsers.resize(nodes.size());memoryUsers.resize(nodes.size());controls.resize(nodes.size());
    auto add=[&](const Instruction *from,unsigned to,bool control=false) {
      auto found=ids.find(from);if(found==ids.end())return;
      (control?controlUsers:users)[found->second].push_back(to);
      if(control)controls[to].insert(found->second);
    };
    PostDominatorTree post(function);
    source::Reader assemblyReader(*function.getParent(),{function.getName().str(),true,false,{},{},{},{}});
    for(unsigned i=0;i<nodes.size();++i) {
      auto &instruction=*nodes[i];
      for(auto &operand:instruction.operands())if(auto *input=dyn_cast<Instruction>(operand.get()))add(input,i);
      if(auto *phi=dyn_cast<PHINode>(&instruction))for(auto *predecessor:phi->blocks())add(predecessor->getTerminator(),i);
      bool effect=instruction.mayWriteToMemory() || isa<FenceInst>(instruction);
      if(auto *load=dyn_cast<LoadInst>(&instruction))effect|=load->isVolatile() || load->isAtomic();
      if(auto *call=dyn_cast<CallBase>(&instruction)) {
        auto *target=call->getCalledFunction();
        effect|=!target || !target->isIntrinsic() || call->mayHaveSideEffects() || call->mayReadOrWriteMemory();
        // A decoded single MOV load has the same shared effect as an ordinary
        // nonvolatile source read. Retain its data dependencies, but not a
        // protocol effect solely because Linux spelled this read in asm.
        // Unknown instructions, CPU-state operations, ordering and writes
        // never qualify. Decoding the complete MOV also establishes termination;
        // LLVM mayHaveSideEffects alone conservatively lacks willreturn for asm. The MC decoder and source binding are shared.
        if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());
           assembly && !assembly->hasSideEffects() && !call->mayReadOrWriteMemory()) {
          auto &mutableCall=*const_cast<CallBase *>(call);
          auto *decoded=assemblyReader.decodedAssembly(mutableCall);
          if(decoded && decoded->pointerRead && !decoded->writes && !decoded->unknownWrites &&
             !decoded->requiresNoRedZone && ebpfos::assemblyPointerReadAddress(mutableCall,*decoded))effect=false;
        }
      }
      if(auto *returned=dyn_cast<ReturnInst>(&instruction))if(auto *value=returned->getReturnValue())
        {SmallPtrSet<const Value *,32> seen;effect|=escaped || !value->getType()->isIntegerTy() || undefined(value,seen);}
      // Private, non-escaping stack construction is not a shared-state
      // effect. Its writes still participate in memory dependence below.
      if(auto *store=dyn_cast<StoreInst>(&instruction))if(privateMemory(store->getPointerOperand()))effect=false;
      if(auto *load=dyn_cast<LoadInst>(&instruction))if(privateMemory(load->getPointerOperand()))effect=false;
      if(auto *memory=dyn_cast<MemIntrinsic>(&instruction))if(privateMemory(memory->getRawDest()))effect=false;
      if(effect)effects.insert(i);
    }
    for(auto &block:function) {
      auto *terminator=block.getTerminator();
      if(terminator->getNumSuccessors()<2)continue;
      auto *node=post.getNode(&block);auto *end=node?node->getIDom():nullptr;
      for(auto *successor:successors(&block)) {
        auto *runner=post.getNode(successor);std::set<const DomTreeNodeBase<BasicBlock> *> seen;
        while(runner && runner!=end && seen.insert(runner).second) {
          if(auto *controlled=runner->getBlock())for(auto &instruction:*controlled)
            if(auto id=ids.find(&instruction);id!=ids.end())add(terminator,id->second,true);
          runner=runner->getIDom();
        }
      }
    }
    // Native register/frame assembly can observe a frame change without an
    // explicit pointer operand. Do not classify that assembly as unaffected.
    for(unsigned i=0;i<nodes.size();++i)if(isa<AllocaInst>(nodes[i]))
      for(unsigned j=0;j<nodes.size();++j)if(auto *call=dyn_cast<CallBase>(nodes[j])) {
        auto *target=call->getCalledFunction();
        bool frame=memoryBehavior.behavior(*call)&SourceMemory::Frame;
        if(target && target->isIntrinsic())switch(target->getIntrinsicID()) {
          case Intrinsic::read_register:case Intrinsic::frameaddress:case Intrinsic::returnaddress:
          case Intrinsic::stacksave:case Intrinsic::stackrestore:frame=true;break;
          default:break;
        }
        if(frame)memoryUsers[i].push_back(j);
      }
    // A changed write can affect subsequent reads and calls even without an
    // SSA edge. BasicAA removes only proved non-aliasing memory dependencies.
    DominatorTree dominance(function);TargetLibraryInfoImpl impl(Triple(function.getParent()->getTargetTriple()));
    TargetLibraryInfo library(impl);AssumptionCache assumptions(function);
    BasicAAResult basic(function.getParent()->getDataLayout(),function,library,assumptions,&dominance);
    AAResults aliases(library);aliases.addAAResult(basic);
    // For ordinary loads, MemorySSA supplies writes that can actually reach
    // the read. Stop at an exact, full overwrite; a preceding write cannot
    // affect that read merely because it is reachable in the CFG. Partial,
    // conditional and may-alias writes retain the older alternatives.
    MemorySSA memory(function,&aliases,&dominance);
    for(unsigned j=0;j<nodes.size();++j)if(auto *load=dyn_cast<LoadInst>(nodes[j])) {
      if(load->isAtomic() || load->isVolatile())continue;
      auto *access=memory.getMemoryAccess(load);if(!access)continue;
      auto location=MemoryLocation::get(load);
      SmallPtrSet<MemoryAccess *,32> seen;std::vector<MemoryAccess *> todo{access->getDefiningAccess()};
      SmallPtrSet<const StoreInst *,4> sources;bool complete=true;
      while(!todo.empty()) {
        auto *item=todo.back();todo.pop_back();if(!seen.insert(item).second)continue;
        if(memory.isLiveOnEntryDef(item)) {complete=false;continue;}
        if(auto *phi=dyn_cast<MemoryPhi>(item)) {for(auto &incoming:phi->incoming_values())todo.push_back(cast<MemoryAccess>(incoming.get()));continue;}
        auto *definition=dyn_cast<MemoryDef>(item);if(!definition)continue;
        auto *write=definition->getMemoryInst();
        if(memoryBehavior.writes(write) && isModSet(aliases.getModRefInfo(write,location))) {
          auto id=ids.find(write);if(id!=ids.end())memoryUsers[id->second].push_back(j);
          if(auto *store=dyn_cast<StoreInst>(write)) {
            auto destination=MemoryLocation::get(store);
            if(!store->isAtomic() && !store->isVolatile() && destination.Size.isPrecise() && location.Size.isPrecise() && destination.Size==location.Size &&
                aliases.alias(destination,location)==AliasResult::MustAlias) {sources.insert(store);continue;}
          }
          complete=false;
        }
        todo.push_back(definition->getDefiningAccess());
      }
      if(complete && sources.size()==1)reachingStores[load]=*sources.begin();
    }
    for(unsigned i=0;i<nodes.size();++i)if(memoryBehavior.writes(nodes[i]))
      for(unsigned j=0;j<nodes.size();++j)if(memoryBehavior.observes(nodes[j])) {
        if(auto *load=dyn_cast<LoadInst>(nodes[j]))if(!load->isAtomic() && !load->isVolatile())continue;
        if(!isPotentiallyReachable(nodes[i]->getNextNode()?nodes[i]->getNextNode():nodes[i],nodes[j],nullptr,&dominance))continue;
        auto location=MemoryLocation::getOrNone(nodes[j]);
        // Publishing a pointer can expose the pointed-to object, not only
        // the pointer cell being written. Its destination cannot disprove
        // a dependency on preceding object construction.
        if(auto *store=dyn_cast<StoreInst>(nodes[j]))if(store->getValueOperand()->getType()->isPointerTy())location=std::nullopt;
        if(location && !isModSet(aliases.getModRefInfo(nodes[i],*location)))continue;
        if(auto *call=dyn_cast<CallBase>(nodes[j])) {
          bool implicit=memoryBehavior.behavior(*call)&SourceMemory::Frame;
          if(!implicit)if(auto written=MemoryLocation::getOrNone(nodes[i]);written && !isRefSet(aliases.getModRefInfo(call,*written)))continue;
        }
        memoryUsers[i].push_back(j);
      }
    memoryInputs.resize(nodes.size());
    for(unsigned i=0;i<nodes.size();++i)for(auto j:memoryUsers[i])memoryInputs[j].push_back(i);
  }
  std::string local(const Value *value,const Function &owner) const {
    if(auto *argument=dyn_cast<Argument>(value))return "arg:"+std::to_string(argument->getArgNo())+":"+codeType(value->getType());
    if(auto *instruction=dyn_cast<Instruction>(value)) {
      unsigned id=0;for(auto &item:instructions(owner))if(!ignored(item)) {if(&item==instruction)break;++id;}
      return "node:"+std::to_string(id);
    }
    if(auto *block=dyn_cast<BasicBlock>(value)) {
      unsigned id=0;for(auto &item:owner) {if(&item==block)break;++id;}return "block:"+std::to_string(id);
    }
    if(auto *constant=dyn_cast<Constant>(value))return source::codeConstant(constant);
    std::string result;raw_string_ostream out(result);value->printAsOperand(out,true);return result;
  }
  std::string symbol(const GlobalValue *root) {
    if(auto found=symbolCache.find(root);found!=symbolCache.end())return found->second;
    std::set<const GlobalValue *> seen;std::vector<const Value *> pending{root};
    std::map<std::string,std::string> records;
    while(!pending.empty()) {
      auto *value=pending.back();pending.pop_back();
      auto *global=dyn_cast<GlobalValue>(value);
      if(!global) {if(auto *constant=dyn_cast<Constant>(value))for(auto &operand:constant->operands())pending.push_back(operand);continue;}
      if(!seen.insert(global).second)continue;
      std::string record;raw_string_ostream out(record);
      if(auto *target=dyn_cast<Function>(global)) {
        if(target->isIntrinsic()) {out<<codeType(target->getFunctionType());}
        else {
          out<<interface(*const_cast<Function *>(target));
          for(auto &instruction:instructions(target))if(!ignored(instruction)) {
            out<<shape(instruction)<<":";
            for(auto &operand:instruction.operands()) {out<<local(operand,*target)<<";";if(isa<Constant>(operand))pending.push_back(operand);}
          }
        }
      } else if(auto *storage=dyn_cast<GlobalVariable>(global)) {
        out<<codeType(storage->getValueType())<<":"<<storage->isConstant()<<":"<<unsigned(storage->getLinkage())<<":"<<storage->getAddressSpace()<<":"<<unsigned(storage->getThreadLocalMode())<<":"
          <<storage->getAlign().valueOrOne().value()<<":"<<storage->getSection()<<":"<<unsigned(storage->getVisibility());
        if(storage->hasInitializer()) {out<<source::codeConstant(storage->getInitializer());pending.push_back(storage->getInitializer());}
        // Source storage can change while its physical IR layout stays the
        // same (field names, pointer tags or overlapping views). Such a
        // reference is changed and must reach the existing field resolver.
        source::Reader reader(*const_cast<Module *>(storage->getParent()));
        SmallVector<DIGlobalVariableExpression *,4> declarations;storage->getDebugInfo(declarations);
        for(auto *declaration:declarations) {
          auto *type=declaration->getVariable()->getType();SmallPtrSet<DIType *,16> active;json::Array details;
          out<<source::sharedType(type,active);active.clear();reader.overlapTypes(type,"",details,active,false,false);out<<json::Value(std::move(details));
        }
      } else if(auto *alias=dyn_cast<GlobalAlias>(global)) {
        out<<"alias:"<<codeType(alias->getValueType())<<":"<<source::codeConstant(alias->getAliasee());pending.push_back(alias->getAliasee());
      } else if(auto *indirect=dyn_cast<GlobalIFunc>(global)) {
        out<<"ifunc:"<<codeType(indirect->getValueType())<<":"<<source::codeConstant(indirect->getResolver());pending.push_back(indirect->getResolver());
      } else {out<<"unresolved_symbol:"<<global->getName();}
      records[global->getName().str()]=std::move(record);
    }
    std::string definition=function.getParent()->getModuleInlineAsm();
    for(auto &entry:records)definition+=entry.first+":"+entry.second;
    return symbolCache[root]=definition;
  }
  std::string constant(const Value *value) {
    std::string result=local(value,function);std::vector<const Value *> todo{value};std::set<const Value *> seen;
    while(!todo.empty()) {
      auto *item=todo.back();todo.pop_back();if(!seen.insert(item).second)continue;
      if(auto *global=dyn_cast<GlobalValue>(item))result+=";source="+symbol(global);
      else if(auto *constant=dyn_cast<Constant>(item))for(auto &operand:constant->operands())todo.push_back(operand);
    }
    return result;
  }
};

struct Slice {
  Graph &old,&candidate;
  std::vector<int> forward,reverse;
  std::vector<bool> a,b,executionA,executionB,memoryA,memoryB,seedA,seedB;
  DenseMap<const BasicBlock *,const BasicBlock *> blockMap;
  DenseMap<const Instruction *,std::string> identitiesA,identitiesB;
  bool resourceLimit=false;
  Slice(Graph &old,Graph &candidate):old(old),candidate(candidate),forward(old.nodes.size(),-1),reverse(candidate.nodes.size(),-1),
    a(old.nodes.size()),b(candidate.nodes.size()),executionA(a.size()),executionB(b.size()),memoryA(a.size()),memoryB(b.size()) {
    size_t n=a.size(),m=b.size();
    // A compiler work limit refuses analysis; it never bounds execution.
    if((n+1)>16000000/(m+1)) {resourceLimit=true;return;}
    std::unordered_map<std::string,unsigned> operations;
    auto intern=[&](const std::string &operation) {return operations.emplace(operation,operations.size()).first->second;};
    std::vector<unsigned> keysA,keysB;for(auto &operation:old.shapes)keysA.push_back(intern(operation));
    for(auto &operation:candidate.shapes)keysB.push_back(intern(operation));
    std::vector<unsigned> table((n+1)*(m+1));
    for(size_t i=n;i-->0;)for(size_t j=m;j-->0;)
      table[i*(m+1)+j]=keysA[i]==keysB[j]?1+table[(i+1)*(m+1)+j+1]:
        std::max(table[(i+1)*(m+1)+j],table[i*(m+1)+j+1]);
    size_t i=0,j=0;
    while(i<n && j<m) {
      if(keysA[i]==keysB[j]) {forward[i]=j;reverse[j]=i;++i;++j;}
      else if(table[(i+1)*(m+1)+j]>=table[i*(m+1)+j+1])++i;else ++j;
    }
    for(i=0;i<n;++i) {
      identitiesA[old.nodes[i]]="old:"+std::to_string(i);
      if(forward[i]<0)continue;
      auto *before=old.nodes[i]->getParent(),*after=candidate.nodes[forward[i]]->getParent();
      auto found=blockMap.find(before);if(found==blockMap.end())blockMap[before]=after;else if(found->second!=after)found->second=nullptr;
    }
    for(j=0;j<m;++j)identitiesB[candidate.nodes[j]]=reverse[j]<0?"new:"+std::to_string(j):"old:"+std::to_string(reverse[j]);
    for(i=0;i<n;++i) {
      int matched=forward[i];
      if(matched<0) {a[i]=true;continue;}
      auto *left=old.nodes[i],*right=candidate.nodes[matched];bool same=left->getNumOperands()==right->getNumOperands();
      if(same)for(unsigned k=0;k<left->getNumOperands();++k)if(!sameOperand(left->getOperand(k),right->getOperand(k))) {same=false;break;}
      if(!same)a[i]=b[matched]=true;
    }
    for(j=0;j<m;++j)if(reverse[j]<0)b[j]=true;
    // Control dependence can change even when an instruction itself matches.
    for(i=0;i<n;++i)if(forward[i]>=0) {
      std::set<unsigned> mapped;bool valid=true;
      for(auto controller:old.controls[i]) {if(forward[controller]<0)valid=false;else mapped.insert(forward[controller]);}
      if(!valid || mapped!=candidate.controls[forward[i]]) {a[i]=b[forward[i]]=true;executionA[i]=executionB[forward[i]]=true;}
    }
    seedA=a;seedB=b;
    bool changed=true;
    while(changed) {
      changed=false;
      auto mark=[&](std::vector<bool> &set,unsigned index) {if(!set[index]) {set[index]=true;changed=true;}};
      for(i=0;i<n;++i)if(a[i]) {
        if(forward[i]>=0) {mark(b,forward[i]);if(memoryA[i] && !memoryB[forward[i]]) {memoryB[forward[i]]=true;changed=true;}}
        for(auto user:old.users[i]) {mark(a,user);if(memoryA[i] && !memoryA[user]) {memoryA[user]=true;changed=true;}}
        for(auto user:old.memoryUsers[i]) {if(!memoryA[user]) {memoryA[user]=true;changed=true;}mark(a,user);}
        for(auto user:old.controlUsers[i]) {executionA[user]=true;if(memoryA[i] && !memoryA[user]) {memoryA[user]=true;changed=true;}mark(a,user);}
      }
      for(j=0;j<m;++j)if(b[j]) {
        if(reverse[j]>=0) {mark(a,reverse[j]);if(memoryB[j] && !memoryA[reverse[j]]) {memoryA[reverse[j]]=true;changed=true;}}
        for(auto user:candidate.users[j]) {mark(b,user);if(memoryB[j] && !memoryB[user]) {memoryB[user]=true;changed=true;}}
        for(auto user:candidate.memoryUsers[j]) {if(!memoryB[user]) {memoryB[user]=true;changed=true;}mark(b,user);}
        for(auto user:candidate.controlUsers[j]) {executionB[user]=true;if(memoryB[j] && !memoryB[user]) {memoryB[user]=true;changed=true;}mark(b,user);}
      }
    }
  }
  bool sameOperand(const Value *left,const Value *right) {
    if(codeType(left->getType())!=codeType(right->getType()))return false;
    if(auto *instruction=dyn_cast<Instruction>(left)) {
      auto *other=dyn_cast<Instruction>(right);return other && forward[old.ids.lookup(instruction)]==int(candidate.ids.lookup(other));
    }
    if(auto *block=dyn_cast<BasicBlock>(left))return blockMap.lookup(block)==right;
    if(auto *argument=dyn_cast<Argument>(left)) {auto *other=dyn_cast<Argument>(right);return other && argument->getArgNo()==other->getArgNo();}
    return old.constant(left)==candidate.constant(right);
  }
};

inline bool effectAffected(Graph &graph,unsigned index,const std::vector<bool> &affected,
                           const std::vector<bool> &seed,const std::vector<bool> &execution) {
  if(!affected[index])return false;
  // A call's internal reads may affect its result, which remains tainted.
  // The call effect itself changes only with its target, arguments or
  // execution. An unchanged direct native call needs no internal description.
  if(isa<CallBase>(graph.nodes[index]) && !seed[index] && !execution[index]) {
    for(auto &operand:graph.nodes[index]->operands())if(auto *value=dyn_cast<Instruction>(operand.get()))
      if(affected[graph.ids.lookup(value)])return true;
    return false;
  }
  return true;
}

struct Resolved {
  json::Value description=nullptr;
  json::Value obligations=nullptr;
  bool complete=false;
};
inline Resolved resolve(Graph &graph,unsigned index,const DenseMap<const Instruction *,std::string> &identities,bool primitives,const std::vector<bool> &affected) {
  source::Reader reader(*graph.function.getParent(),{graph.function.getName().str(),true,primitives,{},{},{},{}});
  SmallPtrSet<const Instruction *,32> selected;selected.insert(graph.nodes[index]);
  reader.callContracts=true;
  SmallPtrSet<const Value *,32> seen;std::vector<const Value *> pending;
  for(auto &operand:graph.nodes[index]->operands())pending.push_back(operand);
  while(!pending.empty()) {
    auto *value=pending.back();pending.pop_back();if(!seen.insert(value).second)continue;
    if(auto *instruction=dyn_cast<Instruction>(value)) {
      if(isa<LoadInst>(instruction) || isa<PHINode>(instruction) ||
          (isa<CallBase>(instruction) && affected[graph.ids.lookup(instruction)]))selected.insert(instruction);
      if(isa<PHINode>(instruction) || isa<BranchInst>(instruction))
        for(auto controller:graph.controls[graph.ids.lookup(instruction)]) {
          selected.insert(graph.nodes[controller]);for(auto &operand:graph.nodes[controller]->operands())pending.push_back(operand);
        }
      if(auto *phi=dyn_cast<PHINode>(instruction))for(auto *block:phi->blocks()) {
        auto *terminator=block->getTerminator();selected.insert(terminator);
        for(auto &operand:terminator->operands())pending.push_back(operand);
      }
      for(auto &operand:instruction->operands())pending.push_back(operand);
    }
  }
  reader.selectedFunction=&graph.function;reader.selectedInstructions=&selected;reader.canonicalIdentities=&identities;
  auto report=reader.report(graph.function);bool complete=report.getBoolean("complete").value_or(false);
  auto *definitions=report.getObject("definitions");auto *entry=definitions?definitions->getObject("$entry"):nullptr;
  json::Array events;
  if(entry)if(auto *blocks=entry->getArray("blocks"))for(auto &block:*blocks)
    if(auto *items=block.getAsObject()->getArray("events"))for(auto &event:*items) {
      if(auto *record=event.getAsObject();record && record->getString("kind")=="call")if(auto callee=record->getString("callee"))
        if(auto *target=graph.function.getParent()->getFunction(*callee))(*record)["callee_source"]=graph.symbol(target);
      events.push_back(event);
    }
  // CFG/matching is checked by the dependence slice. Bindings and the actual
  // resolved instruction retain the existing source comparison unchanged.
  if(entry)entry->erase("blocks");
  report.erase("complete");auto *unresolved=report.get("unresolved");json::Value obligations=unresolved?*unresolved:json::Value(json::Array{});report.erase("unresolved");
  json::Array context;
  DominatorTree dominance(graph.function);
  for(auto other:graph.effects) {
    if(other==index)continue;
    auto *instruction=graph.nodes[other];
    bool protocol=isa<FenceInst>(instruction) || isa<AtomicRMWInst>(instruction) || isa<AtomicCmpXchgInst>(instruction);
    if(auto *call=dyn_cast<CallBase>(instruction))protocol=true;
    if(auto *load=dyn_cast<LoadInst>(instruction))protocol|=load->isAtomic() || load->isVolatile();
    if(auto *store=dyn_cast<StoreInst>(instruction))protocol|=store->isAtomic() || store->isVolatile();
    if(!protocol || !isPotentiallyReachable(instruction,graph.nodes[index],nullptr,&dominance))continue;
    context.push_back(json::Object{{"operation",identities.lookup(instruction)},
      {"may_follow",isPotentiallyReachable(graph.nodes[index],instruction,nullptr,&dominance)}});
  }
  return {json::Object{{"effect",std::move(events)},{"source",std::move(report)},{"context",std::move(context)}},std::move(obligations),complete};
}
inline bool ordinary(const Instruction *instruction) {
  if(auto *store=dyn_cast<StoreInst>(instruction))return !store->isAtomic() && !store->isVolatile() && store->getValueOperand()->getType()->isIntegerTy();
  if(auto *memory=dyn_cast<MemIntrinsic>(instruction))return !memory->isVolatile();
  return false;
}

inline bool executionCanNarrow(const Instruction *instruction) {
  if(ordinary(instruction))return true;
  auto *call=dyn_cast<CallBase>(instruction);auto *target=call?call->getCalledFunction():nullptr;
  return target && !target->isIntrinsic() && source::protocolFamilies(target->getName()).empty();
}

// Resolve a changed read's value source only when every reaching memory path
// ends at the same full store. Retain the existing typed read and write
// descriptions; their exact input values must match. Unknown native writes,
// partial writes, initial memory and recursive read-from chains stay unknown.
inline Resolved resolveMemory(Graph &graph,unsigned index,const DenseMap<const Instruction *,std::string> &identities,
                              bool primitives,const std::vector<bool> &affected,const std::vector<bool> &tainted,
                              std::set<unsigned> &active,std::map<unsigned,Resolved> &cache) {
  if(auto found=cache.find(index);found!=cache.end())return found->second;
  if(!active.insert(index).second)return {nullptr,json::Array{"recursive_memory_dependency"},false};
  auto result=resolve(graph,index,identities,primitives,affected);json::Array reads;
  auto unresolved=[&](StringRef reason) {result.complete=false;auto *items=result.obligations.getAsArray();if(items)items->push_back(reason);};
  auto implicit=[&](unsigned id) {for(auto source:graph.memoryInputs[id])if(affected[source])return true;return false;};
  if(tainted[index]) {
    auto *call=dyn_cast<CallBase>(graph.nodes[index]);
    if(!(isa<StoreInst>(graph.nodes[index]) && ordinary(graph.nodes[index])) && !(call && call->getCalledFunction() && !call->getCalledFunction()->isIntrinsic()))
      unresolved("unsupported_memory_observer");
    if(isa<StoreInst>(graph.nodes[index]) && implicit(index))unresolved("published_memory_dependency");
  }
  std::set<unsigned> seen;std::vector<unsigned> todo;
  auto inputs=[&](unsigned id) {
    for(auto &operand:graph.nodes[id]->operands())if(auto *instruction=dyn_cast<Instruction>(operand.get()))
      if(auto found=graph.ids.find(instruction);found!=graph.ids.end())todo.push_back(found->second);
    for(auto controller:graph.controls[id])todo.push_back(controller);
  };
  inputs(index);
  while(!todo.empty()) {
    auto id=todo.back();todo.pop_back();if(!seen.insert(id).second)continue;
    auto *instruction=graph.nodes[id];inputs(id);
    if(!tainted[id])continue;
    if(auto *load=dyn_cast<LoadInst>(instruction)) {
      auto *store=graph.reachingStores.lookup(load);
      if(!store) {unresolved("read_without_unique_full_store");continue;}
      unsigned writer=graph.ids.lookup(store);
      json::Object origin{{"read",identities.lookup(load)},{"write",identities.lookup(store)}};
      if(affected[writer]) {
        auto source=resolveMemory(graph,writer,identities,primitives,affected,tainted,active,cache);
        if(!source.complete) {result.complete=false;for(auto &issue:*source.obligations.getAsArray())result.obligations.getAsArray()->push_back(issue);}
        // Equal ranges do not make two observed input words equal. Force
        // exact source-value comparison, even under a declared range extension.
        if(auto *description=source.description.getAsObject())if(auto *effects=description->getArray("effect"))
          for(auto &effect:*effects)if(auto *event=effect.getAsObject();event && event->getString("kind")=="write")(*event)["range_independent"]=false;
        origin["source"]=std::move(source.description);
      }
      reads.push_back(std::move(origin));
    } else if(isa<CallBase>(instruction) || isa<AtomicRMWInst>(instruction) || isa<AtomicCmpXchgInst>(instruction)) {
      if(implicit(id))unresolved("opaque_memory_result");
    }
  }
  if(auto *description=result.description.getAsObject())(*description)["memory_reads"]=std::move(reads);
  active.erase(index);cache[index]=result;return result;
}

inline Resolved resolveEffect(Graph &graph,unsigned index,const DenseMap<const Instruction *,std::string> &identities,
                              bool primitives,const std::vector<bool> &affected,const std::vector<bool> &tainted,std::map<unsigned,Resolved> &cache) {
  if(!tainted[index])return resolve(graph,index,identities,primitives,affected);
  std::set<unsigned> active;return resolveMemory(graph,index,identities,primitives,affected,tainted,active,cache);
}

inline json::Object identicalUnit(Module &module,StringRef name,const json::Value &extensions=nullptr) {
  auto *root=module.getFunction(name);
  if(!root)root=ebpfos::native_set::materializeNativeAlias(module,name);
  if(!root || root->isDeclaration())return json::Object{{"allowed",false},{"checkable",false},
    {"reason","source_definition_unavailable"},{"differences",json::Array{}}};
  ContractComparison declarations;
  if(!declarations.declarations(extensions))return json::Object{{"allowed",false},{"checkable",false},
    {"reason","invalid_effect_extension"},{"differences",json::Array{}}};
  return json::Object{{"allowed",true},{"checkable",true},{"reason","differential_effects_within_contract"},
    {"differences",json::Array{}},{"identical_ir",true},{"affected_old_effects",0},{"affected_new_effects",0}};
}

// E records a verification premise, not a change to the native source. Only
// recognize the complete, function-only protocol declaration emitted by the
// source compiler. Unknown, mixed, partial and type-level contracts stay in
// the comparison. Nothing in the supplied source or emitted program is edited.
inline bool protocolRecord(const Function &function) {
  auto *record=function.getMetadata("ebpfos.verifier.scope");
  auto *scope=function.getSubprogram();
  if(function.isDeclaration() || !record || record->getNumOperands()!=1 ||
      !scope || !scope->isDistinct())return false;
  auto *option=dyn_cast_or_null<MDString>(record->getOperand(0));
  auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations());
  if(!option || option->getString()!="E" || !annotations ||
      annotations->getNumOperands()!=1)return false;
  auto *tag=dyn_cast_or_null<MDNode>(annotations->getOperand(0));
  if(!tag || tag->getNumOperands()!=2)return false;
  auto *kind=dyn_cast_or_null<MDString>(tag->getOperand(0));
  auto *value=dyn_cast_or_null<MDString>(tag->getOperand(1));
  return kind && value && kind->getString()=="btf_decl_tag" &&
      value->getString()=="loop:kernel_protocol";
}

inline std::string protocolComparisonCopy(MemoryBufferRef source) {
  LLVMContext context;SMDiagnostic diagnostic;
  auto copy=parseIR(source,diagnostic,context);
  if(!copy)return {};
  copy->setModuleIdentifier("source-effects-comparison");
  for(auto &function:*copy)if(protocolRecord(function)) {
    auto *scope=function.getSubprogram();
    auto *annotations=scope->getRawAnnotations();
    for(unsigned i=0;i<scope->getNumOperands();++i)
      if(scope->getOperand(i)==annotations)scope->replaceOperandWith(i,nullptr);
    // The compiler's scope rebase materializes an empty retained-node list.
    // It carries the same information as the original absent list.
    if(scope->getRetainedNodes().empty())scope->replaceRetainedNodes(DINodeArray());
    function.setMetadata("ebpfos.verifier.scope",nullptr);
  }
  // Debug-scope rebasing also uniques source locations. Their storage identity
  // is not an instruction change; retain coordinates, scopes, inlining chains
  // and the implicit-code bit when comparing their values.
  DenseMap<const DILocation *,DILocation *> locations;
  bool valid=true;
  auto location=[&](const DILocation *old) -> DILocation * {
    SmallVector<const DILocation *,8> chain;SmallPtrSet<const DILocation *,8> active;
    auto *next=old;
    while(next && !locations.count(next)) {
      if(!active.insert(next).second){valid=false;return nullptr;}
      chain.push_back(next);next=next->getInlinedAt();
    }
    auto *value=next ? locations.lookup(next) : nullptr;
    for(auto *item:llvm::reverse(chain)) {
      value=DILocation::get(context,item->getLine(),item->getColumn(),item->getScope(),
                            value,item->isImplicitCode());
      locations[item]=value;
    }
    return value;
  };
  for(auto &function:*copy)for(auto &instruction:instructions(function))
    if(auto where=instruction.getDebugLoc())instruction.setDebugLoc(DebugLoc(location(where.get())));
  if(!valid)return {};
  // Rebasing a debug scope can duplicate literal loop hints as distinct
  // tuples. Keep every hint value and every scope-bearing operand, while
  // giving equivalent literal hints their usual uniqued representation.
  for(auto &function:*copy)for(auto &instruction:instructions(function)) {
    auto *loop=instruction.getMetadata(LLVMContext::MD_loop);
    if(!loop || !loop->isDistinct() || !loop->getNumOperands() ||
        loop->getOperand(0)!=loop)continue;
    for(unsigned i=1;i<loop->getNumOperands();++i) {
      if(auto *where=dyn_cast_or_null<DILocation>(loop->getOperand(i))) {
        loop->replaceOperandWith(i,location(where));continue;
      }
      auto *hint=dyn_cast_or_null<MDTuple>(loop->getOperand(i));
      auto *tag=hint && hint->getNumOperands() ? dyn_cast_or_null<MDString>(hint->getOperand(0)) : nullptr;
      if(!tag || !tag->getString().starts_with("llvm.loop."))continue;
      SmallVector<Metadata *,4> values;bool literal=true;
      for(const auto &operand:hint->operands()) {
        values.push_back(operand.get());literal &= !isa_and_nonnull<MDNode>(operand.get());
      }
      if(literal)loop->replaceOperandWith(i,MDTuple::get(context,values));
    }
  }
  if(!valid)return {};
  std::string text;raw_string_ostream stream(text);copy->print(stream,nullptr);
  return text;
}

// Batch callers parse each module once and reuse the same comparison.
inline json::Object compareFunctions(Module &moduleA,Module &moduleB,
    Function &functionA,Function &functionB,bool primitives=false,
    const json::Value &extensions=nullptr) {
  auto refuse=[](StringRef reason,bool checkable=false) {return json::Object{{"allowed",false},{"checkable",checkable},{"reason",reason},{"differences",json::Array{}}};};
  if(moduleA.getTargetTriple()!=moduleB.getTargetTriple() || moduleA.getDataLayoutStr()!=moduleB.getDataLayoutStr() ||
      json::Value(interface(functionA))!=json::Value(interface(functionB)))return refuse("source_interface_differs",true);
  ContractComparison declarations;
  if(!declarations.declarations(extensions))return refuse("invalid_effect_extension");
  Graph old(functionA),candidate(functionB);Slice slice(old,candidate);
  if(slice.resourceLimit)return refuse("ir_matching_work_limit");
  std::map<unsigned,Resolved> original,updated;
  auto getOld=[&](unsigned index)->Resolved & {auto found=original.find(index);if(found==original.end())found=original.emplace(index,resolveEffect(old,index,slice.identitiesA,primitives,slice.a,slice.memoryA,original)).first;return found->second;};
  json::Array decisions;bool checkable=true,allowed=true,extended=false;unsigned affectedA=0,affectedB=0,checked=0;
  for(auto i:old.effects)if(effectAffected(old,i,slice.a,slice.seedA,slice.executionA)) {
    ++affectedA;
    auto &effect=getOld(i);
    if(!effect.complete) {checkable=allowed=false;decisions.push_back(json::Object{{"side","original"},{"instruction",i},{"operation",old.nodes[i]->getOpcodeName()},{"reason",slice.memoryA[i]?"affected_memory_dependency_unresolved":"unresolved_affected_effect"},{"obligations",effect.obligations}});}
    if(slice.forward[i]<0 && !ordinary(old.nodes[i])) {allowed=false;decisions.push_back(json::Object{{"side","original"},{"instruction",i},{"reason","protocol_or_call_removed"}});}
  }
  for(auto j:candidate.effects)if(effectAffected(candidate,j,slice.b,slice.seedB,slice.executionB)) {
    ++affectedB;
    if(slice.reverse[j]<0 && !ordinary(candidate.nodes[j])) {allowed=false;decisions.push_back(json::Object{{"side","candidate"},{"instruction",j},{"reason","protocol_or_call_added"}});continue;}
    auto found=updated.find(j);if(found==updated.end())found=updated.emplace(j,resolveEffect(candidate,j,slice.identitiesB,primitives,slice.b,slice.memoryB,updated)).first;
    auto &effect=found->second;
    if(!effect.complete) {checkable=allowed=false;decisions.push_back(json::Object{{"side","candidate"},{"instruction",j},{"operation",candidate.nodes[j]->getOpcodeName()},{"reason",slice.memoryB[j]?"affected_memory_dependency_unresolved":"unresolved_affected_effect"},{"obligations",effect.obligations}});continue;}
    if(slice.executionB[j] && !executionCanNarrow(candidate.nodes[j])) {allowed=false;decisions.push_back(json::Object{{"side","candidate"},{"instruction",j},{"reason","protocol_or_call_execution_differs"}});continue;}
    bool covered=false;bool unresolved=false;
    for(auto i:old.effects) {
      if(old.shapes[i]!=candidate.shapes[j])continue;
      if(!ordinary(candidate.nodes[j]) && int(i)!=slice.reverse[j])continue;
      auto &previous=getOld(i);if(!previous.complete) {unresolved=true;continue;}
      ContractComparison comparison;comparison.shared=true;comparison.extensions=declarations.extensions;
      comparison.compare(previous.description,effect.description,"/instructions/"+std::to_string(i));
      if(comparison.differences.empty()) {covered=true;extended|=comparison.extended;checked+=comparison.checked;break;}
    }
    if(!covered) {allowed=false;checkable&=!unresolved;decisions.push_back(json::Object{{"side","candidate"},{"instruction",j},{"reason",unresolved?"original_coverage_unresolved":"affected_effect_not_covered"}});}
  }
  return json::Object{{"allowed",allowed},{"checkable",checkable},{"reason",allowed?"differential_effects_within_contract":checkable?"affected_effects_differ":"unresolved_affected_effects"},
    {"differences",std::move(decisions)},{"extension_used",allowed && extended},{"checked_write_ranges",checked},{"changed_or_dependent_old",int64_t(std::count(slice.a.begin(),slice.a.end(),true))},
    {"changed_or_dependent_new",int64_t(std::count(slice.b.begin(),slice.b.end(),true))},
    {"affected_old_effects",affectedA},{"affected_new_effects",affectedB},
    {"unaffected_old_effects",int64_t(old.effects.size()-affectedA)},{"unaffected_new_effects",int64_t(candidate.effects.size()-affectedB)}};
}

inline json::Object compare(const json::Value &before,const json::Value &after,const json::Value &extensions) {
  auto refuse=[](StringRef reason,bool checkable=false) {return json::Object{{"allowed",false},{"checkable",checkable},{"reason",reason},{"differences",json::Array{}}};};
  auto *a=before.getAsObject(),*b=after.getAsObject();
  if(!a || !b || a->getInteger("format")!=2 || b->getInteger("format")!=2 ||
      a->getString("comparison")!="differential-shared-state" || b->getString("comparison")!="differential-shared-state")return refuse("unsupported_effect_format");
  auto irA=a->getString("ir"),irB=b->getString("ir"),nameA=a->getString("function"),nameB=b->getString("function");
  if(!irA || !irB || !nameA || !nameB || a->getBoolean("linux_primitives")!=b->getBoolean("linux_primitives"))return refuse("source_interface_differs");
  std::vector<char> bytesA,bytesB;
  if(auto error=decodeBase64(*irA,bytesA)) {consumeError(std::move(error));return refuse("invalid_source_ir");}
  if(auto error=decodeBase64(*irB,bytesB)) {consumeError(std::move(error));return refuse("invalid_source_ir");}
  if(bytesA.empty() || bytesB.empty())return refuse("invalid_source_ir");
  LLVMContext contextA,contextB;SMDiagnostic diagnostic;
  auto bufferA=MemoryBuffer::getMemBufferCopy(StringRef(bytesA.data(),bytesA.size()),"original");
  auto bufferB=MemoryBuffer::getMemBufferCopy(StringRef(bytesB.data(),bytesB.size()),"candidate");
  auto moduleA=parseIR(bufferA->getMemBufferRef(),diagnostic,contextA);
  if(moduleA && *irA==*irB && *nameA==*nameB) {
    return identicalUnit(*moduleA,*nameA,extensions);
  }
  auto moduleB=parseIR(bufferB->getMemBufferRef(),diagnostic,contextB);
  if(!moduleA || !moduleB)return refuse("invalid_source_ir");
  auto *functionA=moduleA->getFunction(*nameA),*functionB=moduleB->getFunction(*nameB);
  if(!functionA || !functionB || functionA->isDeclaration() || functionB->isDeclaration())return refuse("source_definition_unavailable");
  if(*nameA==*nameB && (llvm::any_of(*moduleA,protocolRecord) || llvm::any_of(*moduleB,protocolRecord))) {
    auto original=protocolComparisonCopy(bufferA->getMemBufferRef());
    if(!original.empty() && original==protocolComparisonCopy(bufferB->getMemBufferRef())) {
      auto result=identicalUnit(*moduleA,*nameA,extensions);
      result["identical_ir"]=false;
      result["identical_source_except_protocol_record"]=true;
      result["protocol_progress_proved"]=false;
      return result;
    }
  }
  return compareFunctions(*moduleA,*moduleB,*functionA,*functionB,a->getBoolean("linux_primitives").value_or(false),extensions);
}
} // namespace ebpfos::effects::differential
