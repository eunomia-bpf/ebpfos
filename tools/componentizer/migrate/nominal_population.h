// SPDX-License-Identifier: GPL-2.0-only
// Pair nominal C discovery with the actual LLVM global allocation and uses.
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "../plan/asm_module_symbols.h"
#include <filesystem>
#include <map>
#include <set>
#include <stdexcept>
using namespace llvm;
namespace ebpfos::migrate {
static DIType *unqualified(DIType *type) {
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
  auto tag=derived->getTag();
  if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
     tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
  type=derived->getBaseType();
 }
 return type;
}
static bool retained(const User *user,std::set<const User *> seen={}) {
 if(!seen.insert(user).second)return false;
 if(auto *global=dyn_cast<GlobalVariable>(user))return global->getName()=="llvm.used" || global->getName()=="llvm.compiler.used";
 if(!isa<Constant>(user) || user->use_empty())return false;
 for(auto *next:user->users())if(!retained(next,seen))return false;
 return true;
}
static std::string path(const DIFile *file) {
 if(!file)return {};
 std::filesystem::path value=file->getFilename().str();
 if(!value.is_absolute())value=std::filesystem::path(file->getDirectory().str())/value;
 std::error_code error;auto canonical=std::filesystem::weakly_canonical(value,error);
 return error?value.lexically_normal().string():canonical.string();
}
inline json::Object analyzeNominal(Module &inputModule,const json::Object &input,bool sourceFootprint=true) {
 auto *module=&inputModule;auto *records=input.getArray("records");
 if(!records)throw std::runtime_error("source records array required");
 auto assembly=asm_lifter::readModuleSymbols(module->getModuleInlineAsm());
 const auto &layout=module->getDataLayout();json::Array rows;unsigned eligible=0;
 for(auto &value:*records) {
  auto *record=value.getAsObject();if(!record || !record->getBoolean("source_candidate").value_or(false))continue;
  auto name=record->getString("name"),file=record->getString("file");auto line=record->getInteger("line");
  auto debugFile=record->getString("debug_file").value_or(file.value_or(""));
  auto *objects=record->getArray("objects"),*sourceFields=record->getArray("fields");
  if(!name||!file||!line||!objects||!sourceFields)throw std::runtime_error("incomplete source record");
  std::set<std::string> failures,users;json::Array allocations,unclosed;
  unsigned loads=0,stores=0,fills=0,partial=0,wide=0;
  for(auto &object:*objects) {
   auto *description=object.getAsObject();auto objectName=description?description->getString("name"):std::nullopt;
   if(!objectName)throw std::runtime_error("source object name required");
   SmallVector<std::pair<GlobalVariable *,DICompositeType *>,2> matches;
   for(auto &global:module->globals()) {
    SmallVector<DIGlobalVariableExpression *,2> infos;global.getDebugInfo(infos);
    for(auto *info:infos) {
     auto *variable=info->getVariable();auto *type=dyn_cast_or_null<DICompositeType>(unqualified(variable->getType()));
     if(type && variable->getName()==*objectName && type->getName()==*name &&
        type->getLine()==unsigned(*line) && path(type->getFile())==debugFile.str())matches.emplace_back(&global,type);
    }
   }
   if(matches.size()!=1){failures.insert(matches.empty()?"missing_original_global":"ambiguous_original_global");continue;}
   auto [global,source]=matches.front();auto *shape=dyn_cast<StructType>(global->getValueType());
   if(!shape || global->isDeclaration() || !global->hasLocalLinkage() || global->isConstant() ||
      global->hasSection() || global->isThreadLocal() || global->getAddressSpace()) {
    failures.insert("unsupported_original_allocation");continue;
   }
   uint64_t size=layout.getTypeAllocSize(shape).getFixedValue();
   if(size!=uint64_t(record->getInteger("bytes").value_or(0)) || source->getElements().size()!=shape->getNumElements() ||
      sourceFields->size()!=shape->getNumElements()) {
    failures.insert("source_allocation_layout_differs");continue;
   }
   auto *positions=layout.getStructLayout(shape);SmallVector<std::pair<uint64_t,uint64_t>,8> fields;
   for(unsigned i=0;i<shape->getNumElements();++i) {
    auto *field=dyn_cast<DIDerivedType>(source->getElements()[i]);
    auto *declaration=(*sourceFields)[i].getAsObject();
    uint64_t start=positions->getElementOffset(i),bytes=layout.getTypeAllocSize(shape->getElementType(i)).getFixedValue();
    if(!field || field->isBitField() || field->getOffsetInBits()!=start*8 || field->getSizeInBits()!=bytes*8)
     failures.insert("source_member_layout_differs");
    if(!field || !declaration || declaration->getString("name")!=std::optional<StringRef>(field->getName()) ||
       declaration->getInteger("bits")!=std::optional<int64_t>(field->getSizeInBits()))
     failures.insert("source_member_identity_differs");
    fields.emplace_back(start,bytes);
   }
   std::map<Value *,uint64_t> offsets{{global,0}};SmallVector<Value *,32> pending{global};
   while(!pending.empty()) {
    auto *pointer=pending.pop_back_val();
    for(auto *use:pointer->users()) {
     if(retained(use) || isa<DbgInfoIntrinsic>(use))continue;
     if(auto *gep=dyn_cast<GEPOperator>(use)) {
      APInt offset(layout.getIndexTypeSizeInBits(gep->getType()),0);
      if(gep->getPointerOperand()!=pointer || !gep->accumulateConstantOffset(layout,offset) || offset.isNegative() ||
         offset.getActiveBits()>63 || offset.getZExtValue()>size-offsets[pointer]) {
       failures.insert("non_constant_record_address");continue;
      }
      if(offsets.emplace(cast<Value>(use),offsets[pointer]+offset.getZExtValue()).second)pending.push_back(cast<Value>(use));
      continue;
     }
     auto *instruction=dyn_cast<Instruction>(use);Value *address=nullptr;Type *type=nullptr;
     if(auto *load=dyn_cast_or_null<LoadInst>(instruction)){address=load->getPointerOperand();type=load->getType();++loads;}
     if(auto *store=dyn_cast_or_null<StoreInst>(instruction)){address=store->getPointerOperand();type=store->getValueOperand()->getType();++stores;}
     if(auto *atomic=dyn_cast_or_null<AtomicRMWInst>(instruction)){address=atomic->getPointerOperand();type=atomic->getValOperand()->getType();++stores;}
     if(auto *atomic=dyn_cast_or_null<AtomicCmpXchgInst>(instruction)){address=atomic->getPointerOperand();type=atomic->getCompareOperand()->getType();++stores;}
     if(auto *fill=dyn_cast_or_null<MemSetInst>(instruction)) {
      auto *length=dyn_cast<ConstantInt>(fill->getLength());
      if(fill->getRawDest()==pointer && length &&
         ((offsets[pointer]==0 && length->getValue()==size) ||
          (!sourceFootprint && length->getValue().getActiveBits()<=63 && length->getZExtValue()<=size-offsets[pointer]))) {
       users.insert(fill->getFunction()->getName().str());
       if(offsets[pointer]==0 && length->getValue()==size)++fills;else ++partial;
       continue;
      }
     }
     if(!instruction || address!=pointer || !type || !type->isSized() || layout.getTypeStoreSize(type).isScalable()) {
      failures.insert("unclosed_record_address_use");
      std::string operation="constant";
      if(auto *call=dyn_cast_or_null<CallBase>(instruction))operation=call->getCalledFunction()?call->getCalledFunction()->getName().str():"indirect_call";
      else if(instruction)operation=instruction->getOpcodeName();
      unclosed.push_back(json::Object{{"use",operation},{"function",instruction?instruction->getFunction()->getName().str():""}});continue;
     }
     uint64_t start=offsets[pointer],bytes=layout.getTypeStoreSize(type).getFixedValue();bool contained=false;
     for(auto [begin,extent]:fields)if(start>=begin && start-begin<=extent && bytes<=extent-(start-begin))contained=true;
     if(!contained) {
      ++wide;
      if(sourceFootprint || start>size || bytes>size-start)failures.insert("cross_field_memory_access");
     }
     users.insert(instruction->getFunction()->getName().str());
    }
   }
   if(assembly.parseFailed)failures.insert("unaccounted_module_assembly");
   if(assembly.references.count(global->getName().str()) || assembly.references.count(objectName->str()))failures.insert("assembly_object_reference");
   allocations.push_back(json::Object{{"symbol",global->getName().str()},{"bytes",size},{"source_record",source->getName().str()}});
  }
  json::Array reasons,names;
  for(auto &reason:failures)reasons.push_back(reason);
  for(auto &user:users)names.push_back(user);
  if(failures.empty())++eligible;
  rows.push_back(json::Object{{"name",name->str()},{"file",file->str()},{"line",*line},{"ir_candidate",failures.empty()},
   {"objects",std::move(allocations)},{"users",std::move(names)},{"loads",loads},{"stores",stores},{"whole_fills",fills},{"partial_fills",partial},{"wide_accesses",wide},
   {"refusals",std::move(reasons)},{"unclosed_uses",std::move(unclosed)}});
 }
 return json::Object{{"records",std::move(rows)},{"ir_candidates",eligible},
  {"scope",sourceFootprint?"source/IR private static populations only; live entry units and execution contexts still pending":
   "postoptimization allocation and user discovery only; requires an earlier source epoch contract and stock compilation"}};
}
} // namespace ebpfos::migrate
