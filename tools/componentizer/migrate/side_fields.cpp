// SPDX-License-Identifier: GPL-2.0-only
// Split added scalar fields of static objects from their original storage.
// Original fields remain native imports; only additions become BPF data.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/Alignment.h"
#include <map>
#include <set>
#include <stdexcept>
using namespace llvm;
#include "field_records.h"
namespace {
struct Plan {Record before,after;std::vector<Access> memory;std::set<std::string> added;};
}
int main(int argc,char **argv) {
 if(argc!=5){errs()<<"side-fields ORIGINAL_SOURCE.bc NEW_SOURCE.bc OUTPUT.bc REPORT.json\n";return 2;}
 try {
  LLVMContext context;SMDiagnostic diagnostic;
  auto old=parseIRFile(argv[1],diagnostic,context),next=parseIRFile(argv[2],diagnostic,context);
  if(!old||!next){diagnostic.print(argv[0],errs());return 2;}
  const auto &layout=next->getDataLayout();std::vector<Plan> plans;
  // Plan the complete supplied component before rewriting any field.
  for(auto &global:next->globals()) {
   auto *original=old->getGlobalVariable(global.getName(),true);
   if(!original||!global.hasInitializer()||!original->hasInitializer()||
      !isa<StructType>(global.getValueType())||!isa<StructType>(original->getValueType()))continue;
   auto previous=names(*original),current=names(global);
   if(previous.empty()||llvm::none_of(current,[&](auto &name){return !previous.count(name);}))continue;
   if(global.isThreadLocal()||global.getAddressSpace()||global.isConstant()||original->isConstant())
    throw std::runtime_error("side storage needs an ordinary mutable static object");
   auto before=record(*original,old->getDataLayout()),after=record(global,layout);
   std::set<std::string> added;
   for(auto &[name,field]:before.fields) {
    auto found=after.fields.find(name);
    if(found==after.fields.end())throw std::runtime_error("removed field requires migration");
    if(!sameFieldType(field,found->second))throw std::runtime_error("changed field representation requires migration");
   }
   for(auto &[name,field]:after.fields)if(!before.fields.count(name)) {
    if(!scalarInteger(field))throw std::runtime_error("added side field needs a full-width integer");
    if(!isa_and_nonnull<ConstantInt>(global.getInitializer()->getAggregateElement(field.index)))
     throw std::runtime_error("added scalar needs a constant initial value");
    added.insert(name);
   }
   if(added.empty())continue;
   auto memory=accesses(after,layout);plans.push_back({std::move(before),std::move(after),std::move(memory),std::move(added)});
  }
  DIBuilder debug(*next,true);auto *file=debug.createFile("component-side-fields",".");
  auto *cu=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"LLVM side-field lowering",false,"",0);
  json::Array storage,rewritten;
  for(auto &plan:plans) {
   auto *source=plan.after.global;std::string object=source->getName().str();
   auto *native=new GlobalVariable(*next,plan.before.global->getValueType(),false,
       GlobalValue::ExternalLinkage,nullptr,object+".native");
   native->setDSOLocal(false);native->setAlignment(plan.before.global->getAlign());
   nativeStorageBinding(*native,*plan.before.global);
   unit(*next,plan.before.debug);native->addDebugInfo(plan.before.debug);
   // Preserve the original source's writer set, never infer authority from
   // the changed body. The native binder resolves this object before BTF tags.
   originalWrites(plan.before,old->getDataLayout(),native,*next);
   std::map<std::string,GlobalVariable *> sides;
   for(auto &name:plan.added) {
    auto &field=plan.after.fields.at(name);auto label="__side_"+object+"_"+name;
    auto *value=new GlobalVariable(*next,field.type,false,GlobalValue::ExternalLinkage,
       source->getInitializer()->getAggregateElement(field.index),label);
    nativeStorageBinding(*value,*source);
    value->setAlignment(layout.getABITypeAlign(field.type));value->setSection(".data.side."+object+"."+name);
    value->setMetadata("ebpfos.side.storage",MDNode::get(context,{ValueAsMetadata::get(native),MDString::get(context,name),MDString::get(context,object)}));
    value->addDebugInfo(debug.createGlobalVariableExpression(cu,label,label,file,1,field.debug,false));
    sides[name]=value;
    auto *description=cast<DICompositeType>(plain(plan.after.debug->getVariable()->getType()));
    storage.push_back(json::Object{{"object",object},{"type",description->getName()},{"field",name},{"symbol",label},
       {"bytes",int64_t(field.size)},{"section",value->getSection().str()}});
   }
   for(auto access:plan.memory) {
    IRBuilder<> builder(access.instruction);Value *pointer;
    if(auto found=sides.find(access.field->name);found!=sides.end())pointer=found->second;
    else pointer=builder.CreateGEP(builder.getInt8Ty(),native,builder.getInt64(plan.before.fields.at(access.field->name).offset));
    pointer=fieldSlicePointer(builder,pointer,access);
    Align available=sides.count(access.field->name) ? layout.getABITypeAlign(access.field->type) :
      commonAlignment(plan.before.global->getAlign().valueOrOne(),plan.before.fields.at(access.field->name).offset);
    available=fieldSliceAlignment(available,access);
    bool projected=rebaseFieldAddress(access,pointer,available);
    if(!projected) {
    if(auto *load=dyn_cast<LoadInst>(access.instruction)){
     if(load->isAtomic()&&load->getAlign()>available)throw std::runtime_error("native atomic field alignment is insufficient");
     load->setOperand(0,pointer);load->setAlignment(std::min(load->getAlign(),available));
    } else if(auto *store=dyn_cast<StoreInst>(access.instruction)){
     if(store->isAtomic()&&store->getAlign()>available)throw std::runtime_error("native atomic field alignment is insufficient");
     store->setOperand(1,pointer);store->setAlignment(std::min(store->getAlign(),available));
    } else {
     if((isa<AtomicRMWInst>(access.instruction)&&cast<AtomicRMWInst>(access.instruction)->getAlign()>available)||
        (isa<AtomicCmpXchgInst>(access.instruction)&&cast<AtomicCmpXchgInst>(access.instruction)->getAlign()>available))
      throw std::runtime_error("native atomic field alignment is insufficient");
     access.instruction->setOperand(0,pointer);
    }
    }
    rewritten.push_back(json::Object{{"object",object},{"field",access.field->name},
       {"function",access.function()->getName().str()},{"side",sides.count(access.field->name)!=0}});
   }
   source->replaceAllUsesWith(native);source->eraseFromParent();native->setName(object);
  }
  debug.finalize();
  
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 2;WriteBitcodeToFile(*next,output);output.close();
  raw_fd_ostream report(argv[4],error);if(error)return 2;
  report<<json::Value(json::Object{{"storage",std::move(storage)},{"accesses",std::move(rewritten)},
   {"scope","added static scalar fields with retained scalar accesses and pointer loads; retained fields stay native; allocation/free and map sharing belong to the loader"}})<<'\n';
 } catch(const std::runtime_error &error){
  errs()<<error.what()<<'\n';std::error_code io;raw_fd_ostream report(argv[4],io);
  if(io)return 2;
  report<<json::Value(json::Object{{"status","unsupported"},{"reason",error.what()}})<<'\n';return 1;
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 2;}
 return 0;
}
