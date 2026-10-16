// SPDX-License-Identifier: GPL-2.0-only
#include "pass.cpp"
#include "../native_set/initializer_references.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
 std::map<GlobalVariable *,Constant *> sourceKeys;
 for(auto &global:module->globals())if(global.getName().starts_with("__SCK__"))
   sourceKeys[&global]=global.getInitializer();
 setenv("EBPFOS_STATIC_CALL_BTF",argv[2],1);
 ModuleAnalysisManager manager;Lower lower;lower.run(*module,manager);
 auto *metadata=module->getNamedMetadata("ebpfos.static.function.references");
 auto *serialized=module->getNamedGlobal("__ebpfos_static_function_references");
 auto *bindings=module->getNamedGlobal("__ebpfos_binding_table");
 if(!metadata || !serialized || !bindings)return 1;
 std::map<uint64_t,std::pair<unsigned,Function *>> references;
 for(auto *row:metadata->operands()) {
   auto *identity=mdconst::dyn_extract<ConstantInt>(row->getOperand(0));
   auto *prototype=mdconst::dyn_extract<ConstantInt>(row->getOperand(1));
   auto *value=dyn_cast<ValueAsMetadata>(row->getOperand(2));
   auto *function=value ? dyn_cast<Function>(value->getValue()):nullptr;
   if(!identity || !prototype || !function || identity->getZExtValue()!=ebpfos::sourceFunctionIdentity(*function) ||
      !references.emplace(identity->getZExtValue(),std::pair<unsigned,Function *>{unsigned(prototype->getZExtValue()),function}).second)return 1;
 }
 auto *names=cast<ArrayType>(serialized->getValueType());
 if(names->getNumElements()!=references.size())return 1;
 for(unsigned index=0;index<names->getNumElements();++index) {
   auto *row=cast<ConstantStruct>(serialized->getInitializer()->getAggregateElement(index));
   auto identity=cast<ConstantInt>(row->getOperand(0))->getZExtValue();
   auto prototype=cast<ConstantInt>(row->getOperand(1))->getZExtValue();
   auto *name=cast<GlobalVariable>(row->getOperand(2));
   if(!references.count(identity) || references.at(identity).first!=prototype ||
      cast<ConstantDataArray>(name->getInitializer())->getAsCString()!=references.at(identity).second->getName())return 1;
 }
 unsigned targets=0,rows=0,empty=0;
 auto *array=cast<ArrayType>(bindings->getValueType());
 for(unsigned index=0;index<array->getNumElements();++index) {
   auto *row=cast<ConstantStruct>(bindings->getInitializer()->getAggregateElement(index));
   auto *entryReference=cast<ConstantStruct>(row->getOperand(0));
   auto identity=cast<ConstantInt>(entryReference->getOperand(0))->getZExtValue();
   auto prototype=cast<ConstantInt>(entryReference->getOperand(1))->getZExtValue();
   if(!references.count(identity) || references.at(identity).first!=prototype)return 1;
   auto *entry=references.at(identity).second;
   if(prototype!=cast<ConstantInt>(row->getOperand(4))->getZExtValue())return 1;
   auto *key=cast<GlobalVariable>(row->getOperand(1));
   if(!sourceKeys.count(key) || sourceKeys.at(key)!=key->getInitializer())return 1;
   auto *list=cast<GlobalVariable>(row->getOperand(6));
   auto *type=cast<ArrayType>(list->getValueType());
   auto *referenceType=dyn_cast<StructType>(type->getElementType());
   if(!referenceType || referenceType->getNumElements()!=2 ||
      !referenceType->getElementType(0)->isIntegerTy(64) || !referenceType->getElementType(1)->isIntegerTy(32))return 1;
   std::set<Function *> described,required;
   for(auto *target:ebpfos::bindingTargets(*ebpfos::binding(*entry)))required.insert(target);
   for(unsigned item=0;item<type->getNumElements();++item) {
     auto *target=cast<ConstantStruct>(list->getInitializer()->getAggregateElement(item));
     auto identity=cast<ConstantInt>(target->getOperand(0))->getZExtValue();
     auto prototype=cast<ConstantInt>(target->getOperand(1))->getZExtValue();
     if(!references.count(identity) || references.at(identity).first!=prototype ||
        !described.insert(references.at(identity).second).second)return 1;
     ++targets;
   }
   if(described!=required || type->getNumElements()!=cast<ConstantInt>(row->getOperand(7))->getZExtValue())return 1;
   if(!type->getNumElements())++empty;
   ++rows;
 }
 for(auto [identity,reference]:references)if(auto *global=ebpfos::native_set::nativeDataInitializer(*reference.second))
   if(global->getSection()==".ebpfos.binding.targets" || global==bindings)return 1;
 if(verifyModule(*module,&errs()) || !rows || !targets)return 1;
 outs()<<formatv("{0}\n",json::Value(json::Object{{"bindings",rows},{"targets",targets},
   {"references",int64_t(references.size())},{"empty_target_sets",empty},
   {"source_keys_unchanged",true},{"candidate_metadata_matches",true}}));
}
