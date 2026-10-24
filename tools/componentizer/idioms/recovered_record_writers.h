// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_source_record_arguments.h"
#include "image_nonnull_arguments.h"
namespace ebpfos {
// A void callback can retain a complete zero-offset C record view in its
// source variables. Recover only one consistent view whose entire writer
// graph closes under the existing scalar, NULL-slot and same-object proofs.
// This describes a checked byte extent; it supplies no allocation, pointer
// trust, stored-value authority or optimizer nonnull fact.

inline uint64_t recoveredRecordWriterExtent(llvm::Argument &argument) {
 using namespace llvm;
 auto *source=ebpfos::scalarArgumentSource(argument);
 auto *pointer=dyn_cast_or_null<DIDerivedType>(ebpfos::mutableStorageType(source));
 if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || pointer->getBaseType() ||
    pointer->getDWARFAddressSpace() || !pointer->getAnnotations().empty())return 0;
 auto *scope=argument.getParent()->getSubprogram();if(!scope)return 0;
 DICompositeType *view=nullptr;uint64_t extent=0;bool conflict=false;
 auto observe=[&](DILocalVariable *variable,DIExpression *expression,Value *value) {
  if(variable->getArg() || !variable->getAnnotations().empty() ||
      variable->getScope()->getSubprogram()!=scope || !value || !value->getType()->isPointerTy())return;
  auto displacement=ebpfos::sourceViewDisplacement(expression);if(!displacement)return;
  int64_t offset=0;
  if(GetPointerBaseWithConstantOffset(value,offset,argument.getParent()->getParent()->getDataLayout())!=&argument ||
     __builtin_add_overflow(offset,*displacement,&offset) || offset)return;
  auto *viewPointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(variable->getType()));
  if(!viewPointer || viewPointer->getTag()!=dwarf::DW_TAG_pointer_type || viewPointer->getDWARFAddressSpace())return;
  auto *record=ebpfos::writableSourceRecordType(argument,variable->getType());
  if(!record || !record->getSizeInBits() || record->getSizeInBits()/8>UINT32_MAX)return;
  if(view && view!=record) {conflict=true;return;}
  view=record;
  if(ebpfos::writableSourceRecordArgument(argument,variable->getType(),true,{},true,true))
    extent=record->getSizeInBits()/8;
 };
 for(Instruction &instruction:instructions(argument.getParent())) {
  if(auto *value=dyn_cast<DbgValueInst>(&instruction);value && value->getNumVariableLocationOps()==1)
   observe(value->getVariable(),value->getExpression(),value->getValue());
  for(DPValue &value:instruction.getDbgValueRange())if(value.isDbgValue() && value.getNumVariableLocationOps()==1)
   observe(value.getVariable(),value.getExpression(),value.getVariableLocationOp(0));
 }
 return !conflict && extent && requiresIncomingMemoryObject(argument,extent) ? extent : 0;
}
}
