// SPDX-License-Identifier: GPL-2.0-only
// Pair nominal C discovery with the actual LLVM global allocation and uses.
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
using namespace llvm;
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
int main(int argc,char **argv) {
 if(argc!=4){errs()<<"nominal-population SOURCE.bc SOURCE_RECORDS.json OUTPUT.json\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 auto bytes=MemoryBuffer::getFile(argv[2]);if(!bytes)return 2;
 auto parsed=json::parse((*bytes)->getBuffer());if(!parsed){errs()<<toString(parsed.takeError());return 2;}
 auto *input=parsed->getAsObject();auto *records=input?input->getArray("records"):nullptr;if(!records)return 2;
 auto assembly=asm_lifter::readModuleSymbols(module->getModuleInlineAsm());
 const auto &layout=module->getDataLayout();json::Array rows;unsigned eligible=0;
 for(auto &value:*records) {
  auto *record=value.getAsObject();if(!record || !record->getBoolean("source_candidate").value_or(false))continue;
  auto name=record->getString("name"),file=record->getString("file");auto line=record->getInteger("line");
  auto *objects=record->getArray("objects"),*sourceFields=record->getArray("fields");
  if(!name||!file||!line||!objects||!sourceFields)return 2;
  std::set<std::string> failures,users;json::Array allocations,unclosed;
  unsigned loads=0,stores=0,fills=0;
  for(auto &object:*objects) {
   auto *description=object.getAsObject();auto objectName=description?description->getString("name"):std::nullopt;
   if(!objectName)return 2;
   SmallVector<std::pair<GlobalVariable *,DICompositeType *>,2> matches;
   for(auto &global:module->globals()) {
    SmallVector<DIGlobalVariableExpression *,2> infos;global.getDebugInfo(infos);
    for(auto *info:infos) {
     auto *variable=info->getVariable();auto *type=dyn_cast_or_null<DICompositeType>(unqualified(variable->getType()));
     if(type && variable->getName()==*objectName && type->getName()==*name &&
        type->getLine()==unsigned(*line) && path(type->getFile())==file->str())matches.emplace_back(&global,type);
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
      if(fill->getRawDest()==pointer && offsets[pointer]==0 && length && length->getValue()==size) {
       users.insert(fill->getFunction()->getName().str());++fills;continue;
      }
     }
     if(!instruction || address!=pointer || !type || !type->isSized() || layout.getTypeStoreSize(type).isScalable()) {
      failures.insert("unclosed_record_address_use");
      std::string operation="constant";
      if(auto *call=dyn_cast_or_null<CallBase>(instruction))operation=call->getCalledFunction()?call->getCalledFunction()->getName().str():"indirect_call";
      else if(instruction)operation=instruction->getOpcodeName();
      unclosed.push_back(json::Object{{"use",operation},{"function",instruction?instruction->getFunction()->getName():""}});continue;
     }
     uint64_t start=offsets[pointer],bytes=layout.getTypeStoreSize(type).getFixedValue();bool contained=false;
     for(auto [begin,extent]:fields)if(start>=begin && start-begin<=extent && bytes<=extent-(start-begin))contained=true;
     if(!contained)failures.insert("cross_field_memory_access");
     users.insert(instruction->getFunction()->getName().str());
    }
   }
   if(assembly.parseFailed)failures.insert("unaccounted_module_assembly");
   if(assembly.references.count(global->getName().str()) || assembly.references.count(objectName->str()))failures.insert("assembly_object_reference");
   allocations.push_back(json::Object{{"symbol",global->getName()},{"bytes",size},{"source_record",source->getName()}});
  }
  json::Array reasons,names;
  for(auto &reason:failures)reasons.push_back(reason);
  for(auto &user:users)names.push_back(user);
  if(failures.empty())++eligible;
  rows.push_back(json::Object{{"name",*name},{"file",*file},{"line",*line},{"ir_candidate",failures.empty()},
   {"objects",std::move(allocations)},{"users",std::move(names)},{"loads",loads},{"stores",stores},{"whole_fills",fills},
   {"refusals",std::move(reasons)},{"unclosed_uses",std::move(unclosed)}});
 }
 std::error_code error;raw_fd_ostream out(argv[3],error);if(error)return 2;
 out<<json::Value(json::Object{{"records",std::move(rows)},{"ir_candidates",eligible},
  {"scope","source/IR private static populations only; live entry units and execution contexts still pending"}})<<'\n';
}
