// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "memory_call_contracts.h"
#include "exception_paths.h"
#include "../plan/asm_terminal_trap.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "../idioms/image_nonnull_arguments.h"
#include "../idioms/readonly_argument_contracts.h"
#include "llvm/Analysis/InlineCost.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <functional>
#include "llvm/TargetParser/Triple.h"

namespace component_link {
// A writable byte-memory call cannot erase a kernel object's field checks.
// BPF definitions in the linked object have no dynamic interposition.
// Place the actual bound writer in the caller instead. This changes no
// pointer facts: all cloned operations still face ordinary verification.
inline bool typedStorageArgument(llvm::Value *value,bool describedValue=false) {
  using namespace llvm;
  value=getUnderlyingObject(value);
  if(auto *global=dyn_cast<GlobalVariable>(value))return global->getSection()==".ksyms";
  // A loaded/returned pointer can retain an object description even though
  // it is no longer an entry formal or a global address. This only chooses
  // ordinary inlining: it establishes no pointer, NULL or lifetime fact.
  // Inspect these values after input contracts have been composed.
  if(describedValue)if(auto *operation=dyn_cast<Instruction>(value))
    if(auto *description=operation->getMetadata("ebpfos.btf.pointee");
        description && description->getNumOperands()==2) {
      auto *type=mdconst::dyn_extract_or_null<ConstantInt>(description->getOperand(0));
      auto *offset=mdconst::dyn_extract_or_null<ConstantInt>(description->getOperand(1));
      if(type && !type->isZero() && type->getValue().getActiveBits()<=32 &&
          offset && offset->getBitWidth()<=64)return true;
    }
  auto *argument=dyn_cast<Argument>(value);
  auto *scope=argument ? argument->getParent()->getSubprogram():nullptr;
  if(!scope)return false;
  for(DINode *node:scope->getRetainedNodes()) {
    auto *variable=dyn_cast<DILocalVariable>(node);
    if(!variable || variable->getScope()!=scope || variable->getArg()!=argument->getArgNo()+1)continue;
    if(variable->getAnnotations().empty())continue;
    for(const MDOperand &operand:variable->getAnnotations()->operands()) {
      auto *tag=dyn_cast_or_null<MDNode>(operand.get());
      if(!tag || tag->getNumOperands()!=2)continue;
      auto *kind=dyn_cast<MDString>(tag->getOperand(0));
      auto *name=dyn_cast<MDString>(tag->getOperand(1));
      if(kind && kind->getString()=="btf_decl_tag" && name &&
          (name->getString()=="arg:trusted" || name->getString()=="arg:untrusted"))return true;
    }
  }
  return false;
}
// Unannotated complete C pointees also use the ordinary fixed-memory global
// interface, even when no narrower access extent was retained. Keep explicit
// argument/type contracts at their calls rather than erasing them by inlining.
inline llvm::DIType *plainMemoryDebugType(llvm::DIType *type) {
  using namespace llvm;
  SmallPtrSet<DIType *,8> seen;
  while(type && seen.insert(type).second) {
    auto *derived=dyn_cast<DIDerivedType>(type);
    if(!derived)break;
    if(!derived->getAnnotations().empty())return nullptr;
    unsigned tag=derived->getTag();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    type=derived->getBaseType();
  }
  return type;
}
inline llvm::DIDerivedType *sourceMemoryPointer(llvm::Argument &argument,bool allowNonnull=false) {
  using namespace llvm;
  auto *scope=argument.getParent()->getSubprogram();
  if(!scope || !scope->getAnnotations().empty())return nullptr;
  for(DINode *node:scope->getRetainedNodes()) {
    auto *variable=dyn_cast<DILocalVariable>(node);
    if(!variable || variable->getScope()!=scope || variable->getArg()!=argument.getArgNo()+1)continue;
    if(!variable->getAnnotations().empty() &&
        !(allowNonnull && variable->getAnnotations().size()==1 && nonnullMemoryArgument(argument)))return nullptr;
    auto *pointer=dyn_cast_or_null<DIDerivedType>(plainMemoryDebugType(variable->getType()));
    if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        (pointer->getDWARFAddressSpace() && *pointer->getDWARFAddressSpace()))return nullptr;
    if(pointer->getBaseType() && !plainMemoryDebugType(pointer->getBaseType()))return nullptr;
    return pointer;
  }
  return nullptr;
}
inline bool sourceMemoryPointee(llvm::Argument &argument,bool allowNonnull=false) {
  using namespace llvm;
  auto *pointer=sourceMemoryPointer(argument,allowNonnull);
  auto *type=pointer ? plainMemoryDebugType(pointer->getBaseType()):nullptr;
  if(!type || !type->getSizeInBits() || type->getSizeInBits()%8)return false;
  if(isa<DIBasicType>(type))return true;
  auto *record=dyn_cast<DICompositeType>(type);
  return record && !record->isForwardDecl() &&
      (record->getTag()==dwarf::DW_TAG_structure_type || record->getTag()==dwarf::DW_TAG_class_type ||
       record->getTag()==dwarf::DW_TAG_union_type || record->getTag()==dwarf::DW_TAG_array_type);
}
// Inlining must retain a callee's explicit interface obligations. An exact
// non-NULL memory contract may be discharged by the same source proof used
// for checked callers: dominating NULL branches, checked incoming contracts
// and grounded object addresses/joins. Optimization-only attributes do not
// suffice. Other argument or function contracts keep their original call.
inline bool memoryInlineContracts(llvm::CallInst &call,llvm::SmallVectorImpl<unsigned> &checks) {
  using namespace llvm;
  auto *callee=call.getCalledFunction();
  auto *scope=callee ? callee->getSubprogram():nullptr;
  if(!scope)return true;
  if(!scope->getAnnotations().empty())return false;
  std::unique_ptr<DominatorTree> dominance;
  SmallPtrSet<const Argument *,1> inferred;
  ebpfos::ImageNonnullOptions facts;
  // Only explicit checked non-NULL arguments seed this proof. Inferred
  // object roles may disappear when their own body is later inlined.
  for(DINode *node:scope->getRetainedNodes()) {
    auto *variable=dyn_cast<DILocalVariable>(node);
    if(!variable || variable->getScope()!=scope || !variable->getArg() ||
        variable->getArg()>callee->arg_size())continue;
    auto &formal=*callee->getArg(variable->getArg()-1);
    // An inferred object interface describes checks on this same body.
    // Exposing that body preserves every access/publication check without
    // granting the caller its independently verified callee-entry facts.
    // Explicit source profiles and special object contracts stay at the call.
    if(formal.getParent()->getAttributes().hasParamAttr(formal.getArgNo(),"ebpfos.typed.object") && typedStorageArgument(&formal)) {
      for(Metadata *annotation:variable->getAnnotations()->operands()) {
        auto *pair=dyn_cast<MDTuple>(annotation);
        auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)):nullptr;
        auto *value=kind ? dyn_cast<MDString>(pair->getOperand(1)):nullptr;
        if(!kind || !value || kind->getString()!="btf_decl_tag" ||
            (value->getString()!="arg:trusted" && value->getString()!="arg:untrusted" &&
             value->getString()!="arg:nullable"))return false;
      }
      auto *pointer=dyn_cast_or_null<DIDerivedType>(plainMemoryDebugType(variable->getType()));
      if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
          (pointer->getDWARFAddressSpace() && *pointer->getDWARFAddressSpace()) ||
          !plainMemoryDebugType(pointer->getBaseType()))return false;
      continue;
    }
    // A generated tail is read-only transport, not an explicit C parameter
    // contract. Its untrusted memory view grants no caller capability. Recheck
    // every packet-address use before verifying the real body in caller state;
    // the original NULL guard and all memory accesses remain instructions.
    auto signature=scope->getType() ? scope->getType()->getTypeArray() : DITypeRefArray();
    bool packet=callee->hasFnAttribute("ebpfos.scalar-tail") &&
        formal.getArgNo()+1==callee->arg_size() && formal.getType()->isPointerTy() &&
        !formal.getType()->getPointerAddressSpace() && formal.hasNoCaptureAttr() &&
        formal.hasAttribute(Attribute::ReadOnly) && !formal.hasByValAttr() &&
        !formal.hasStructRetAttr() && !formal.hasInAllocaAttr() && !formal.hasPreallocatedAttr() &&
        !formal.hasNonNullAttr() && !formal.getDereferenceableBytes() &&
        !formal.getDereferenceableOrNullBytes() &&
        (variable->getFlags() & DINode::FlagArtificial) &&
        signature.size()==callee->arg_size()+1 &&
        variable->getType()==signature[formal.getArgNo()+1] && variable->getAnnotations().size()==1;
    auto *packetType=dyn_cast_or_null<DIDerivedType>(plainMemoryDebugType(variable->getType()));
    packet=packet && packetType && packetType->getTag()==dwarf::DW_TAG_pointer_type &&
        packetType->getSizeInBits()==64 && !packetType->getBaseType() &&
        (!packetType->getDWARFAddressSpace() || !*packetType->getDWARFAddressSpace());
    if(packet) {
      auto *pair=dyn_cast<MDTuple>(variable->getAnnotations()->getOperand(0));
      auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)):nullptr;
      auto *value=kind ? dyn_cast<MDString>(pair->getOperand(1)):nullptr;
      packet=kind && value && kind->getString()=="btf_decl_tag" &&
          value->getString()=="arg:untrusted" &&
          ebpfos::readonly_arguments::scalarMemoryReads(formal);
    }
    if(packet)continue;
    // Preserve pointer qualifiers even on a different parameter from the
    // memory operand which selected this helper for inlining.
    if(formal.getType()->isPointerTy() && !sourceMemoryPointer(formal,true))return false;
    if(variable->getAnnotations().empty())continue;
    if(variable->getAnnotations().size()!=1 || !nonnullMemoryArgument(formal) ||
        formal.getArgNo()>=call.arg_size())return false;
    if(!dominance)dominance=std::make_unique<DominatorTree>(*call.getFunction());
    Value *actual=call.getArgOperand(formal.getArgNo());
    if(isa<ConstantPointerNull>(actual->stripPointerCasts()))return false;
    if(!ebpfos::sourceNonnullAt(actual,call,*dominance,inferred,facts))
      checks.push_back(formal.getArgNo());
  }
  return true;
}
// Minimum-memory contracts are exposed only after checked object inputs have
// been composed. Early linking retains the ordinary writer behavior.
inline unsigned inlineTypedMemoryWriters(llvm::Module &module,bool includeMinimumMemory=false) {
  using namespace llvm;
  struct Candidate {CallInst *call;SmallVector<unsigned,2> checks;};
  SmallVector<Candidate,16> selected;
  std::unique_ptr<ebpfos::BTF> image;
  unsigned terminal=0;
  bool resolvedTerminal=false;
  auto acyclic=[](Function *root) {
    SmallPtrSet<Function *,16> active,complete;
    std::function<bool(Function *)> visit=[&](Function *function) {
      if(complete.contains(function))return true;
      if(!active.insert(function).second)return false;
      for(Instruction &operation:instructions(function))
        if(auto *call=dyn_cast<CallBase>(&operation))
          if(auto *next=call->getCalledFunction();next && !next->isDeclaration() && !visit(next))return false;
      active.erase(function);complete.insert(function);return true;
    };
    return visit(root);
  };
  for(Function &caller:module)for(Instruction &instruction:instructions(caller)) {
    auto *call=dyn_cast<CallInst>(&instruction);
    auto *callee=call ? call->getCalledFunction():nullptr;
    if(!callee || callee==&caller || callee->isDeclarationForLinker() || callee->getSection()==".ksyms" || callee->isVarArg() ||
        !(callee->hasLocalLinkage() || (!callee->isInterposable() &&
          (callee->isDSOLocal() || Triple(module.getTargetTriple()).isBPF()))) ||
        callee->hasFnAttribute(Attribute::OptimizeNone) || call->isMustTailCall() ||
        call->hasOperandBundles() || call->getCallingConv()!=callee->getCallingConv() ||
        call->getFunctionType()!=callee->getFunctionType() ||
        !isInlineViable(*callee).isSuccess() || !acyclic(callee))continue;
    bool writer=false;
    for(unsigned i=0;i<call->arg_size();++i) {
      if(!call->getArgOperand(i)->getType()->isPointerTy() ||
          call->getArgOperand(i)->getType()->getPointerAddressSpace() ||
          !typedStorageArgument(call->getArgOperand(i),includeMinimumMemory))continue;
      // A compiler-inferred object boundary does not justify a field load's
      // lifetime. When the real provider is retained, expose its operations
      // in the caller instead. Explicit source contracts are still checked
      // by memoryInlineContracts below; no callee-entry facts are imported.
      bool inferredObject=includeMinimumMemory &&
          callee->getAttributes().hasParamAttr(i,"ebpfos.typed.object") &&
          isa<LoadInst>(getUnderlyingObject(call->getArgOperand(i)));
      if(typedStorageArgument(callee->getArg(i)) && !inferredObject)continue;
      if(!inferredObject && !typedStorageArgument(call->getArgOperand(i)) &&
          !sourceMemoryPointer(*callee->getArg(i),true))continue;
      // A retained minimum-memory extent uses the same fixed-memory ABI.
      // Inline its real body too, retaining every typed field check.
      bool suppliedExtent=false,invalidExtent=false,argumentWriter=inferredObject;
      for(StringRef name:{"ebpfos.scalar.writer.extent","ebpfos.record.writer.extent","ebpfos.byte.writer.extent",
                          "ebpfos.required.memory.extent"}) {
        if(name=="ebpfos.required.memory.extent" && !includeMinimumMemory)continue;
        auto attr=callee->getAttributes().getParamAttr(i,name);uint64_t bytes=0;
        if(!attr.isValid())continue;
        suppliedExtent=true;
        bool valid=attr.isStringAttribute() && !attr.getValueAsString().getAsInteger(10,bytes) && bytes;
        argumentWriter |= valid;invalidExtent |= !valid;
      }
      if(!invalidExtent) {
        if(includeMinimumMemory && !suppliedExtent && sourceMemoryPointee(*callee->getArg(i),true))argumentWriter=true;
        writer |= argumentWriter;
      }
    }
    if(!writer)continue;
    Candidate candidate{call,{}};
    if(!memoryInlineContracts(*call,candidate.checks))continue;
    if(!candidate.checks.empty()) {
      // Add an explicit failure edge only after checked input composition.
      // Missing matching-image trap bindings preserve the original boundary.
      if(!includeMinimumMemory)continue;
      if(!resolvedTerminal) {
        if(const char *path=std::getenv("EBPFOS_TYPE_BTF")) {
          image=std::make_unique<ebpfos::BTF>(path);
          terminal=terminalTrapDescriptor(module,*image);
        }
        resolvedTerminal=true;
      }
      if(!terminal)continue;
    }
    selected.push_back(std::move(candidate));
  }
  unsigned count=0;
  SmallPtrSet<Function *,16> failureFunctions;
  for(auto &candidate:selected) {
    CallInst *call=candidate.call;
    auto *callee=call->getCalledFunction();
    SmallPtrSet<Value *,4> guarded;
    for(unsigned index:candidate.checks) {
      Value *actual=call->getArgOperand(index);
      if(!guarded.insert(actual).second)continue;
      IRBuilder<> before(call);
      auto *null=before.CreateICmpEQ(actual,ConstantPointerNull::get(
          cast<PointerType>(actual->getType())),"memory.contract.null");
      auto *end=SplitBlockAndInsertIfThen(null,call,true);
      IRBuilder<> failure(end);failure.SetCurrentDebugLocation(call->getDebugLoc());
      asm_lifter::emitTerminalTrap(failure,terminal);
      failureFunctions.insert(call->getFunction());
      errs()<<"TYPED_MEMORY_NONNULL_CHECK "<<callee->getName()<<" argument="<<index<<'\n';
    }
    // Retain existing declarations on writes that lose their function's
    // metadata container. Never invent or merge another function's authority.
    if(auto *fields=callee->getMetadata("ebpfos.source.write.fields")) {
      SmallVector<Metadata *,5> description={MDString::get(module.getContext(),callee->getName()),
          fields,callee->getMetadata("ebpfos.source.write.ranges"),
          callee->getMetadata("ebpfos.source.write.globals")};
      if(auto *bits=callee->getMetadata("ebpfos.source.write.bitfields"))description.push_back(bits);
      auto *declaration=MDNode::get(module.getContext(),description);
      for(Instruction &operation:instructions(callee))
        if((isa<StoreInst>(operation) || isa<AtomicRMWInst>(operation) ||
            isa<AtomicCmpXchgInst>(operation) || isa<MemIntrinsic>(operation)) &&
            !operation.getMetadata("ebpfos.source.write.function"))
          operation.setMetadata("ebpfos.source.write.function",declaration);
    }
    auto name=callee->getName().str();InlineFunctionInfo information;
    auto *caller=call->getFunction();
    bool inheritsFailure=failureFunctions.contains(callee);
    if(InlineFunction(*call,information).isSuccess()) {
      if(inheritsFailure)failureFunctions.insert(caller);
      errs()<<"TYPED_MEMORY_WRITER_INLINE "<<name<<'\n';++count;
    }
  }
  if(!failureFunctions.empty())invalidateFailureEffects(module,failureFunctions);
  return count;
}
} // namespace component_link
