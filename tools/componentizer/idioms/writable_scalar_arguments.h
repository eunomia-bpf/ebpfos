// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "required_writer_declarations.h"
#include "../plan/asm_call_metadata.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
// This is a writable-object ABI requirement, not an LLVM nonnull inference.
// Keep the original scalar pointee and every instruction. Each caller must
// prove the complete writable extent and non-nullness under the stock ABI.
// Conditional stores still require that object at entry. Source NULL guards
// are excluded; no property of a dereference is promoted to an LLVM fact.
inline uint64_t writableScalarSourceExtent(llvm::DIType *source,
                                            const llvm::DataLayout &layout) {
  using namespace llvm;
  auto strip=[](DIType *type) {
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!derived->getAnnotations().empty())return static_cast<DIType *>(nullptr);
      unsigned tag=derived->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_volatile_type &&
         tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    return type;
  };
  auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(source));
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      !pointer->getAnnotations().empty() || pointer->getDWARFAddressSpace() ||
      pointer->getSizeInBits()!=layout.getPointerSizeInBits(0))return false;
  auto *scalar=strip(pointer->getBaseType());
  auto *basic=dyn_cast_or_null<DIBasicType>(scalar);
  auto *enumeration=dyn_cast_or_null<DICompositeType>(scalar);
  if(!basic && (!enumeration || enumeration->getTag()!=dwarf::DW_TAG_enumeration_type ||
               !enumeration->getAnnotations().empty() || enumeration->isForwardDecl()))return false;
  if(basic && basic->getEncoding()!=dwarf::DW_ATE_signed && basic->getEncoding()!=dwarf::DW_ATE_unsigned &&
      basic->getEncoding()!=dwarf::DW_ATE_signed_char && basic->getEncoding()!=dwarf::DW_ATE_unsigned_char &&
      basic->getEncoding()!=dwarf::DW_ATE_boolean)return false;
  uint64_t bits=scalar->getSizeInBits();
  if(bits!=8 && bits!=16 && bits!=32 && bits!=64)return false;
  return bits/8;
}
inline uint64_t writableScalarExtent(llvm::Argument &argument, llvm::DIType *source) {
  if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())return 0;
  return writableScalarSourceExtent(source,argument.getParent()->getParent()->getDataLayout());
}
static inline llvm::DIType *scalarArgumentSource(llvm::Argument &argument,
                                        bool untrustedRead = false,
                                        bool nonnullOutput = false,
                                        bool inferredObject = false,
                                        bool readonlyInput = false) {
  using namespace llvm;
  auto *scope=argument.getParent()->getSubprogram();
  if(!scope || !scope->getType())return nullptr;
  auto signature=scope->getType()->getTypeArray();
  if(signature.size()!=argument.getParent()->arg_size()+1)return nullptr;
  auto *source=dyn_cast_or_null<DIType>(signature[argument.getArgNo()+1]);
  bool described=false,conflict=false;
  auto inspect=[&](DILocalVariable *variable) {
    if(variable->getScope()!=scope || variable->getArg()!=argument.getArgNo()+1)return;
    described=true;conflict|=variable->getType()!=source;
    auto *annotations=variable->getAnnotations().get();
    // This compiler role can hide an ordinary retained source layout.
    // Recover that layout only; callers still prove bounds and authority.
    // Explicit/partial/extended profiles remain excluded.
    if(inferredObject && argument.getParent()->getAttributes().hasParamAttr(
        argument.getArgNo(),"ebpfos.typed.object") && annotations &&
        (annotations->getNumOperands()==1 || annotations->getNumOperands()==2)) {
      bool trusted=false,nullable=false,ordinary=true;
      for(const MDOperand &entry:annotations->operands()) {
        auto *tag=dyn_cast_or_null<MDNode>(entry.get());
        auto *kind=tag && tag->getNumOperands()==2 ? dyn_cast<MDString>(tag->getOperand(0)):nullptr;
        auto *value=kind ? dyn_cast<MDString>(tag->getOperand(1)):nullptr;
        if(!kind || !value || kind->getString()!="btf_decl_tag") {ordinary=false;break;}
        if(value->getString()=="arg:trusted")trusted=true;
        else if(value->getString()=="arg:nullable")nullable=true;
        else ordinary=false;
      }
      if(ordinary && trusted && (annotations->getNumOperands()==1 || nullable))return;
    }
    if (annotations) for (const llvm::MDOperand &entry : annotations->operands()) {
      auto *tag=llvm::dyn_cast_or_null<llvm::MDNode>(entry.get());
      auto *kind=tag && tag->getNumOperands()==2 ? llvm::dyn_cast<llvm::MDString>(tag->getOperand(0)) : nullptr;
      auto *value=kind ? llvm::dyn_cast<llvm::MDString>(tag->getOperand(1)) : nullptr;
      // These ABI qualifiers carry no ownership or pointer-slot authority.
      // Numeric output proofs may encounter arg:nonnull after BTF recovery;
      // their scalar layout and store bounds must still be checked separately.
      conflict|=!kind || !value || kind->getString()!="btf_decl_tag" ||
          !((untrustedRead && value->getString()=="arg:untrusted") ||
            (nonnullOutput && value->getString()=="arg:nonnull") ||
            (readonlyInput && value->getString()=="arg:readonly"));
    }
  };
  for(DINode *node:scope->getRetainedNodes())
    if(auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
  for(Instruction &instruction:instructions(argument.getParent())) {
    if(auto *variable=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(variable->getVariable());
    for(DPValue &variable:instruction.getDbgValueRange())inspect(variable.getVariable());
  }
  return described && !conflict ? source : nullptr;
}
inline bool writableScalarView(llvm::Value &root, llvm::Function &function,
                               uint64_t bytes) {
  using namespace llvm;
  if(!bytes || !root.getType()->isPointerTy() || root.getType()->getPointerAddressSpace())return false;
  const auto &layout=function.getParent()->getDataLayout();
  SmallVector<std::pair<Value *,int64_t>,16> pending{{&root,0}};
  DenseMap<Value *,int64_t> seen;bool written=false;
  while(!pending.empty()) {
    auto [value,offset]=pending.pop_back_val();
    auto [found,inserted]=seen.try_emplace(value,offset);
    if(!inserted) {if(found->second!=offset)return false;continue;}
    for(Use &use:value->uses()) {
      User *user=use.getUser();
      if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        APInt next(layout.getIndexSizeInBits(0),offset,true);
        if(gep->getPointerOperand()!=value || gep->getPointerAddressSpace() ||
            !gep->accumulateConstantOffset(layout,next) || !next.isSignedIntN(64))return false;
        pending.push_back({gep,next.getSExtValue()});continue;
      }
      if(auto *cast=dyn_cast<BitCastInst>(user)) {
        if(!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace())return false;
        pending.push_back({cast,offset});continue;
      }
      if(auto *call=dyn_cast<CallBase>(user)) {
        if(auto memory=protectedStoreMemoryAccess(*call,use)) {
          if(offset<0 || uint64_t(offset)>=bytes || memory->bytes>bytes-uint64_t(offset))return false;
          written|=memory->writes;continue;
        }
        if(uint64_t extent=requiredWriterDeclarationExtent(*call,use)) {
          // The whole scalar object satisfies the retained incoming ABI.
          // Keep optional outputs, interior views and unknown calls excluded.
          if(offset || extent!=bytes)return false;
          written=true;continue;
        }
        auto *callee=call->getCalledFunction();
        if(!call->isArgOperand(&use) || call->hasOperandBundles() || !callee ||
            callee->isDeclaration() || callee->isInterposable() || callee->isVarArg())return false;
        unsigned index=call->getArgOperandNo(&use);
        if(index>=callee->arg_size())return false;
        auto *formal=callee->getArg(index);
        uint64_t extent=writableScalarExtent(*formal,scalarArgumentSource(*formal));
        // Forward only the same complete scalar object. Equal extents and a
        // zero offset keep every callee access within both source objects.
        // Keep the real call; NULL tests, escapes and oversized accesses still
        // exclude the graph. No callee promise or optimizer fact is invented.
        if(offset || extent!=bytes)return false;
        pending.push_back({formal,offset});continue;
      }
      Type *type=nullptr;
      if(auto *load=dyn_cast<LoadInst>(user)) {
        if(load->getPointerOperand()!=value)return false;
        type=load->getType();
      } else if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->getPointerOperand()!=value)return false;
        type=store->getValueOperand()->getType();written=true;
      } else if(auto *rmw=dyn_cast<AtomicRMWInst>(user)) {
        if(rmw->getPointerOperand()!=value)return false;
        type=rmw->getValOperand()->getType();written=true;
      } else if(auto *compare=dyn_cast<AtomicCmpXchgInst>(user)) {
        if(compare->getPointerOperand()!=value)return false;
        type=compare->getNewValOperand()->getType();written=true;
      } else return false; // Includes NULL guards, joins, escapes and unknown calls.
      // Atomic accesses require the same complete caller object. Retain their
      // operation, width, alignment, volatility, sync scope and ordering.
      if(!type->isIntegerTy() || offset<0 || uint64_t(offset)>=bytes ||
          layout.getTypeStoreSize(type).getFixedValue()>bytes-uint64_t(offset))return false;
    }
  }
  return written;
}
inline bool writableScalarArgument(llvm::Argument &argument, llvm::DIType *source) {
  using namespace llvm;
  uint64_t bytes=writableScalarExtent(argument,source);
  if(!bytes)return false;
  // Whole-image extraction preserves the existing required output ABI.
  auto contract=argument.getParent()->getAttributes().getParamAttr(
      argument.getArgNo(),"ebpfos.scalar.writer.extent");
  if(contract.isStringAttribute() && contract.getValueAsString()==std::to_string(bytes))return true;
  return writableScalarView(argument,*argument.getParent(),bytes);
}
inline unsigned markScalarWriterContracts(llvm::Module &module) {
  llvm::SmallVector<std::pair<llvm::Argument *,uint64_t>,16> writers;
  // Analyze all original bodies before changing any descriptions or attributes.
  for(llvm::Function &function:module) {
    if(function.isDeclaration())continue;
    for(llvm::Argument &argument:function.args()) {
      auto *source=scalarArgumentSource(argument);
      if(writableScalarArgument(argument,source))
        writers.push_back({&argument,writableScalarExtent(argument,source)});
    }
  }
  for(auto [argument,bytes]:writers)
    argument->addAttr(llvm::Attribute::get(module.getContext(),
        "ebpfos.scalar.writer.extent",std::to_string(bytes)));
  return writers.size();
}
}
