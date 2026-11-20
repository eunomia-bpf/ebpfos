// SPDX-License-Identifier: GPL-2.0-only
// Compile a closed native epoch from its actual old/new C frontend inputs.
#include "nominal_population.h"
#include "../native_set/native_entry_convention.h"
#include "../native_set/native_data.h"
#include "../component_link/unit_types.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/OptimizationLevel.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <fstream>
using namespace llvm;
namespace {
json::Object readJSON(const char *name) {
 auto bytes=MemoryBuffer::getFile(name);if(!bytes)throw std::runtime_error("JSON input unavailable");
 auto parsed=json::parse((*bytes)->getBuffer());if(!parsed)throw std::runtime_error(toString(parsed.takeError()));
 auto *object=parsed->getAsObject();if(!object)throw std::runtime_error("JSON object required");return std::move(*object);
}
void optimize(Module &module) {
 LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager calls;ModuleAnalysisManager modules;
 PassBuilder builder;builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(calls);
 builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);builder.crossRegisterProxies(loops,functions,calls,modules);
 auto pipeline=builder.buildPerModuleDefaultPipeline(OptimizationLevel::O2);pipeline.run(module,modules);
}
void write(Module &module,const char *name) {
 
 std::error_code error;raw_fd_ostream output(name,error);if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(module,output);
}
void report(const char *name,json::Object result) {
 std::error_code error;raw_fd_ostream output(name,error);if(error)throw std::runtime_error(error.message());output<<json::Value(std::move(result))<<'\n';
}
std::set<std::string> users(const json::Object &population) {
 std::set<std::string> result;auto *records=population.getArray("records");
 if(!records)throw std::runtime_error("optimized object population refused");
 for(auto &row:*records)for(auto &name:*row.getAsObject()->getArray("users"))result.insert(name.getAsString()->str());
 return result;
}
bool pointerTo(DIType *type,StringRef name) {
 auto *pointer=dyn_cast_or_null<DIDerivedType>(ebpfos::migrate::unqualified(type));
 if(!pointer||pointer->getTag()!=dwarf::DW_TAG_pointer_type)return false;
 auto *record=dyn_cast_or_null<DICompositeType>(ebpfos::migrate::unqualified(pointer->getBaseType()));
 return record&&record->getName()==name;
}
std::optional<json::Object> getter(Function &function,const json::Object &population) {
 if(function.arg_size()!=3||!function.getReturnType()->isIntegerTy(64)||
    !function.getArg(0)->use_empty()||!function.getArg(1)->use_empty()||
    function.hasParamAttribute(0,Attribute::NonNull)||function.hasParamAttribute(1,Attribute::NonNull))return {};
 for(auto &argument:function.args())if(!argument.getType()->isPointerTy())return {};
 auto *debug=function.getSubprogram();auto *signature=debug?debug->getType():nullptr;
 if(!signature||signature->getTypeArray().size()!=4||!pointerTo(dyn_cast_or_null<DIType>(signature->getTypeArray()[1]),"kobject")||
    !pointerTo(dyn_cast_or_null<DIType>(signature->getTypeArray()[2]),"kobj_attribute"))return {};
 LoadInst *load=nullptr;CallBase *format=nullptr;ReturnInst *returned=nullptr;
 for(auto &block:function)for(auto &instruction:block) {
  if(isa<DbgInfoIntrinsic>(instruction))continue;
  if(auto *value=dyn_cast<LoadInst>(&instruction)){if(load||!value->getType()->isIntegerTy(32))return {};load=value;}
  else if(auto *value=dyn_cast<CallBase>(&instruction)){if(format)return {};format=value;}
  else if(auto *value=dyn_cast<ReturnInst>(&instruction)){if(returned)return {};returned=value;}
  else if(!isa<SExtInst>(instruction))return {};
 }
 auto *callee=format?format->getCalledFunction():nullptr;
 if(!load||!callee||!returned||!callee->isDeclaration()||
    (callee->getName()!="sysfs_emit"&&callee->getName()!="sprintf")||format->arg_size()!=3||
    format->getArgOperand(0)!=function.getArg(2)||format->getArgOperand(2)!=load)return {};
 StringRef text;if(!getConstantStringInfo(format->getArgOperand(1),text)||(text!="%u\n"&&text!="%d\n"))return {};
 auto *extension=dyn_cast_or_null<SExtInst>(returned->getReturnValue());
 if(!extension||extension->getOperand(0)!=format)return {};
 int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,function.getParent()->getDataLayout());
 auto *global=dyn_cast<GlobalVariable>(base);if(!global||offset<0)return {};
 for(auto &row:*population.getArray("records"))for(auto &value:*row.getAsObject()->getArray("objects")) {
  auto &object=*value.getAsObject();if(object.getString("symbol")!=global->getName())continue;
  auto *source=ebpfos::native_set::nativeDataSource(*global);
  auto *record=source?dyn_cast_or_null<DICompositeType>(ebpfos::migrate::unqualified(source->getType())):nullptr;
  if(!record)return {};
  for(auto *element:record->getElements())if(auto *field=dyn_cast<DIDerivedType>(element))
   if(field->getOffsetInBits()==uint64_t(offset)*8&&field->getSizeInBits()==32)
    return json::Object{{"function",function.getName().str()},{"object",global->getName().str()},
     {"field",field->getName().str()},{"offset",offset},{"bytes",4},{"format",text.str()},
     {"prototype","kobj_attribute.show"},{"unused_formals",2}};
 }
 return {};
}

}
int main(int argc,char **argv)try {
 LLVMContext context;SMDiagnostic diagnostic;
 if(argc!=9){errs()<<"native-epoch OLD_SOURCE.bc OLD_RECORDS.json NEW_SOURCE.bc NEW_RECORDS.json OUTPUT.bc MANIFEST.tsv ROOTS.txt REPORT.json\n";return 2;}
 auto old=parseIRFile(argv[1],diagnostic,context),next=parseIRFile(argv[3],diagnostic,context);
 if(!old||!next)throw std::runtime_error("source inputs unavailable");
 auto oldRecords=readJSON(argv[2]),newRecords=readJSON(argv[4]);
 json::Object contract{{"status","not_run"},{"scope","standalone verifier is unconnected"}};
 optimize(*old);optimize(*next);
 auto before=ebpfos::migrate::analyzeNominal(*old,oldRecords,false),after=ebpfos::migrate::analyzeNominal(*next,newRecords,false);
 auto selected=users(before),candidateUsers=users(after);selected.insert(candidateUsers.begin(),candidateUsers.end());
 ValueToValueMapTy imported;
 for(auto &global:next->globals()) {
  auto *original=old->getGlobalVariable(global.getName(),true);
  if(!original)original=new GlobalVariable(*old,global.getValueType(),global.isConstant(),
    GlobalValue::ExternalLinkage,nullptr,global.getName(),nullptr,global.getThreadLocalMode(),global.getAddressSpace());
  imported[&global]=original;
 }
 for(auto &function:*next) {
  auto *original=old->getFunction(function.getName());
  if(!original){
   original=Function::Create(function.getFunctionType(),GlobalValue::ExternalLinkage,
                             function.getAddressSpace(),function.getName(),old.get());
   original->copyAttributesFrom(&function);
  }
  imported[&function]=original;
 }
 for(auto &alias:next->aliases()) {
  Value *original=old->getNamedValue(alias.getName());
  if(!original){
   if(auto *type=dyn_cast<FunctionType>(alias.getValueType()))original=old->getOrInsertFunction(alias.getName(),type).getCallee();
   else original=old->getOrInsertGlobal(alias.getName(),alias.getValueType());
  }
  imported[&alias]=original;
 }
 std::ofstream manifest(argv[6]),roots(argv[7]);if(!manifest||!roots)throw std::runtime_error("native output unavailable");
 SmallVector<GlobalValue *,64> keep;json::Array functions,getters,unavailable;unsigned index=0;
 for(auto &name:selected) {
  auto *original=old->getFunction(name),*candidate=next->getFunction(name);
  if(!original)if(auto *alias=old->getNamedAlias(name))original=dyn_cast<Function>(alias->getAliaseeObject());
  if(!candidate||candidate->isDeclaration()){
   unavailable.push_back(json::Object{{"function",name},{"status","source_definition_unavailable"}});continue;
  }
  std::string versions[2];roots<<name<<'\n';
  for(unsigned generation=0;generation<2;++generation) {
   auto prefix="__ebpfos_epoch_v"+std::to_string(generation+1)+"_"+std::to_string(index);
   auto *version=Function::Create(candidate->getFunctionType(),GlobalValue::ExternalLinkage,prefix,*old);
   prefix=version->getName().str();
   version->copyAttributesFrom(candidate);version->setLinkage(GlobalValue::ExternalLinkage);version->setDSOLocal(true);
   ValueToValueMapTy values;for(auto entry:imported)values[entry.first]=entry.second;
   auto argument=version->arg_begin();for(auto &parameter:candidate->args())values[&parameter]=&*argument++;
   SmallVector<ReturnInst *,8> returns;CloneFunctionInto(version,candidate,values,CloneFunctionChangeType::DifferentModule,returns);
   if(auto *scope=version->getSubprogram()){scope->replaceOperandWith(2,MDString::get(context,prefix));scope->replaceLinkageName(MDString::get(context,prefix));}
   keep.push_back(version);roots<<prefix<<'\n';versions[generation]=prefix;
  }
  manifest<<name<<'\t'<<versions[0]<<'\t'<<versions[1]<<'\n';
  functions.push_back(json::Object{{"source",name},{"function",name},{"first",versions[0]},{"second",versions[1]},
   {"status","compiled_ir"},{"entry_offset",original?json::Value(ebpfos::native_set::nativeEntryLandingPadBytes(*original)):json::Value(nullptr)}});++index;
  if(original)if(auto observer=getter(*original,before)) {
   (*observer)["first"]=versions[0];(*observer)["second"]=versions[1];getters.push_back(std::move(*observer));
  }
 }
 appendToCompilerUsed(*old,keep);write(*old,argv[5]);
 report(argv[8],json::Object{{"contract",std::move(contract)},{"original_population",std::move(before)},
  {"candidate_population",std::move(after)},{"functions",std::move(functions)},{"getters",std::move(getters)},
  {"selected_accessors",selected.size()},{"source_accessors",index},{"unavailable_accessors",std::move(unavailable)},{"native_generations",index?2:0},{"shared_original_storage",true},
  {"scope","native staged epoch preparation; no publication or verifier admission"}});return 0;
}catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
