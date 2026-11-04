// SPDX-License-Identifier: GPL-2.0-only
// An epoch-only contract for closed scalar globals under a field permutation.
// The actual input IR is never changed or emitted. Temporary comparison
// functions name fields in the original layout; stock LLVM compares them.
#include "../../../../tools/componentizer/migrate/nominal_population.h"
#include "../../../../tools/componentizer/migrate/epoch_equivalence.h"
#include "../../../../tools/componentizer/native_set/native_data.h"
#include "../effects/source_effects_core.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/FunctionComparator.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
using namespace llvm;
namespace source=ebpfos::effects::source;
namespace {
struct Field {std::string name,type;uint64_t offset,bytes;unsigned index;};
struct Object {GlobalVariable *original,*candidate,*common;std::vector<Field> from,to;};
json::Object readJSON(const char *name) {
 auto bytes=MemoryBuffer::getFile(name);if(!bytes)throw std::runtime_error("JSON input unavailable");
 auto parsed=json::parse((*bytes)->getBuffer());
 if(!parsed)throw std::runtime_error(toString(parsed.takeError()));
 auto *object=parsed->getAsObject();if(!object)throw std::runtime_error("JSON object required");
 return std::move(*object);
}
std::vector<Field> fields(GlobalVariable &global) {
 auto *debug=ebpfos::native_set::nativeDataSource(global);
 auto *record=debug?dyn_cast_or_null<DICompositeType>(ebpfos::migrate::unqualified(debug->getType())):nullptr;
 auto *shape=dyn_cast<StructType>(global.getValueType());
 if(!record||!shape||record->getElements().size()!=shape->getNumElements())throw std::runtime_error("missing scalar record layout");
 auto &layout=global.getParent()->getDataLayout();auto *positions=layout.getStructLayout(shape);
 std::vector<Field> result;std::set<std::string> names;
 for(unsigned i=0;i<shape->getNumElements();++i) {
  auto *field=dyn_cast<DIDerivedType>(record->getElements()[i]);
  if(!field||field->getName().empty()||!names.insert(field->getName().str()).second||!shape->getElementType(i)->isIntegerTy())throw std::runtime_error("non-scalar or ambiguous field");
  std::set<DIType *> active;
  auto type=ebpfos::native_set::nativeDataType(field->getBaseType(),shape->getElementType(i),layout,active);
  if(!type)throw std::runtime_error("unsupported scalar field type");
  result.push_back({field->getName().str(),*type,positions->getElementOffset(i),layout.getTypeAllocSize(shape->getElementType(i)).getFixedValue(),i});
 }
 return result;
}
std::string attributes(const Function &function) {
 std::string result;raw_string_ostream out(result);function.getAttributes().print(out);return result;
}
json::Object metadata(const GlobalObject &value) {
 auto &module=*const_cast<Module *>(value.getParent());source::Reader reader(module);
 SmallVector<std::pair<unsigned,MDNode *>,8> attachments;value.getAllMetadata(attachments);
 SmallVector<StringRef,32> names;module.getContext().getMDKindNames(names);json::Object result;
 for(auto &[kind,node]:attachments)if(kind!=LLVMContext::MD_dbg) {
  SmallVector<const Metadata *,8> active;result[names[kind].str()]=reader.primitiveMetadata(node,active);
 }
 if(value.hasComdat())result["comdat"]=json::Object{{"name",value.getComdat()->getName().str()},
  {"selection",unsigned(value.getComdat()->getSelectionKind())}};
 if(!reader.errors.empty())throw std::runtime_error("unmodeled object metadata");
 return result;
}
json::Object moduleMetadata(Module &module) {
 source::Reader reader(module);json::Object result;
 for(auto &named:module.named_metadata())if(named.getName()!="llvm.dbg.cu") {
  json::Array entries;
  for(auto *node:named.operands()){SmallVector<const Metadata *,8> active;entries.push_back(reader.primitiveMetadata(node,active));}
  result[named.getName().str()]=std::move(entries);
 }
 if(!reader.errors.empty())throw std::runtime_error("unmodeled module metadata");
 return result;
}
bool sameGlobalSource(GlobalVariable &left,GlobalVariable &right) {
 SmallVector<DIGlobalVariableExpression *,2> a,b;left.getDebugInfo(a);right.getDebugInfo(b);
 if(a.size()!=b.size())return false;
 for(unsigned i=0;i<a.size();++i) {
  std::set<std::pair<DIType *,DIType *>> seen;
  if(a[i]->getVariable()->getName()!=b[i]->getVariable()->getName()||
     !component_link::sameSourceType(a[i]->getVariable()->getType(),b[i]->getVariable()->getType(),seen))return false;
 }
 return true;
}
std::string properties(const GlobalValue &value) {
 return std::to_string(unsigned(value.getLinkage()))+":"+std::to_string(unsigned(value.getVisibility()))+":"+
  std::to_string(unsigned(value.getDLLStorageClass()))+":"+std::to_string(unsigned(value.getUnnamedAddr()))+":"+
  std::to_string(value.isDSOLocal())+":"+std::to_string(value.getAddressSpace());
}
Constant *address(GlobalVariable *global,uint64_t offset) {
 if(!offset)return global;
 auto &context=global->getContext();auto *index=ConstantInt::get(Type::getInt64Ty(context),offset);
 return ConstantExpr::getGetElementPtr(Type::getInt8Ty(context),global,index,true);
}
Function *comparison(Function &function,Module &module,ValueToValueMapTy &globals,
                     const std::vector<Object> &objects,bool candidate,unsigned &accesses) {
 ValueToValueMapTy values;
 for(auto entry:globals)values[entry.first]=entry.second;
 auto *copy=Function::Create(function.getFunctionType(),GlobalValue::PrivateLinkage,"comparison",module);
 copy->copyAttributesFrom(&function);auto argument=copy->arg_begin();
 for(auto &original:function.args())values[&original]=&*argument++;
 SmallVector<ReturnInst *,8> returns;
 CloneFunctionInto(copy,&function,values,CloneFunctionChangeType::DifferentModule,returns);
 for(auto &block:function)for(auto &instruction:block) {
  if(isa<DbgInfoIntrinsic>(instruction))continue;
  Value *pointer=nullptr;unsigned operand=0;
  if(auto *load=dyn_cast<LoadInst>(&instruction)){pointer=load->getPointerOperand();operand=LoadInst::getPointerOperandIndex();}
  if(auto *store=dyn_cast<StoreInst>(&instruction)){pointer=store->getPointerOperand();operand=StoreInst::getPointerOperandIndex();}
  if(auto *atomic=dyn_cast<AtomicRMWInst>(&instruction)){pointer=atomic->getPointerOperand();operand=AtomicRMWInst::getPointerOperandIndex();}
  if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction)){pointer=atomic->getPointerOperand();operand=AtomicCmpXchgInst::getPointerOperandIndex();}
  if(!pointer)continue;
  int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(pointer,offset,function.getParent()->getDataLayout());
  for(auto &object:objects)if(base==(candidate?object.candidate:object.original)) {
   auto &layout=candidate?object.to:object.from;const Field *selected=nullptr;
   for(auto &field:layout)if(offset>=int64_t(field.offset)&&uint64_t(offset)-field.offset<field.bytes)selected=&field;
   if(!selected)throw std::runtime_error("access does not select one field");
   uint64_t originalOffset=0;bool found=false;
   for(auto &field:object.from)if(field.name==selected->name){originalOffset=field.offset+offset-selected->offset;found=true;}
   if(!found)throw std::runtime_error("field lost during comparison");
   auto *cloned=cast<Instruction>(values[&instruction]);cloned->setOperand(operand,address(object.common,originalOffset));++accesses;
  }
 }
 stripDebugInfo(*copy);return copy;
}
}
json::Object ebpfos::migrate::compareEpochModules(Module &original,const json::Object &originalRecords,
                                                Module &candidate,const json::Object &candidateRecords) {
 json::Object report{{"allowed",false},{"contract","closed-scalar-layout-epoch"},
  {"scope","epoch only; object/user closure, migration, context and joint publication still required; never co-running permission"}};
 try {
  auto *old=&original,*next=&candidate;auto &context=old->getContext();
  if(&context!=&next->getContext())throw std::runtime_error("comparison requires one LLVM context");
  if(old->getTargetTriple()!=next->getTargetTriple()||old->getDataLayoutStr()!=next->getDataLayoutStr()||old->getModuleInlineAsm()!=next->getModuleInlineAsm())throw std::runtime_error("module target or assembly differs");
  if(json::Value(moduleMetadata(*old))!=json::Value(moduleMetadata(*next)))throw std::runtime_error("module metadata differs");
  if(!old->ifunc_empty()||!next->ifunc_empty())throw std::runtime_error("module ifunc unsupported");
  auto before=ebpfos::migrate::analyzeNominal(*old,originalRecords);
  auto after=ebpfos::migrate::analyzeNominal(*next,candidateRecords);
  report["original_population"]=json::Value(std::move(before));report["candidate_population"]=json::Value(std::move(after));
  auto *a=report.getObject("original_population"),*b=report.getObject("candidate_population");
  auto *records=a->getArray("records"),*newRecords=b->getArray("records");
  if(records->empty()||records->size()!=newRecords->size()||a->getInteger("ir_candidates")!=int64_t(records->size())||b->getInteger("ir_candidates")!=int64_t(records->size()))throw std::runtime_error("population footprint refused");
  Module common("epoch comparison",context);common.setDataLayout(old->getDataLayout());common.setTargetTriple(old->getTargetTriple());
  ValueToValueMapTy globals;std::vector<Object> objects;std::set<GlobalVariable *> changed;unsigned moved=0;
  for(auto &row:*records) {
   auto &record=*row.getAsObject();const json::Object *target=nullptr;
   for(auto &candidate:*newRecords) {
    auto *entry=candidate.getAsObject();
    if(entry->getString("name")==record.getString("name")&&entry->getString("file")==record.getString("file")&&entry->getInteger("line")==record.getInteger("line")) {
     if(target)throw std::runtime_error("ambiguous candidate record");target=entry;
    }
   }
   if(!target)throw std::runtime_error("candidate record missing");
   std::set<std::string> symbols,newSymbols;
   for(auto &value:*record.getArray("objects"))symbols.insert(value.getAsObject()->getString("symbol")->str());
   for(auto &value:*target->getArray("objects"))newSymbols.insert(value.getAsObject()->getString("symbol")->str());
   if(symbols!=newSymbols)throw std::runtime_error("object population changed");
   for(auto &name:symbols) {
    Object object{old->getGlobalVariable(name,true),next->getGlobalVariable(name,true),nullptr,{},{}};
    object.from=fields(*object.original);object.to=fields(*object.candidate);
    if(object.from.size()!=object.to.size())throw std::runtime_error("field population changed");
    for(auto &field:object.from) {
     auto match=std::find_if(object.to.begin(),object.to.end(),[&](const auto &other){return other.name==field.name;});
     if(match==object.to.end()||match->type!=field.type||match->bytes!=field.bytes)throw std::runtime_error("field type changed");
     moved+=field.offset!=match->offset;
     auto *left=object.original->getInitializer()->getAggregateElement(field.index);
     auto *right=object.candidate->getInitializer()->getAggregateElement(match->index);
     if(!left||!right||source::codeConstant(left)!=source::codeConstant(right))throw std::runtime_error("logical initializer changed");
    }
    changed.insert(object.original);objects.push_back(std::move(object));
   }
  }
  if(!moved)throw std::runtime_error("layout unchanged");
  if(old->global_size()!=next->global_size()||old->size()!=next->size()||old->alias_size()!=next->alias_size())throw std::runtime_error("module definitions changed");
  for(auto &global:old->globals()) {
   auto *other=next->getGlobalVariable(global.getName(),true);
   if(!other||source::codeType(global.getValueType())!=source::codeType(other->getValueType())||properties(global)!=properties(*other)||
      global.isDeclaration()!=other->isDeclaration()||global.isConstant()!=other->isConstant()||global.getAlign()!=other->getAlign()||
      global.getSection()!=other->getSection()||global.getThreadLocalMode()!=other->getThreadLocalMode()||global.isExternallyInitialized()!=other->isExternallyInitialized()||
      json::Value(metadata(global))!=json::Value(metadata(*other))||(!changed.count(&global)&&!sameGlobalSource(global,*other)))throw std::runtime_error("global storage changed: "+global.getName().str());
   if(global.hasInitializer()&&!changed.count(&global)&&source::codeConstant(global.getInitializer())!=source::codeConstant(other->getInitializer()))throw std::runtime_error("unrelated initializer changed: "+global.getName().str());
   auto *shared=new GlobalVariable(common,global.getValueType(),global.isConstant(),GlobalValue::ExternalLinkage,nullptr,global.getName());
   globals[&global]=shared;globals[other]=shared;
   for(auto &object:objects)if(object.original==&global)object.common=shared;
  }
  for(auto &function:*old) {
   auto *other=next->getFunction(function.getName());
   if(!other||function.isDeclaration()!=other->isDeclaration()||source::codeType(function.getFunctionType())!=source::codeType(other->getFunctionType())||
      properties(function)!=properties(*other)||attributes(function)!=attributes(*other)||function.getCallingConv()!=other->getCallingConv()||
      !component_link::sameUnitSourceTypes(function,*other)||function.getSection()!=other->getSection()||function.getAlign()!=other->getAlign()||
      json::Value(metadata(function))!=json::Value(metadata(*other))||function.hasGC()!=other->hasGC()||
      (function.hasGC()&&function.getGC()!=other->getGC())||function.hasPersonalityFn()!=other->hasPersonalityFn()||
      (function.hasPersonalityFn()&&source::codeConstant(function.getPersonalityFn())!=source::codeConstant(other->getPersonalityFn()))||
      function.hasPrefixData()!=other->hasPrefixData()||(function.hasPrefixData()&&source::codeConstant(function.getPrefixData())!=source::codeConstant(other->getPrefixData()))||
      function.hasPrologueData()!=other->hasPrologueData()||(function.hasPrologueData()&&source::codeConstant(function.getPrologueData())!=source::codeConstant(other->getPrologueData())))throw std::runtime_error("function signature changed: "+function.getName().str());
   auto *shared=Function::Create(function.getFunctionType(),GlobalValue::ExternalLinkage,function.getName(),common);
   globals[&function]=shared;globals[other]=shared;
  }
  for(auto &alias:old->aliases()) {
   auto *other=next->getNamedAlias(alias.getName());
   if(!other||properties(alias)!=properties(*other)||source::codeType(alias.getValueType())!=source::codeType(other->getValueType())||source::codeConstant(alias.getAliasee())!=source::codeConstant(other->getAliasee()))throw std::runtime_error("alias changed");
   auto *shared=GlobalAlias::create(alias.getValueType(),alias.getAddressSpace(),alias.getLinkage(),alias.getName(),nullptr,&common);
   globals[&alias]=shared;globals[other]=shared;
  }
  for(auto &alias:old->aliases())cast<GlobalAlias>(globals[&alias])->setAliasee(cast<Constant>(MapValue(alias.getAliasee(),globals)));
  GlobalNumberState numbers;unsigned checked=0,accesses=0;json::Array comparisons;
  for(auto &function:*old)if(!function.isDeclaration()) {
   auto *left=comparison(function,common,globals,objects,false,accesses);
   auto *right=comparison(*next->getFunction(function.getName()),common,globals,objects,true,accesses);
   auto equal=FunctionComparator(left,right,&numbers).compare()==0;
   comparisons.push_back(json::Object{{"function",function.getName().str()},{"equal",equal}});++checked;
   left->eraseFromParent();right->eraseFromParent();
  }
  bool equal=true;for(auto &row:comparisons)equal&=row.getAsObject()->getBoolean("equal").value_or(false);
  report["functions"]=std::move(comparisons);report["compared_functions"]=checked;report["field_accesses"]=accesses;report["moved_fields"]=moved;
  report["allowed"]=equal;report["reason"]=equal?"layout_epoch_bodies_equal":"body_differs";
 }catch(const std::exception &error){report["reason"]=std::string(error.what());}
 return report;
}
#ifndef EBPFOS_EPOCH_EQUIVALENCE_LIBRARY
int main(int argc,char **argv) {
 if(argc!=6){errs()<<"epoch-equivalence OLD.bc OLD_RECORDS.json NEW.bc NEW_RECORDS.json REPORT.json\n";return 2;}
 json::Object report;
 try {
  LLVMContext context;SMDiagnostic diagnostic;
  auto old=parseIRFile(argv[1],diagnostic,context),next=parseIRFile(argv[3],diagnostic,context);
  if(!old||!next)throw std::runtime_error("LLVM input unavailable");
  report=ebpfos::migrate::compareEpochModules(*old,readJSON(argv[2]),*next,readJSON(argv[4]));
 }catch(const std::exception &error){report["allowed"]=false;report["reason"]=std::string(error.what());}
 bool allowed=report.getBoolean("allowed").value_or(false);
 std::error_code error;raw_fd_ostream out(argv[5],error);if(error){errs()<<error.message();return 2;}
 out<<json::Value(std::move(report))<<'\n';return allowed?0:1;
}
#endif
