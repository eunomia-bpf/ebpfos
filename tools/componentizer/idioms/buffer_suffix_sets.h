// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "buffer_size_arguments.h"
#include "unsigned_result_bounds.h"
#include "../plan/koperation_emitter.h"
#include "../plan/koperation_result.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/TargetLibraryInfo.h"

namespace ebpfos {
// Resolve a scalar field through the real protected-call result transport.
// Cycles and overwritten/unknown aggregate fields refuse; each join arm must
// independently retain the same unsigned bound.
inline bool unsignedBufferSubextent(llvm::Value *value,llvm::Value *size,
    llvm::SmallPtrSetImpl<llvm::Value *> &active,llvm::ArrayRef<unsigned> path={}) {
  using namespace llvm;
  if (path.empty() && value==size)return true;
  if (!active.insert(value).second)return false;
  bool bounded=false;
  if (auto *extract=dyn_cast<ExtractValueInst>(value)) {
    SmallVector<unsigned,4> indices(extract->idx_begin(),extract->idx_end());
    indices.append(path.begin(),path.end());
    bounded=unsignedBufferSubextent(extract->getAggregateOperand(),size,active,indices);
  } else if (auto *insert=dyn_cast<InsertValueInst>(value);insert && !path.empty()) {
    ArrayRef<unsigned> indices=insert->getIndices();
    if (path.take_front(std::min(path.size(),indices.size()))==
        indices.take_front(std::min(path.size(),indices.size()))) {
      if (indices.size()<=path.size())
        bounded=unsignedBufferSubextent(insert->getInsertedValueOperand(),size,active,
                                       path.drop_front(indices.size()));
    } else bounded=unsignedBufferSubextent(insert->getAggregateOperand(),size,active,path);
  } else if (auto *phi=dyn_cast<PHINode>(value)) {
    bounded=true;
    for (Value *incoming:phi->incoming_values())
      if (!unsignedBufferSubextent(incoming,size,active,path)){bounded=false;break;}
  } else if (auto *select=dyn_cast<SelectInst>(value)) {
    bounded=unsignedBufferSubextent(select->getTrueValue(),size,active,path) &&
            unsignedBufferSubextent(select->getFalseValue(),size,active,path);
  } else if (path.empty()) {
    if (auto *call=dyn_cast<CallBase>(value))bounded=unsignedResultInput(*call,size);
    else if (isa<ZExtInst>(value) || isa<TruncInst>(value))
      bounded=unsignedBufferSubextent(cast<Instruction>(value)->getOperand(0),size,active);
    else if (auto *operation=dyn_cast<BinaryOperator>(value)) {
      unsigned opcode=operation->getOpcode();
      auto *constant=dyn_cast<ConstantInt>(operation->getOperand(1));
      if ((opcode==Instruction::UDiv && constant && !constant->isZero()) ||
          (opcode==Instruction::LShr && constant &&
           constant->getValue().ult(operation->getType()->getIntegerBitWidth())))
        bounded=unsignedBufferSubextent(operation->getOperand(0),size,active);
      else if (opcode==Instruction::And)
        bounded=unsignedBufferSubextent(operation->getOperand(0),size,active) ||
                unsignedBufferSubextent(operation->getOperand(1),size,active);
    }
  }
  active.erase(value);return bounded;
}
// The original complete buffer remains the checked operand. Form no interior
// pointer in BPF. The single-instruction consumer separately checks its scalar
// window. Accept only a complete span or the exact suffix [size-left,size).
inline unsigned lowerBufferSuffixSets(llvm::Module &module) {
  using namespace llvm;
  unsigned descriptor=0;
  if (auto *bindings=module.getNamedMetadata("ebpfos.koperation.bindings"))
    for (MDNode *binding:bindings->operands()) {
      auto *name=binding->getNumOperands()==2?dyn_cast<MDString>(binding->getOperand(0)):nullptr;
      auto *id=name?mdconst::dyn_extract<ConstantInt>(binding->getOperand(1)):nullptr;
      if (name && name->getString()=="buffer_stosb" && id)descriptor=id->getZExtValue();
    }
  if (!descriptor)return 0;
  describeBufferSizeArguments(module);
  unsigned changed=0;
  for (Function &function:module) {
    auto *scope=function.getSubprogram();
    if (!scope)continue;
    DenseMap<unsigned,unsigned> sizes;
    auto inspect=[&](DILocalVariable *variable) {
      if (variable->getScope()!=scope || !variable->getArg())return;
      auto *annotations=variable->getAnnotations().get();
      if (!annotations)return;
      for (const MDOperand &operand:annotations->operands()) {
        auto *annotation=dyn_cast_or_null<MDNode>(operand.get());
        if (!annotation)continue;
        if (annotation->getNumOperands()!=2)continue;
        auto *kind=dyn_cast<MDString>(annotation->getOperand(0));
        auto *value=dyn_cast<MDString>(annotation->getOperand(1));
        if (!kind || kind->getString()!="btf_decl_tag" || !value)continue;
        StringRef tag=value->getString();unsigned index;
        if (tag.consume_front("arg:sz:") && !tag.getAsInteger(10,index))
          sizes[variable->getArg()-1]=index;
      }
    };
    for (DINode *node:scope->getRetainedNodes())
      if (auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
    for (Instruction &instruction:instructions(function)) {
      if (auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(debug->getVariable());
      for (DPValue &debug:instruction.getDbgValueRange())inspect(debug.getVariable());
    }
    SmallVector<MemSetInst *,8> candidates;
    for (Instruction &instruction:instructions(function))
      if (auto *set=dyn_cast<MemSetInst>(&instruction);set && !set->isVolatile() &&
          !set->getDestAddressSpace() && set->getLength()->getType()->isIntegerTy(64))
        candidates.push_back(set);
    if (candidates.empty() || sizes.empty())continue;
    DominatorTree dominators(function);
    LoopInfo loops(dominators);
    AssumptionCache assumptions(function);
    TargetLibraryInfoImpl libraryInfo(Triple(module.getTargetTriple()));
    TargetLibraryInfo library(libraryInfo);
    ScalarEvolution evolution(function,library,assumptions,dominators,loops);
    for (MemSetInst *set:candidates) {
      Value *base=set->getDest(),*offset=nullptr;
      auto *gep=dyn_cast<GetElementPtrInst>(base);
      if (gep && gep->getSourceElementType()->isIntegerTy(8) && gep->getNumIndices()==1) {
        base=gep->getPointerOperand();offset=gep->getOperand(1);
      }
      auto *argument=dyn_cast<Argument>(base);
      if (!argument || argument->getParent()!=&function)continue;
      auto found=sizes.find(argument->getArgNo());
      if (found==sizes.end() || found->second>=function.arg_size())continue;
      auto *size=function.getArg(found->second);
      if (!size->getType()->isIntegerTy(64))continue;
      if (offset) {
        auto *difference=dyn_cast<BinaryOperator>(offset);
        if (!difference || difference->getOpcode()!=Instruction::Sub ||
            difference->getOperand(0)!=size || difference->getOperand(1)!=set->getLength())continue;
        // A signed negative offset can be a valid write before the supplied
        // base. Suffix spelling alone does not prove an unsigned window.
        SmallPtrSet<Value *,16> seen;
        if (!unsignedBufferSubextent(set->getLength(),size,seen) &&
            !evolution.isKnownPredicateAt(ICmpInst::ICMP_ULE,
              evolution.getSCEV(set->getLength()),evolution.getSCEV(size),set))continue;
      } else if (set->getLength()!=size)continue;
      IRBuilder<> builder(set);builder.SetCurrentDebugLocation(set->getDebugLoc());
      koperation_data::emitKoperation(builder,descriptor,uint64_t(descriptor)<<8,
          {base,size,offset?offset:builder.getInt64(0),set->getLength(),
           builder.CreateZExt(set->getValue(),builder.getInt64Ty())},64,true);
      set->eraseFromParent();
      if (gep)RecursivelyDeleteTriviallyDeadInstructions(gep);
      ++changed;
      errs()<<"BUFFER_SUFFIX_SET "<<function.getName()<<'\n';
    }
  }
  return changed;
}
} // namespace ebpfos
