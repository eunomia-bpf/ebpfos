// SPDX-License-Identifier: GPL-2.0-only
// Compile a closed native epoch from its actual old/new C frontend inputs.
#include "epoch_equivalence.h"
#include "nominal_population.h"
#include "../native_set/native_entry_padding.h"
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
 if(verifyModule(module,&errs()))throw std::runtime_error("invalid native module");
 std::error_code error;raw_fd_ostream output(name,error);if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(module,output);
}
void report(const char *name,json::Object result) {
 std::error_code error;raw_fd_ostream output(name,error);if(error)throw std::runtime_error(error.message());output<<json::Value(std::move(result))<<'\n';
}
std::set<std::string> users(const json::Object &population) {
 std::set<std::string> result;auto *records=population.getArray("records");
 if(!records||records->empty()||population.getInteger("ir_candidates")!=int64_t(records->size()))throw std::runtime_error("optimized object population refused");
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
void reserve(Module &module,const char *names,json::Object &receipt) {
 std::ifstream input(names);std::string name;std::set<Function *> added;
 std::vector<Function *> functions;
 auto *table=module.getGlobalVariable("ebpfos_native_entry_functions");
 auto *count=module.getGlobalVariable("ebpfos_native_entry_function_count");
 if(!table||!count||!table->hasInitializer()||!count->hasInitializer())throw std::runtime_error("existing reservation table required");
 auto *storage=dyn_cast<GlobalVariable>(table->getInitializer()->stripPointerCasts());
 auto *array=storage&&storage->hasInitializer()?dyn_cast<ConstantArray>(storage->getInitializer()):nullptr;
 auto *number=dyn_cast<ConstantInt>(count->getInitializer());
 if(!table->isConstant()||!count->isConstant()||!storage||!storage->isConstant()||!array||!number||number->getZExtValue()!=array->getNumOperands())throw std::runtime_error("invalid existing reservation table");
 for(auto &operand:array->operands()) {
  auto *function=dyn_cast<Function>(operand->stripPointerCasts());
  if(!function||!added.insert(function).second)throw std::runtime_error("ambiguous existing reservation");functions.push_back(function);
 }
 unsigned before=functions.size();std::vector<Function *> fresh;
 while(input>>name) {
  auto *function=module.getFunction(name);
  if(!function||!added.insert(function).second)throw std::runtime_error("missing or duplicate epoch entry: "+name);
  auto reason=ebpfos::native_set::reserveNativeEntryPadding(*function);
  if(!reason.empty())throw std::runtime_error("epoch reservation refused: "+name+":"+reason);
  functions.push_back(function);fresh.push_back(function);
 }
 if(!input.eof()||fresh.empty())throw std::runtime_error("empty epoch reservations");
 SmallVector<Constant *,64> addresses,offsets,blacklist;
 for(auto *function:functions) {
  auto padding=function->getFnAttribute("patchable-function-entry");
  if(!padding.isStringAttribute()||padding.getValueAsString()!="5")throw std::runtime_error("existing entry lost its padding");
  addresses.push_back(function);offsets.push_back(ConstantInt::get(Type::getInt8Ty(module.getContext()),ebpfos::native_set::nativeEntryLandingPadBytes(*function)));
 }
 auto *entries=new GlobalVariable(module,ArrayType::get(PointerType::getUnqual(module.getContext()),addresses.size()),true,
  GlobalValue::PrivateLinkage,ConstantArray::get(ArrayType::get(PointerType::getUnqual(module.getContext()),addresses.size()),addresses),"__ebpfos_epoch_entry_storage");
 table->setInitializer(entries);count->setInitializer(ConstantInt::get(count->getValueType(),addresses.size()));
 auto *offsetType=ArrayType::get(Type::getInt8Ty(module.getContext()),offsets.size());
 auto *offsetStorage=new GlobalVariable(module,offsetType,true,GlobalValue::PrivateLinkage,ConstantArray::get(offsetType,offsets),"__ebpfos_epoch_entry_offsets");
 auto *offsetTable=module.getGlobalVariable("ebpfos_native_entry_offsets");
 if(offsetTable&&(!offsetTable->isConstant()||offsetTable->getValueType()!=PointerType::getUnqual(module.getContext())))throw std::runtime_error("invalid reservation offsets");
 if(!offsetTable)offsetTable=new GlobalVariable(module,PointerType::getUnqual(module.getContext()),true,GlobalValue::ExternalLinkage,nullptr,"ebpfos_native_entry_offsets");
 offsetTable->setLinkage(GlobalValue::ExternalLinkage);offsetTable->setInitializer(offsetStorage);
 for(auto *function:fresh)blacklist.push_back(function);
 auto *blacklistType=ArrayType::get(PointerType::getUnqual(module.getContext()),blacklist.size());
 auto *blocked=new GlobalVariable(module,blacklistType,false,GlobalValue::PrivateLinkage,ConstantArray::get(blacklistType,blacklist),"__ebpfos_epoch_kprobe_blacklist");
 blocked->setSection("_kprobe_blacklist");blocked->setAlignment(Align(8));appendToCompilerUsed(module,{table,count,offsetTable,blocked});
 receipt["previous_reservations"]=before;receipt["added_reservations"]=fresh.size();receipt["reservations"]=functions.size();
}
}
int main(int argc,char **argv)try {
 LLVMContext context;SMDiagnostic diagnostic;
 if(argc==6&&StringRef(argv[1])=="--reserve") {
  auto module=parseIRFile(argv[2],diagnostic,context);if(!module)throw std::runtime_error("native input unavailable");
  json::Object result;reserve(*module,argv[3],result);write(*module,argv[4]);report(argv[5],std::move(result));return 0;
 }
 if(argc!=9){errs()<<"native-epoch OLD_SOURCE.bc OLD_RECORDS.json NEW_SOURCE.bc NEW_RECORDS.json OUTPUT.bc MANIFEST.tsv ROOTS.txt REPORT.json\n"
  "native-epoch --reserve INPUT.bc ROOTS.txt OUTPUT.bc REPORT.json\n";return 2;}
 auto old=parseIRFile(argv[1],diagnostic,context),next=parseIRFile(argv[3],diagnostic,context);
 if(!old||!next)throw std::runtime_error("source inputs unavailable");
 auto oldRecords=readJSON(argv[2]),newRecords=readJSON(argv[4]);
 auto contract=ebpfos::migrate::compareEpochModules(*old,oldRecords,*next,newRecords);
 if(!contract.getBoolean("allowed").value_or(false)){report(argv[8],std::move(contract));return 1;}
 optimize(*old);optimize(*next);
 auto before=ebpfos::migrate::analyzeNominal(*old,oldRecords,false),after=ebpfos::migrate::analyzeNominal(*next,newRecords,false);
 auto selected=users(before);if(selected!=users(after))throw std::runtime_error("native accessor set changed");
 ValueToValueMapTy imported;
 for(auto &global:next->globals()) {
  auto *original=old->getGlobalVariable(global.getName(),true);
  std::set<std::pair<Type *,Type *>> seen;
  if(!original||!component_link::sameUnitType(global.getValueType(),original->getValueType(),seen))throw std::runtime_error("native data binding missing: "+global.getName().str());
  imported[&global]=original;
 }
 for(auto &function:*next) {
  auto *original=old->getFunction(function.getName());std::set<std::pair<Type *,Type *>> seen;
  if(!original||!component_link::sameUnitType(function.getFunctionType(),original->getFunctionType(),seen)||function.getCallingConv()!=original->getCallingConv())throw std::runtime_error("native callee binding changed: "+function.getName().str());
  imported[&function]=original;
 }
 for(auto &alias:next->aliases()) {
  auto *original=old->getNamedAlias(alias.getName());if(!original)throw std::runtime_error("native alias binding missing");imported[&alias]=original;
 }
 std::ofstream manifest(argv[6]),roots(argv[7]);if(!manifest||!roots)throw std::runtime_error("native output unavailable");
 SmallVector<GlobalValue *,64> keep;json::Array functions,getters;unsigned index=0;
 for(auto &name:selected) {
  auto *original=old->getFunction(name),*candidate=next->getFunction(name);
  if(!original||!candidate||original->isDeclaration()||candidate->isDeclaration()||original->getCallingConv()!=CallingConv::C||original->isVarArg()||
     original->hasFnAttribute(Attribute::AlwaysInline))throw std::runtime_error("source ABI must be retained before optimization: "+name);
  std::string versions[2];roots<<name<<'\n';
  for(unsigned generation=0;generation<2;++generation) {
   auto prefix="__ebpfos_epoch_v"+std::to_string(generation+1)+"_"+std::to_string(index);
   if(old->getNamedValue(prefix))throw std::runtime_error("native epoch name collision");
   auto *version=Function::Create(candidate->getFunctionType(),GlobalValue::ExternalLinkage,prefix,*old);
   version->copyAttributesFrom(candidate);version->setLinkage(GlobalValue::ExternalLinkage);version->setDSOLocal(true);
   ValueToValueMapTy values;for(auto entry:imported)values[entry.first]=entry.second;
   auto argument=version->arg_begin();for(auto &parameter:candidate->args())values[&parameter]=&*argument++;
   SmallVector<ReturnInst *,8> returns;CloneFunctionInto(version,candidate,values,CloneFunctionChangeType::DifferentModule,returns);
   if(auto *scope=version->getSubprogram()){scope->replaceOperandWith(2,MDString::get(context,prefix));scope->replaceLinkageName(MDString::get(context,prefix));}
   keep.push_back(version);roots<<prefix<<'\n';versions[generation]=prefix;
  }
  manifest<<name<<'\t'<<versions[0]<<'\t'<<versions[1]<<'\n';
  functions.push_back(json::Object{{"source",name},{"function",name},{"first",versions[0]},{"second",versions[1]},
   {"status","compiled_ir"},{"entry_offset",ebpfos::native_set::nativeEntryLandingPadBytes(*original)}});++index;
  if(auto observer=getter(*original,before)) {
   (*observer)["first"]=versions[0];(*observer)["second"]=versions[1];getters.push_back(std::move(*observer));
  }
 }
 appendToCompilerUsed(*old,keep);write(*old,argv[5]);
 report(argv[8],json::Object{{"contract",std::move(contract)},{"original_population",std::move(before)},
  {"candidate_population",std::move(after)},{"functions",std::move(functions)},{"getters",std::move(getters)},
  {"source_accessors",selected.size()},{"native_generations",2},{"shared_original_storage",true},
  {"scope","native staged epoch preparation; no publication or verifier admission"}});return 0;
}catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
