// SPDX-License-Identifier: GPL-2.0-only
#include "pass.cpp"
#include "../native_set/initializer_references.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
int main(int argc,char **argv) {
 if(argc!=3 && argc!=4)return 2;
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
 StringRef mode=argc==4 ? argv[3] : "ordinary";
 if(mode=="opaque" || mode=="chain" || mode=="untyped") {
   auto *key=module->getNamedGlobal("__SCK__sample");if(!key)return 2;
   SmallVector<Constant *> fields;for(auto &field:key->getInitializer()->operands())fields.push_back(cast<Constant>(field));
   if(mode=="opaque")fields[0]=ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(context),17),fields[0]->getType());
   else if(mode=="chain")fields[0]=module->getFunction("__SCT__same");
   else {
     auto *target=Function::Create(module->getFunction("target_add")->getFunctionType(),GlobalValue::InternalLinkage,"untyped_state",*module);
     IRBuilder<> body(BasicBlock::Create(context,"entry",target));body.CreateRet(target->getArg(0));fields[0]=target;
   }
   key->setInitializer(ConstantStruct::get(cast<StructType>(key->getValueType()),fields));
 }
 std::map<GlobalVariable *,SmallVector<Constant *>> sourceKeys;
 std::map<GlobalVariable *,Constant *> initialStates;
 for(auto &global:module->globals())if(global.getName().starts_with("__SCK__")) {
   for(auto &field:global.getInitializer()->operands())sourceKeys[&global].push_back(cast<Constant>(field));
   initialStates[&global]=global.getInitializer()->getAggregateElement(0U);
 }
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
   if(!sourceKeys.count(key))return 1;
   for(unsigned field=1;field<sourceKeys.at(key).size();++field)
     if(sourceKeys.at(key)[field]!=key->getInitializer()->getAggregateElement(field))return 1;
   auto *expected=initialStates.at(key);
   if(auto *trampoline=dyn_cast<Function>(expected);trampoline && trampoline->getName().starts_with("__SCT__"))
     expected=module->getFunction(("__ebpfos_bound_"+trampoline->getName().drop_front(7)).str());
   if(expected!=key->getInitializer()->getAggregateElement(0U))return 1;
   auto *initial=entry->getMetadata("ebpfos.binding.initial");
   if(!initial || initial->getNumOperands()!=1 ||
      cast<ConstantAsMetadata>(initial->getOperand(0))->getValue()!=expected)return 1;
   for(unsigned state:{2u,3u}) {
     auto *reference=cast<Constant>(row->getOperand(state));
     auto id=cast<ConstantInt>(reference->getAggregateElement(0U))->getZExtValue();
     auto proto=cast<ConstantInt>(reference->getAggregateElement(1U))->getZExtValue();
     if(auto *function=dyn_cast<Function>(expected->stripPointerCastsAndAliases())) {
       if(!references.count(id) || references.at(id)!=std::pair<unsigned,Function *>{unsigned(proto),function})return 1;
       if(!proto && ebpfos::bindingComplete(*ebpfos::binding(*entry)))return 1;
     } else if(isa<ConstantPointerNull>(expected)) {
       if(id || proto!=prototype)return 1;
     } else if(id || proto || ebpfos::bindingComplete(*ebpfos::binding(*entry)))return 1;
   }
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
 unsigned publications=0;
 if(mode=="publish")for(unsigned round=0;round<3;++round) {
   json::Object selections;
   for(auto &entry:*module)if(auto *description=ebpfos::binding(entry);description && ebpfos::bindingComplete(*description)) {
     auto targets=ebpfos::bindingTargets(*description);
     selections[cast<MDString>(description->getOperand(2))->getString()]=targets[round%targets.size()]->getName();
   }
   std::string path=std::string(argv[1])+".selection.json";
   {std::error_code error;raw_fd_ostream output(path,error);if(error)return 2;output<<formatv("{0}",json::Value(std::move(selections)));}
   setenv("EBPFOS_STATIC_CALL_SELECTION",path.c_str(),1);Bind bind;bind.run(*module,manager);
   for(unsigned index=0;index<array->getNumElements();++index) {
     auto *row=cast<ConstantStruct>(bindings->getInitializer()->getAggregateElement(index));
     auto identity=cast<ConstantInt>(cast<ConstantStruct>(row->getOperand(0))->getOperand(0))->getZExtValue();
     auto *entry=references.at(identity).second;auto selected=entry->getFnAttribute("ebpfos.binding.selected");
     if(selected.isStringAttribute()) {
       auto *target=module->getFunction(selected.getValueAsString());
       if(!target || row->getOperand(3)!=ebpfos::StaticTargetReferences::publishedReference(*module,*target,cast<StructType>(row->getOperand(3)->getType())))return 1;
       ++publications;
     }
   }
 }
 if(verifyModule(*module,&errs()) || !rows || !targets)return 1;
 outs()<<formatv("{0}\n",json::Value(json::Object{{"bindings",rows},{"targets",targets},
   {"references",int64_t(references.size())},{"empty_target_sets",empty},
   {"source_key_values_preserved",true},{"candidate_metadata_matches",true},{"publication_states_checked",publications}}));
}
