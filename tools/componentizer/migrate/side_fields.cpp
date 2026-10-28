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
namespace {
DIType *plain(DIType *type) {
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
  auto tag=derived->getTag();
  if(tag!=dwarf::DW_TAG_const_type&&tag!=dwarf::DW_TAG_volatile_type&&
     tag!=dwarf::DW_TAG_restrict_type&&tag!=dwarf::DW_TAG_typedef)break;
  type=derived->getBaseType();
 }
 return type;
}
std::set<std::string> names(GlobalVariable &global) {
 SmallVector<DIGlobalVariableExpression *,2> info;global.getDebugInfo(info);
 std::set<std::string> result;if(info.size()!=1)return result;
 auto *type=dyn_cast_or_null<DICompositeType>(plain(info[0]->getVariable()->getType()));
 if(type)for(auto *node:type->getElements())if(auto *field=dyn_cast<DIDerivedType>(node))
  if(field->getTag()==dwarf::DW_TAG_member)result.insert(field->getName().str());
 return result;
}
struct Field {std::string name;uint64_t offset,size;unsigned index;DIType *debug;Type *type;};
struct Record {GlobalVariable *global;DIGlobalVariableExpression *debug;std::map<std::string,Field> fields;};
Record record(GlobalVariable &global,const DataLayout &layout) {
 auto *type=dyn_cast<StructType>(global.getValueType());
 SmallVector<DIGlobalVariableExpression *,2> info;global.getDebugInfo(info);
 if(!type||!type->isSized()||info.size()!=1)throw std::runtime_error("record needs one source declaration");
 auto *debug=dyn_cast_or_null<DICompositeType>(plain(info[0]->getVariable()->getType()));
 if(!debug||debug->getTag()!=dwarf::DW_TAG_structure_type||debug->isForwardDecl()||
    debug->getSizeInBits()!=layout.getTypeAllocSizeInBits(type))throw std::runtime_error("incomplete source record");
 Record result{&global,info[0],{}};auto *positions=layout.getStructLayout(type);
 for(auto *node:debug->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
  if(member->getTag()!=dwarf::DW_TAG_member)continue;
  auto *scalar=dyn_cast_or_null<DIBasicType>(plain(member->getBaseType()));
  auto bits=member->getSizeInBits();
  if(!scalar||!member->getName().size()||member->isBitField()||member->getOffsetInBits()%8||
     (bits!=8&&bits!=16&&bits!=32&&bits!=64)||scalar->getSizeInBits()!=bits||
     (scalar->getEncoding()!=dwarf::DW_ATE_unsigned&&scalar->getEncoding()!=dwarf::DW_ATE_signed))
   throw std::runtime_error("side fields require byte-aligned full-width integers");
  unsigned index=type->getNumElements();
  for(unsigned i=0;i<type->getNumElements();++i)
   if(positions->getElementOffsetInBits(i)==member->getOffsetInBits()&&type->getElementType(i)->isIntegerTy(bits))index=i;
  if(index==type->getNumElements())throw std::runtime_error("source field has no exact IR cell");
  Field field{member->getName().str(),member->getOffsetInBits()/8,bits/8,index,member->getBaseType(),type->getElementType(index)};
  if(!result.fields.emplace(field.name,field).second)throw std::runtime_error("ambiguous field name");
 }
 if(result.fields.empty())throw std::runtime_error("empty scalar record");
 return result;
}
bool retention(User *value,std::set<User *> seen={}) {
 if(!seen.insert(value).second)return false;
 if(auto *global=dyn_cast<GlobalVariable>(value))return global->getName()=="llvm.used"||global->getName()=="llvm.compiler.used";
 if(!isa<Constant>(value)||value->use_empty())return false;
 for(auto *user:value->users())if(!retention(user,seen))return false;
 return true;
}
struct Access {Instruction *instruction;Field *field;};
std::vector<Access> accesses(Record &record,const DataLayout &layout) {
 std::vector<Access> result;std::set<Value *> seen;SmallVector<Value *,16> pending{record.global};
 while(!pending.empty()) {
  auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
  for(auto *user:value->users()) {
   if(retention(user))continue;
   if(auto *gep=dyn_cast<GEPOperator>(user)) {
    if(gep->getPointerOperand()!=value||!gep->hasAllConstantIndices())throw std::runtime_error("dynamic object reference needs another side-storage policy");
    pending.push_back(cast<Value>(user));continue;
   }
   Instruction *memory=dyn_cast<Instruction>(user);Value *pointer=nullptr;Type *type=nullptr;
   if(auto *load=dyn_cast_or_null<LoadInst>(memory)){pointer=load->getPointerOperand();type=load->getType();}
   else if(auto *store=dyn_cast_or_null<StoreInst>(memory)){pointer=store->getPointerOperand();type=store->getValueOperand()->getType();}
   else if(auto *atomic=dyn_cast_or_null<AtomicRMWInst>(memory)){pointer=atomic->getPointerOperand();type=atomic->getValOperand()->getType();}
   else if(auto *atomic=dyn_cast_or_null<AtomicCmpXchgInst>(memory)){pointer=atomic->getPointerOperand();type=atomic->getNewValOperand()->getType();}
   else if(isa<DbgInfoIntrinsic>(user))continue;
   if(pointer!=value||!type||!type->isIntegerTy())throw std::runtime_error("escaping or aggregate object reference needs another policy");
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(pointer,offset,layout);
   Field *field=nullptr;
   for(auto &[name,candidate]:record.fields)if(offset>=0&&candidate.offset==uint64_t(offset)&&
      candidate.size*8==type->getIntegerBitWidth())field=&candidate;
   if(base!=record.global||!field)throw std::runtime_error("access is not one complete scalar field");
   result.push_back({memory,field});
  }
 }
 return result;
}
void unit(Module &module,DIGlobalVariableExpression *variable) {
 DIScope *scope=variable->getVariable()->getScope();DICompileUnit *cu=nullptr;
 while(scope) {
  if((cu=dyn_cast<DICompileUnit>(scope)))break;
  if(auto *function=dyn_cast<DISubprogram>(scope)){cu=function->getUnit();break;}
  scope=scope->getScope();
 }
 if(!cu)throw std::runtime_error("original storage has no compile unit");
 auto *units=module.getOrInsertNamedMetadata("llvm.dbg.cu");
 for(auto *existing:units->operands())if(existing==cu)return;
 units->addOperand(cu);
}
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
    auto *a=cast<DIBasicType>(plain(field.debug)),*b=cast<DIBasicType>(plain(found->second.debug));
    if(field.size!=found->second.size||a->getEncoding()!=b->getEncoding())throw std::runtime_error("changed field representation requires migration");
   }
   for(auto &[name,field]:after.fields)if(!before.fields.count(name)) {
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
   unit(*next,plan.before.debug);native->addDebugInfo(plan.before.debug);
   // Preserve the original source's writer set, never infer authority from
   // the changed body. The native binder resolves this object before BTF tags.
   for(auto access:accesses(plan.before,old->getDataLayout())) {
    if(isa<LoadInst>(access.instruction))continue;
    auto *function=next->getFunction(access.instruction->getFunction()->getName());
    if(!function||function->isDeclaration())continue;
    SmallVector<Metadata *,8> writes;
    if(auto *existing=function->getMetadata("ebpfos.side.writes"))
     for(auto &entry:existing->operands())writes.push_back(entry.get());
    writes.push_back(MDNode::get(context,{ValueAsMetadata::get(native),MDString::get(context,access.field->name)}));
    function->setMetadata("ebpfos.side.writes",MDNode::get(context,writes));
   }
   std::map<std::string,GlobalVariable *> sides;
   for(auto &name:plan.added) {
    auto &field=plan.after.fields.at(name);auto label="__side_"+object+"_"+name;
    auto *value=new GlobalVariable(*next,field.type,false,GlobalValue::ExternalLinkage,
       source->getInitializer()->getAggregateElement(field.index),label);
    value->setAlignment(layout.getABITypeAlign(field.type));value->setSection(".data.side."+object+"."+name);
    value->setMetadata("ebpfos.side.storage",MDNode::get(context,{ValueAsMetadata::get(native),MDString::get(context,name),MDString::get(context,object)}));
    value->addDebugInfo(debug.createGlobalVariableExpression(cu,label,label,file,1,field.debug,false));
    sides[name]=value;
    storage.push_back(json::Object{{"object",object},{"field",name},{"symbol",label},
       {"bytes",int64_t(field.size)},{"section",value->getSection().str()}});
   }
   for(auto access:plan.memory) {
    IRBuilder<> builder(access.instruction);Value *pointer;
    if(auto found=sides.find(access.field->name);found!=sides.end())pointer=found->second;
    else pointer=builder.CreateGEP(builder.getInt8Ty(),native,builder.getInt64(plan.before.fields.at(access.field->name).offset));
    Align available=sides.count(access.field->name) ? layout.getABITypeAlign(access.field->type) :
      commonAlignment(plan.before.global->getAlign().valueOrOne(),plan.before.fields.at(access.field->name).offset);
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
    rewritten.push_back(json::Object{{"object",object},{"field",access.field->name},
       {"function",access.instruction->getFunction()->getName().str()},{"side",sides.count(access.field->name)!=0}});
   }
   source->replaceAllUsesWith(native);source->eraseFromParent();native->setName(object);
  }
  debug.finalize();
  if(verifyModule(*next,&errs()))return 1;
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 2;WriteBitcodeToFile(*next,output);output.close();
  raw_fd_ostream report(argv[4],error);if(error)return 2;
  report<<json::Value(json::Object{{"storage",std::move(storage)},{"accesses",std::move(rewritten)},
   {"scope","static scalar objects; retained fields stay native; allocation/free and map sharing belong to the loader"}})<<'\n';
 } catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
 return 0;
}
