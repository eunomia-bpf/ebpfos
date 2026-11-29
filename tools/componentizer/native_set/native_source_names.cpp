// SPDX-License-Identifier: GPL-2.0-only
// Join source definitions by their declaration and compilation unit, not a
// linker-assigned numeric suffix. All renaming precedes native code generation.
#include "../debug_linkage.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/ModuleSlotTracker.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/Transforms/Utils/Local.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include "native_alias.h"
#include "source_declaration_debug.h"
#include "../component_link/promoted_pointer_debug.h"
#include <llvm/Transforms/IPO/DeadArgumentElimination.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <fstream>
#include <map>
#include <set>
#include <stdexcept>
#include <tuple>
#include <atomic>
#include <thread>
#include <sched.h>
using namespace llvm;
using Identity=std::tuple<std::string,unsigned,std::string,std::string>;
static Identity identity(Function &function) {
 auto *scope=function.getSubprogram();
 if(!scope)return {};
 return {ebpfos::sourceFilePath(scope->getFile()),scope->getLine(),scope->getName().str(),
         scope->getUnit()?ebpfos::sourceFilePath(scope->getUnit()->getFile()):""};
}
static bool complete(const Identity &key) {
 return !std::get<0>(key).empty()&&std::get<1>(key)&&
        !std::get<2>(key).empty()&&!std::get<3>(key).empty();
}
static void report(StringRef file,json::Object object) {
 std::ofstream output(file.str());output<<formatv("{0:2}\n",json::Value(std::move(object))).str();
 if(!output)throw std::runtime_error("cannot write source-name report");
}
int main(int argc,char **argv)try {
 bool pointerRead=argc==5&&StringRef(argv[1])=="--read-pointer-abi";
 bool read=argc==5&&(StringRef(argv[1])=="--read"||pointerRead);
 bool restore=argc==6&&StringRef(argv[1])=="--restore";
 bool registers=argc==5&&StringRef(argv[1])=="--source-register-abi";
 bool unused=argc==4&&StringRef(argv[1])=="--unused-native-formals";
 bool formals=argc==6&&StringRef(argv[1])=="--source-native-formals";
 bool pointerFields=(argc==6||(argc==7&&StringRef(argv[6])=="--dry-run"))&&StringRef(argv[1])=="--source-native-pointer-fields";
 if(!read&&!restore&&!registers&&!unused&&!formals&&!pointerFields)throw std::runtime_error(
  "native-source-names --read SOURCE.bc NAMES REPORT.json | --restore INPUT.bc IDENTITIES.json OUTPUT.bc REPORT.json");
 if(pointerFields&&argc==7){outs()<<"{\"image_build\":false,\"source_transformation\":false,\"guest\":false}\n";return 0;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[2],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 auto typeText=[](Type *type){std::string text;raw_string_ostream output(text);type->print(output);return text;};
 if(pointerFields) {
  ebpfos::native_set::sourceDeclarationDebug(*module);
  auto bytes=MemoryBuffer::getFile(argv[3]);if(!bytes)throw std::runtime_error("cannot read Native pointer observations");
  auto parsed=json::parse((*bytes)->getBuffer());if(!parsed)throw std::runtime_error(toString(parsed.takeError()));
  auto *object=parsed->getAsObject();auto *rows=object?object->getArray("functions"):nullptr;
  if(!rows)throw std::runtime_error("missing Native pointer observations");
  auto plain=[](DIType *type) {
   while(auto *d=dyn_cast_or_null<DIDerivedType>(type)) {
    unsigned tag=d->getTag();if(tag!=dwarf::DW_TAG_typedef&&tag!=dwarf::DW_TAG_const_type&&
      tag!=dwarf::DW_TAG_volatile_type&&tag!=dwarf::DW_TAG_restrict_type)break;
    type=d->getBaseType();
   }return type;
  };
  DIBuilder debug(*module,true);json::Array changes,unrepresented;
  std::set<std::pair<Function *,unsigned>> projectedFields;
  std::map<std::pair<Function *,unsigned>,json::Object> pendingFields;
  bool progressed=true;
  while(progressed) {
   progressed=false;
   for(auto &value:*rows) {
   auto *row=value.getAsObject();auto name=row?row->getString("function"):std::nullopt;
   auto *function=name?module->getFunction(*name):nullptr;
   auto *scope=function?function->getSubprogram():nullptr;
   auto *inputs=row?row->getArray("incoming_pointer_values"):nullptr;
   if(!scope||!scope->getType()||!inputs||row->getBoolean("local_to_unit")!=true||
      row->getInteger("noncall_users")!=0||row->getInteger("physical_parameters")!=function->arg_size())continue;
   auto signature=scope->getType()->getTypeArray();
   if(signature.size()!=function->arg_size()+1)continue;
   for(auto &item:*inputs) {
    auto *input=item.getAsObject();auto position=input?input->getInteger("argument"):std::nullopt;
    auto *calls=input?input->getArray("calls"):nullptr;
    if(!position||*position<0||unsigned(*position)>=function->arg_size()||!calls||calls->empty())continue;
    unsigned index=unsigned(*position);auto *argument=function->getArg(index);
    auto key=std::make_pair(function,index);
    if(projectedFields.count(key))continue;
    auto *pointer=dyn_cast_or_null<DIDerivedType>(plain(dyn_cast_or_null<DIType>(signature[index+1])));
    auto *record=pointer&&pointer->getTag()==dwarf::DW_TAG_pointer_type?
      dyn_cast_or_null<DICompositeType>(plain(pointer->getBaseType())):nullptr;
    if(!record||!argument->getType()->isPointerTy()||record->getName().empty())continue;
    std::optional<int64_t> offset;bool same=true;
    if(auto *fields=row->getArray("incoming_pointer_fields"))for(auto &entry:*fields)
     if(auto *field=entry.getAsObject())
      if(field->getInteger("argument")==index&&field->getString("source_record")==record->getName())
       offset=field->getInteger("byte_offset");
    std::string prefix="%struct."+record->getName().str()+" = type ";
    if(!offset)for(auto &entry:*calls) {
     auto *call=entry.getAsObject();auto next=call?call->getInteger("load_byte_offset"):std::nullopt;
     auto type=call?call->getString("gep_source_type"):std::nullopt;
     if(!next||*next<0||!type||!type->starts_with(prefix)||(offset&&*offset!=*next)){same=false;break;}
     offset=*next;
    }
    if(!same||!offset)continue;
    DIType *field=nullptr;
    for(Metadata *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
     if(member->getTag()==dwarf::DW_TAG_member&&member->getOffsetInBits()==uint64_t(*offset)*8) {
      auto *p=dyn_cast_or_null<DIDerivedType>(plain(member->getBaseType()));
      if(p&&p->getTag()==dwarf::DW_TAG_pointer_type&&p->getSizeInBits()==64)field=member->getBaseType();
     }
    if(!field)continue;
    SmallVector<LoadInst *,8> loads;SmallVector<Instruction *,8> addresses;
    SmallVector<Value *,8> pending{argument};SmallPtrSet<Value *,16> seen;
    bool expressible=true;
    if(!function->isDeclaration())while(!pending.empty()) {
     auto *current=pending.pop_back_val();if(!seen.insert(current).second)continue;
     for(User *user:current->users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
       if(gep->getPointerOperand()==current&&gep->hasAllConstantIndices()) {
        pending.push_back(gep);addresses.push_back(gep);continue;
       }
      }
      auto *load=dyn_cast<LoadInst>(user);int64_t displacement=0;
      if(!load||load->getPointerOperand()!=current||!load->getType()->isPointerTy()||load->isAtomic()||load->isVolatile()||
         GetPointerBaseWithConstantOffset(load->getPointerOperand(),displacement,module->getDataLayout())!=argument||displacement!=*offset) {
       expressible=false;break;
      }
      loads.push_back(load);
     }
     if(!expressible)break;
    }
    if(!function->isDeclaration()&&(!expressible||loads.empty())) {
     pendingFields.insert_or_assign(key,json::Object{{"function",*name},{"argument",index},{"byte_offset",*offset},
      {"reason","Source formal has uses beyond the observed single pointer field, or is already promoted"}});continue;
    }
    SmallVector<CallBase *,16> sites;
    for(User *user:function->users())if(auto *call=dyn_cast<CallBase>(user))
     if(call->getCalledOperand()==function)sites.push_back(call);
    for(auto *call:sites) {
     IRBuilder<> build(call);auto *address=build.CreateGEP(Type::getInt8Ty(context),call->getArgOperand(index),build.getInt64(*offset));
     auto *loaded=build.CreateLoad(argument->getType(),address);loaded->setAlignment(Align(1));
     call->setArgOperand(index,loaded);call->setAttributes(call->getAttributes().removeParamAttributes(context,index));
    }
    for(Instruction &instruction:instructions(*function))if(auto *binding=dyn_cast<DbgValueInst>(&instruction))
     if(binding->getNumVariableLocationOps()==1&&binding->getValue()==argument)
      binding->replaceVariableLocationOp(argument,UndefValue::get(argument->getType()));
    for(auto *load:loads){load->replaceAllUsesWith(argument);load->eraseFromParent();}
    for(auto *address:llvm::reverse(addresses))if(address->use_empty())address->eraseFromParent();
    if(!function->getMetadata("ebpfos.source.value-abi"))
     function->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{scope->getType()}));
    SmallVector<Metadata *,8> types;for(Metadata *type:scope->getType()->getTypeArray())types.push_back(type);types[index+1]=field;
    scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(types)));
    function->setAttributes(function->getAttributes().removeParamAttributes(context,index));
    projectedFields.insert(key);pendingFields.erase(key);progressed=true;
    changes.push_back(json::Object{{"function",*name},{"argument",index},{"byte_offset",*offset},
      {"source_loads",loads.size()},{"source_calls",sites.size()},{"native_calls",calls->size()},
      {"declaration",function->isDeclaration()}});
   }
  }
  }
  for(auto &entry:pendingFields)unrepresented.push_back(std::move(entry.second));
  debug.finalize();if(verifyModule(*module,&errs()))throw std::runtime_error("invalid pointer-field projection IR");
  std::error_code error;raw_fd_ostream output(argv[4],error);if(error)throw std::runtime_error(error.message());
  WriteBitcodeToFile(*module,output);
  report(argv[5],json::Object{{"changes",std::move(changes)},{"unrepresented",std::move(unrepresented)},
   {"scope","Source definitions and direct calls projected to the pointer-field inputs observed at every retained Native call; no image or loader modification"}});
  return 0;
 }
 if(unused) {
  json::Object functions;
  for(auto &function:*module)if(!function.isDeclaration()) {
   json::Array arguments;
   for(auto &argument:function.args())if(argument.use_empty())arguments.push_back(argument.getArgNo());
   if(!arguments.empty())functions[function.getName()]=json::Object{
    {"type",typeText(function.getFunctionType())},{"unused",std::move(arguments)}};
  }
  report(argv[3],json::Object{{"functions",std::move(functions)},
   {"scope","Unused formal values in retained Native post-LTO definitions; no source or image modification"}});
  return 0;
 }
 if(formals) {
  auto bytes=MemoryBuffer::getFile(argv[3]);if(!bytes)throw std::runtime_error("cannot read Native formals");
  auto parsed=json::parse((*bytes)->getBuffer());if(!parsed)throw std::runtime_error(toString(parsed.takeError()));
  auto *object=parsed->getAsObject();auto *functions=object?object->getObject("functions"):nullptr;
  if(!functions)throw std::runtime_error("missing Native formal observations");
  json::Array changes;
  for(auto &function:*module)if(function.isDeclaration()) {
   auto *record=functions->getObject(function.getName());if(!record)continue;
   auto type=record->getString("type");auto *indices=record->getArray("unused");
   if(!type||*type!=typeText(function.getFunctionType())||!indices)continue;
   for(auto &body:*module)for(auto &block:body)for(auto &instruction:block)
    if(auto *call=dyn_cast<CallBase>(&instruction))if(call->getCalledOperand()->stripPointerCasts()==&function)
     for(auto &value:*indices)if(auto index=value.getAsInteger())if(*index>=0&&unsigned(*index)<function.arg_size()) {
      unsigned position=unsigned(*index);
      // Native's actual body never reads this value. As ordinary LLVM IPO
      // does, eliminate its materialization and its obsolete noundef promise.
      call->setArgOperand(position,PoisonValue::get(call->getArgOperand(position)->getType()));
      call->removeParamAttr(position,Attribute::NoUndef);
      function.removeParamAttr(position,Attribute::NoUndef);
      changes.push_back(json::Object{{"caller",body.getName()},{"callee",function.getName()},
       {"argument",position}});
     }
  }
  std::error_code error;raw_fd_ostream output(argv[4],error);if(error)throw std::runtime_error(error.message());
  WriteBitcodeToFile(*module,output);
  report(argv[5],json::Object{{"changes",std::move(changes)},
   {"scope","External calls to unchanged Native definitions only; same physical LLVM prototype; ordinary unused-value substitution"}});
  return 0;
 }
 if(registers) {
  std::map<std::string,unsigned> before;
  for(auto &function:*module)if(!function.isDeclaration())before[function.getName().str()]=function.arg_size();
  unsigned witnesses=ebpfos::native_set::sourceDeclarationDebug(*module);
  // The original Source capture also retains selected definitions through a
  // metadata-only C function-pointer witness. Its declaration remains in the
  // function's DISubprogram; the witness address must not prevent LLVM from
  // reproducing the image's unused-register elimination.
  SmallVector<GlobalVariable *,8> definitions;
  for(auto &global:module->globals())
   if(global.getName().starts_with("__ebpfos_source_function_type_"))definitions.push_back(&global);
  unsigned definitionWitnesses=0;
  for(auto *global:definitions) {
   removeFromUsedLists(*module,[&](Constant *entry){return entry->stripPointerCasts()==global;});
   global->removeDeadConstantUsers();
   if(global->use_empty()){global->eraseFromParent();++definitionWitnesses;}
  }
  ModuleAnalysisManager analyses;DeadArgumentEliminationPass().run(*module,analyses);
  json::Array changed;
  for(auto &function:*module)if(auto found=before.find(function.getName().str());found!=before.end()&&found->second!=function.arg_size())
   changed.push_back(json::Object{{"function",function.getName()},
    {"before",found->second},{"after",function.arg_size()}});
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 1;
  WriteBitcodeToFile(*module,output);
  report(argv[4],json::Object{{"source_witnesses_consumed",witnesses},
    {"source_definition_witnesses_consumed",definitionWitnesses},{"changed_functions",std::move(changed)}});
  return 0;
 }
 if(read) {
  std::ifstream input(argv[3]);if(!input)throw std::runtime_error("cannot read names");
  std::vector<std::string> requested;std::string name;
  while(input>>name)requested.push_back(name);
  if(!input.eof())throw std::runtime_error("invalid source requests");
  auto describe=[&](const std::string &name) {
   
   auto *function=module->getFunction(name);Identity key=function?identity(*function):Identity{};
   json::Object row{{"function",name},{"status",function&&!function->isDeclaration()&&complete(key)?
    "definition":"missing_complete_source_definition"}};
   if(function&&!function->isDeclaration()&&complete(key)) {
    row["file"]=std::get<0>(key);row["line"]=std::get<1>(key);
    row["source_function"]=std::get<2>(key);row["unit"]=std::get<3>(key);
    row["calling_convention"]=unsigned(function->getCallingConv());
    row["physical_parameters"]=function->arg_size();
    auto *scope=function->getSubprogram();
    row["source_type_entries"]=scope->getType()?scope->getType()->getTypeArray().size():0;
    if(pointerRead) {
     thread_local std::unique_ptr<ModuleSlotTracker> slots;
     if(!slots)slots=std::make_unique<ModuleSlotTracker>(module.get(),false);
     auto plain=[](DIType *type) {
      while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
       unsigned tag=derived->getTag();
       if(tag!=dwarf::DW_TAG_typedef&&tag!=dwarf::DW_TAG_const_type&&
          tag!=dwarf::DW_TAG_volatile_type&&tag!=dwarf::DW_TAG_restrict_type)break;
       type=derived->getBaseType();
      }
      return type;
     };
     json::Array fields;
     json::Array incoming;
     component_link::PointerSourceDescriptions pointers(*module);
     auto signature=scope->getType()?scope->getType()->getTypeArray():DITypeRefArray();
     if(signature.size()==function->arg_size()+1)
      for(auto &argument:function->args())if(argument.getType()->isPointerTy()) {
       json::Array calls;
       for(User *user:function->users())if(auto *call=dyn_cast<CallBase>(user))
        if(call->getCalledOperand()==function && call->arg_size()>argument.getArgNo()) {
         auto *input=call->getArgOperand(argument.getArgNo());std::string text;
         raw_string_ostream stream(text);slots->incorporateFunction(*call->getFunction());
         if(isa<GlobalValue>(input))input->printAsOperand(stream,true,*slots);
         else input->print(stream,*slots,true);
         json::Object observed{{"caller",call->getFunction()->getName()},{"value",text}};
         if(auto *load=dyn_cast<LoadInst>(input)) {
          int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,module->getDataLayout());
          std::string baseText;raw_string_ostream baseStream(baseText);base->printAsOperand(baseStream,true,*slots);
          observed["load_base"]=baseText;observed["load_byte_offset"]=offset;
          if(auto *gep=dyn_cast<GEPOperator>(load->getPointerOperand()))
           observed["gep_source_type"]=typeText(gep->getSourceElementType());
         }
         calls.push_back(std::move(observed));
        }
       incoming.push_back(json::Object{{"argument",argument.getArgNo()},{"calls",std::move(calls)}});
       auto *pointer=dyn_cast_or_null<DIDerivedType>(plain(dyn_cast_or_null<DIType>(signature[argument.getArgNo()+1])));
       auto *record=pointer&&pointer->getTag()==dwarf::DW_TAG_pointer_type?
        dyn_cast_or_null<DICompositeType>(plain(pointer->getBaseType())):nullptr;
       if(!record)continue;
       for(Metadata *item:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(item)) {
        auto *value=dyn_cast_or_null<DIDerivedType>(plain(member->getBaseType()));
        if(member->getTag()!=dwarf::DW_TAG_member||!value||value->getTag()!=dwarf::DW_TAG_pointer_type||member->getOffsetInBits()%8)continue;
        uint64_t offset=member->getOffsetInBits()/8;
        SmallPtrSet<Value *,16> active;
        if(pointers.forwardedField(&argument,record,offset,active))
         fields.push_back(json::Object{{"argument",argument.getArgNo()},{"byte_offset",offset},
          {"source_record",record->getName()},{"field",member->getName()}});
       }
      }
     row["incoming_pointer_fields"]=std::move(fields);
     row["incoming_pointer_values"]=std::move(incoming);
     unsigned noncalls=0;for(User *user:function->users())if(!isa<CallBase>(user))++noncalls;
     row["noncall_users"]=noncalls;
     row["local_to_unit"]=scope->isLocalToUnit();
    }
   }
   return row;
  };
  std::vector<json::Object> observations(requested.size());
  std::atomic<size_t> next{0};
  auto worker=[&](){for(size_t i;(i=next.fetch_add(1))<requested.size();)observations[i]=describe(requested[i]);};
  if(pointerRead) {
   std::vector<std::thread> workers;
   cpu_set_t allowed;CPU_ZERO(&allowed);
   unsigned jobs=sched_getaffinity(0,sizeof(allowed),&allowed)==0?CPU_COUNT(&allowed):std::max(1U,std::thread::hardware_concurrency());
   for(unsigned i=0;i<jobs;++i)workers.emplace_back(worker);
   for(auto &thread:workers)thread.join();
  } else worker();
  json::Array rows;for(auto &row:observations)rows.push_back(std::move(row));
  report(argv[4],json::Object{{"functions",std::move(rows)}});return 0;
 }
 auto bytes=MemoryBuffer::getFile(argv[3]);if(!bytes)throw std::runtime_error("missing source identities");
 auto parsed=json::parse((*bytes)->getBuffer());
 if(!parsed)throw std::runtime_error(toString(parsed.takeError()));
 auto *object=parsed->getAsObject();auto *rows=object?object->getArray("functions"):nullptr;
 if(!rows)throw std::runtime_error("invalid source identities");
 std::map<Identity,std::vector<Function *>> definitions;
 for(auto &function:*module)if(!function.isDeclaration()&&complete(identity(function)))
  definitions[identity(function)].push_back(&function);
 std::map<Function *,std::string> names;std::set<std::string> targets;json::Array records;
 for(auto &value:*rows) {
  auto *row=value.getAsObject();if(!row)throw std::runtime_error("invalid source identity row");
  auto status=row->getString("status");if(status!="definition")continue;
  auto name=row->getString("function"),file=row->getString("file"),
       source=row->getString("source_function"),unit=row->getString("unit");
  auto line=row->getInteger("line");
  if(!name||!file||!source||!unit||!line||*line<=0)throw std::runtime_error("incomplete source identity");
  Identity key{file->str(),unsigned(*line),source->str(),unit->str()};
  auto &found=definitions[key];
  // An upstream edit can move a retained C declaration. Its file, source
  // name and compilation unit still identify that declaration; the old
  // line number is an observation, not a requirement on the new version.
  if(found.empty())for(auto &[candidate,functions]:definitions)
   if(std::get<0>(candidate)==std::get<0>(key) &&
      std::get<2>(candidate)==std::get<2>(key) &&
      std::get<3>(candidate)==std::get<3>(key))
    found.insert(found.end(),functions.begin(),functions.end());
  // The caller supplies identities for its selected source cut. A spelling
  // already present in another TU cannot stand in for a missing declaration.
  if(found.empty())throw std::runtime_error("missing selected source declaration: "+name->str());
  
  auto *function=found[0];auto [where,inserted]=names.emplace(function,name->str());
  if(!inserted&&where->second!=*name)throw std::runtime_error("two names for one source definition");
  if(auto *alias=module->getNamedAlias(*name)) {
   if(ebpfos::native_set::nativeAliasTarget(*alias)!=function)
    throw std::runtime_error("source alias does not name this definition");
   if(ebpfos::native_set::materializeNativeAlias(*module,*name)!=function)
    throw std::runtime_error("cannot retain source alias definition");
  }
  if(function->getName()!=*name) {
   if(!function->hasLocalLinkage())throw std::runtime_error("external source spelling changed");
   records.push_back(json::Object{{"before",function->getName().str()},{"after",name->str()},
     {"file",file->str()},{"line",*line},{"unit",unit->str()}});
  }
 }
 // Vacate only colliding local symbols. LLVM references follow GlobalValue
 // renaming; externally visible function and data names never move.
 for(auto &[function,name]:names)if(auto *other=module->getNamedValue(name))if(other!=function) {
  auto *local=dyn_cast<Function>(other);
  if(!local||!local->hasLocalLinkage())throw std::runtime_error("source name collides with external symbol");
  local->setName("__ebpfos_displaced_local_"+local->getName());
 }
 for(auto &[function,name]:names)if(function->getName()!=name)
  function->setName("__ebpfos_restoring_local_"+function->getName());
 for(auto &[function,name]:names)function->setName(name);
 
 std::error_code error;raw_fd_ostream output(argv[4],error,sys::fs::OF_None);
 if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(*module,output);
 report(argv[5],json::Object{{"matched",names.size()},{"renamed",std::move(records)},
  {"scope","source declaration names only; no ABI, instruction or callable permission change"}});
 return 0;
}catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
