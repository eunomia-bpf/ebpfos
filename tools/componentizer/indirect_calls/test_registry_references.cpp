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
   auto *owner=function(target->getOperand(1));if(!owner)return 1;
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
 for(auto *owner:callable)if(!ebpfos::native_set::nativeDataInitializer(*owner))return 1;
 if(!entries || !targets || !readerOnly || verifyModule(*module,&errs()))return 1;
 outs()<<"typed_source_references="<<ids.size()<<" dependency_entries="<<entries
       <<" reader_only_functions="<<readerOnly<<" callable_targets_retained="<<targets<<"\n";
}
