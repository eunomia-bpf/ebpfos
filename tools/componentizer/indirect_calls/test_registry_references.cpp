// SPDX-License-Identifier: GPL-2.0-only
#include "../static_calls/pass.cpp"
#include "../native_set/initializer_references.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
 auto *sourceTarget=module->getFunction("target_add");if(!sourceTarget)return 2;
 auto *rawSource=new GlobalVariable(*module,sourceTarget->getType(),false,
   GlobalValue::InternalLinkage,sourceTarget,"raw_source_callback");
 setenv("EBPFOS_STATIC_CALL_BTF",argv[2],1);
 ModuleAnalysisManager manager;IndirectLower lower;lower.run(*module,manager);
 auto *references=module->getNamedMetadata("ebpfos.source.function.references");
 if(!references || !references->getNumOperands())return 1;
 std::map<uint64_t,std::pair<unsigned,Function *>> ids;
 for(auto *row:references->operands()) {
  if(row->getNumOperands()!=3)return 1;
  auto id=mdconst::dyn_extract<ConstantInt>(row->getOperand(0));
  auto proto=mdconst::dyn_extract<ConstantInt>(row->getOperand(1));
  auto *value=dyn_cast<ValueAsMetadata>(row->getOperand(2));
  auto *owner=value ? dyn_cast<Function>(value->getValue()) : nullptr;
  if(!id || !proto || !owner || id->getZExtValue()!=lower.identity(owner) ||
     !ids.emplace(id->getZExtValue(),std::pair<unsigned,Function *>{unsigned(proto->getZExtValue()),owner}).second)return 1;
 }
 auto *serialized=module->getNamedGlobal("__ebpfos_source_function_references");
 if(!serialized || !serialized->hasInitializer())return 1;
 auto *referenceRows=cast<ArrayType>(serialized->getValueType());
 if(referenceRows->getNumElements()!=ids.size())return 1;
 for(unsigned n=0;n<referenceRows->getNumElements();++n) {
  auto *row=cast<ConstantStruct>(serialized->getInitializer()->getAggregateElement(n));
  auto id=cast<ConstantInt>(row->getOperand(0))->getZExtValue();
  auto proto=cast<ConstantInt>(row->getOperand(1))->getZExtValue();
  auto *name=cast<GlobalVariable>(row->getOperand(2));
  auto *bytes=cast<ConstantDataArray>(name->getInitializer());
  if(!ids.count(id) || ids.at(id).first!=proto || bytes->getAsCString()!=ids.at(id).second->getName())return 1;
 }
 unsigned entries=0,readerOnly=0,targets=0;
 std::set<Function *> callable;
 auto *table=module->getNamedGlobal("__ebpfos_field_binding_table");
 if(!table || !table->hasInitializer())return 1;
 auto *rows=cast<ArrayType>(table->getValueType());
 for(unsigned index=0;index<rows->getNumElements();++index) {
  auto *row=cast<ConstantStruct>(table->getInitializer()->getAggregateElement(index));
  auto *code=cast<GlobalVariable>(row->getOperand(4));
  auto *array=cast<ArrayType>(code->getValueType());
  for(unsigned n=0;n<array->getNumElements();++n) {
   auto *target=cast<ConstantStruct>(code->getInitializer()->getAggregateElement(n));
   auto *id=dyn_cast<ConstantInt>(target->getOperand(0));
   auto *proto=dyn_cast<ConstantInt>(target->getOperand(1));
   if(!id || !proto || !ids.count(id->getZExtValue()) ||
      ids.at(id->getZExtValue()).first!=proto->getZExtValue())return 1;
   auto *owner=ids.at(id->getZExtValue()).second;
   callable.insert(owner);++targets;
  }
  for(unsigned role:{6U,10U,12U}) {
   auto *objects=cast<GlobalVariable>(row->getOperand(role));
   auto *array=cast<ArrayType>(objects->getValueType());
   auto *type=dyn_cast<StructType>(array->getElementType());
   if(!type || type->getNumElements()!=2 || !type->getElementType(0)->isIntegerTy(64) ||
      !type->getElementType(1)->isIntegerTy(32))return 1;
   for(unsigned n=0;n<array->getNumElements();++n) {
    auto *reference=cast<ConstantStruct>(objects->getInitializer()->getAggregateElement(n));
    auto id=cast<ConstantInt>(reference->getOperand(0))->getZExtValue();
    auto proto=cast<ConstantInt>(reference->getOperand(1))->getZExtValue();
    if(!ids.count(id) || ids.at(id).first!=proto)return 1;++entries;
   }
  }
 }
 for(auto [id,entry]:ids)if(!callable.count(entry.second) && !ebpfos::native_set::nativeDataInitializer(*entry.second))++readerOnly;
 // No target descriptor, or its containing registry, is a stored source
 // function address. Real source callback initializers remain obligations.
 for(auto *owner:callable)if(auto *initial=ebpfos::native_set::nativeDataInitializer(*owner))
   if(initial->getSection().starts_with(".ebpfos."))return 1;
 if(rawSource->getInitializer()!=sourceTarget ||
    !ebpfos::native_set::nativeDataInitializer(*sourceTarget))return 1;
 if(!entries || !targets || !readerOnly || verifyModule(*module,&errs()))return 1;
 auto sameTargets=[&](StringRef tableName,StringRef metadataName,unsigned role) {
   auto *table=module->getNamedGlobal(tableName);
   auto *metadata=module->getNamedMetadata(metadataName);
   if(!table || !metadata || !table->hasInitializer())return false;
   auto *rows=cast<ArrayType>(table->getValueType());
   if(rows->getNumElements()!=metadata->getNumOperands())return false;
   for(unsigned n=0;n<rows->getNumElements();++n) {
     auto *row=cast<ConstantStruct>(table->getInitializer()->getAggregateElement(n));
     auto *list=cast<GlobalVariable>(row->getOperand(role));
     auto *array=cast<ArrayType>(list->getValueType());std::set<Function *> described,required;
     for(unsigned t=0;t<array->getNumElements();++t) {
       auto *entry=cast<ConstantStruct>(list->getInitializer()->getAggregateElement(t));
       auto *id=dyn_cast<ConstantInt>(entry->getOperand(0));
       auto *prototype=dyn_cast<ConstantInt>(entry->getOperand(1));
       if(!id || !prototype || !ids.count(id->getZExtValue()) ||
          ids.at(id->getZExtValue()).first!=prototype->getZExtValue())return false;
       described.insert(ids.at(id->getZExtValue()).second);
     }
     auto *description=cast<MDNode>(metadata->getOperand(n)->getOperand(0));
     auto *dependencies=cast<MDNode>(description->getOperand(3));
     for(auto &target:dependencies->operands())
       required.insert(cast<Function>(cast<ValueAsMetadata>(target)->getValue()));
     if(described!=required)return false;
   }
   return true;
 };
 if(!sameTargets("__ebpfos_field_binding_table","ebpfos.field.bindings",4) ||
    !sameTargets("__ebpfos_global_binding_table","ebpfos.global.bindings",4) ||
    !sameTargets("__ebpfos_parameter_binding_table","ebpfos.parameter.bindings",3))return 1;
 outs()<<"typed_source_references="<<ids.size()<<" dependency_entries="<<entries
       <<" reader_only_functions="<<readerOnly<<" typed_target_descriptors="<<targets<<"\n";
}
