// SPDX-License-Identifier: GPL-2.0-only
// Find the narrow class of layout populations consisting only of private,
// globals with closed field accesses and two equal-storage fields. This is source
// discovery; live code bindings and stopped publication remain linker duties.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "../plan/asm_module_symbols.h"
#include "../component_link/unit_types.h"
#include <functional>
#include <fstream>
#include <map>
#include <set>
using namespace llvm;

static DIType *unqualified(DIType *type) {
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
  auto tag=derived->getTag();
  if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
     tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
  type=derived->getBaseType();
 }
 return type;
}
static bool retention(const User *value,std::set<const User *> seen={}) {
 if(!seen.insert(value).second)return false;
 if(auto *global=dyn_cast<GlobalVariable>(value))
  return global->getName()=="llvm.used" || global->getName()=="llvm.compiler.used";
 if(!isa<Constant>(value) || value->use_empty())return false;
 for(auto *user:value->users())if(!retention(user,seen))return false;
 return true;
}
static bool sameDeclaration(DICompositeType *a,DICompositeType *b) {
 if(a==b)return true;
 if(!a || !b || !a->getFile() || !b->getFile() || !a->getLine() || !b->getLine())return false;
 std::set<std::pair<DIType *,DIType *>> seen;
 return a->getName()==b->getName() && a->getLine()==b->getLine() &&
  a->getSizeInBits()==b->getSizeInBits() &&
  a->getFile()->getFilename()==b->getFile()->getFilename() &&
  a->getFile()->getDirectory()==b->getFile()->getDirectory() &&
  component_link::sameSourceType(a,b,seen,false,true);
}
struct Population {
 StructType *type;
 unsigned first=0,second=0;
 std::set<GlobalVariable *> objects;
 std::set<Function *> users;
 std::set<std::string> failures;
 std::set<DICompositeType *> descriptions;
 std::map<std::string,unsigned> unclosedUses;
 uint64_t accesses=0;
};
int main(int argc,char **argv) {
 if(argc!=2 && !(argc==4 && StringRef(argv[2])=="--assembly-out")) {
  errs()<<"usage: static-population COMPLETE_SOURCE.bc [--assembly-out FILE]\n";return 2;
 }
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 if(argc==4){std::ofstream out(argv[3]);out<<module->getModuleInlineAsm();if(!out)return 3;}
 const auto &layout=module->getDataLayout();DebugInfoFinder debug;debug.processModule(*module);
 if(Triple(module->getTargetTriple()).getArch()!=Triple::x86_64) {
  errs()<<"module assembly discovery currently requires the x86-64 backend\n";return 2;
 }
 auto assembly=asm_lifter::readModuleSymbols(module->getModuleInlineAsm());
 std::map<StructType *,Population> populations;
 for(auto *type:module->getIdentifiedStructTypes()) {
  if(type->isOpaque() || type->getNumElements()<2)continue;
  Population population{type};
  for(auto *element:type->elements())if(!element->isSized() || layout.getTypeAllocSize(element).isScalable())
   population.failures.insert("unsized_or_scalable_field");
  if(!population.failures.empty()){populations.emplace(type,std::move(population));continue;}
  for(unsigned i=0;i<type->getNumElements() && !population.second;++i)
   for(unsigned j=i+1;j<type->getNumElements();++j) {
    auto *a=type->getElementType(i),*b=type->getElementType(j);
    if(layout.getTypeAllocSize(a).getFixedValue() &&
       layout.getTypeAllocSize(a)==layout.getTypeAllocSize(b) &&
       layout.getABITypeAlign(a)==layout.getABITypeAlign(b)) {
     population.first=i;population.second=j;break;
    }
   }
  if(!population.second)population.failures.insert("no_equal_storage_field_pair");
  populations.emplace(type,std::move(population));
 }
 std::set<StructType *> flat;
 for(auto &[type,population]:populations)if(population.failures.empty())flat.insert(type);
 std::map<Type *,std::set<StructType *>> nested;
 std::function<const std::set<StructType *> &(Type *)> records=[&](Type *type)->const std::set<StructType *> & {
  auto found=nested.find(type);if(found!=nested.end())return found->second;
  auto &result=nested[type];
  if(auto *array=dyn_cast<ArrayType>(type))result=records(array->getElementType());
  if(auto *structure=dyn_cast<StructType>(type)) {
   if(flat.count(structure))result.insert(structure);
   if(!structure->isOpaque())for(auto *element:structure->elements()) {
    const auto &children=records(element);result.insert(children.begin(),children.end());
   }
  }
  return result;
 };
 std::map<StructType *,std::set<std::string>> objectFailures;
 // Read instructions once for the whole image. Repeating this walk per
 // record makes a population census unnecessarily quadratic.
 for(auto &function:*module) {
  for(auto *type:records(function.getReturnType()))objectFailures[type].insert("by_value_interface");
  for(auto &argument:function.args())for(auto *type:records(argument.getType()))
   objectFailures[type].insert("by_value_interface");
  for(auto &instruction:instructions(function)) {
   if(auto *allocation=dyn_cast<AllocaInst>(&instruction))
    for(auto *type:records(allocation->getAllocatedType()))objectFailures[type].insert("stack_population");
   if(auto *gep=dyn_cast<GetElementPtrInst>(&instruction))
    for(auto *type:records(gep->getSourceElementType())) {
     auto *base=dyn_cast<GlobalVariable>(getUnderlyingObject(gep->getPointerOperand()));
     if(!base || base->getValueType()!=type)objectFailures[type].insert("non_static_field_user");
    }
  }
 }
 for(auto &[type,population]:populations) {
  if(!population.failures.empty())continue;
  for(auto &global:module->globals())if(records(global.getValueType()).count(type)) {
   if(global.getValueType()!=type)population.failures.insert("embedded_or_array_population");
   else {
    population.objects.insert(&global);
    if(global.isDeclaration() || !global.hasLocalLinkage() || global.isConstant() ||
       global.isThreadLocal() || global.getAddressSpace())
     population.failures.insert("non_private_mutable_population");
    if(global.hasSection())population.failures.insert("special_storage_section");
    SmallVector<DIGlobalVariableExpression *,2> metadata;global.getDebugInfo(metadata);
    bool described=false;
    for(auto *expression:metadata)if(auto *record=dyn_cast_or_null<DICompositeType>(
       unqualified(expression->getVariable()->getType()))) {
     if(record->getTag()==dwarf::DW_TAG_structure_type &&
        record->getSizeInBits()==layout.getTypeAllocSize(type).getFixedValue()*8) {
      population.descriptions.insert(record);described=true;
      if(record->getElements().size()!=type->getNumElements())
       population.failures.insert("unsupported_source_member_layout");
      else for(unsigned i=0;i<type->getNumElements();++i) {
       auto *member=dyn_cast<DIDerivedType>(record->getElements()[i]);
       if(!member || member->getTag()!=dwarf::DW_TAG_member || member->isBitField() ||
          member->getOffsetInBits()!=layout.getStructLayout(type)->getElementOffset(i)*8 ||
          member->getSizeInBits()!=layout.getTypeAllocSize(type->getElementType(i)).getFixedValue()*8)
        population.failures.insert("unsupported_source_member_layout");
      }
     }
    }
    if(!described)population.failures.insert("missing_object_source_type");
   }
  }
  if(population.objects.empty()){population.failures.insert("no_direct_static_population");continue;}
  if(!population.descriptions.empty())for(auto *description:population.descriptions)
   if(!sameDeclaration(*population.descriptions.begin(),description))
    population.failures.insert("distinct_source_record_declarations");
  population.failures.insert(objectFailures[type].begin(),objectFailures[type].end());
  for(auto *description:debug.types())if(auto *pointer=dyn_cast<DIDerivedType>(description))
   if(pointer->getTag()==dwarf::DW_TAG_pointer_type)
    if(auto *record=dyn_cast_or_null<DICompositeType>(unqualified(pointer->getBaseType())))
     for(auto *object:population.descriptions)if(sameDeclaration(object,record) ||
       (record->isForwardDecl() && object->getName()==record->getName()))
      population.failures.insert("source_pointer_population");
  for(auto *object:population.objects) {
   std::map<Value *,uint64_t> offsets{{object,0}};SmallVector<Value *,16> pending{object};
   while(!pending.empty()) {
    auto *value=pending.pop_back_val();
    for(auto *user:value->users()) {
     if(retention(user))continue;
     if(auto *gep=dyn_cast<GEPOperator>(user)) {
      APInt offset(layout.getIndexTypeSizeInBits(gep->getType()),0);
      if(gep->getPointerOperand()!=value || !gep->accumulateConstantOffset(layout,offset) ||
         offset.isNegative() || offset.getActiveBits()>63 ||
         offset.getZExtValue()>layout.getTypeAllocSize(type).getFixedValue()-offsets[value]) {
       population.failures.insert("non_constant_object_address");continue;
      }
      uint64_t position=offsets[value]+offset.getZExtValue();
      if(offsets.emplace(cast<Value>(user),position).second)pending.push_back(cast<Value>(user));
      continue;
     }
     auto *instruction=dyn_cast<Instruction>(user);Value *address=nullptr;Type *access=nullptr;
     if(auto *load=dyn_cast_or_null<LoadInst>(instruction)){address=load->getPointerOperand();access=load->getType();}
     if(auto *store=dyn_cast_or_null<StoreInst>(instruction)){address=store->getPointerOperand();access=store->getValueOperand()->getType();}
     if(auto *atomic=dyn_cast_or_null<AtomicRMWInst>(instruction)){address=atomic->getPointerOperand();access=atomic->getValOperand()->getType();}
     if(auto *atomic=dyn_cast_or_null<AtomicCmpXchgInst>(instruction)){address=atomic->getPointerOperand();access=atomic->getCompareOperand()->getType();}
     if(!instruction || address!=value || !access || !access->isSized() ||
        layout.getTypeStoreSize(access).isScalable()) {
      std::string kind="constant_object";
      if(auto *call=dyn_cast_or_null<CallBase>(instruction))
       kind=call->getCalledFunction()?"call:"+call->getCalledFunction()->getName().str():"indirect_call";
      else if(instruction)kind=instruction->getOpcodeName();
      else if(isa<GlobalVariable>(user))kind="global_initializer";
      else if(auto *expression=dyn_cast<ConstantExpr>(user))kind=expression->getOpcodeName();
      ++population.unclosedUses[kind];
      population.failures.insert("escaped_or_non_field_object_use");continue;
     }
     bool field=false;uint64_t position=offsets[value],bytes=layout.getTypeStoreSize(access).getFixedValue();
     auto *shape=layout.getStructLayout(type);
     for(unsigned i=0;i<type->getNumElements();++i) {
      uint64_t begin=shape->getElementOffset(i),size=layout.getTypeAllocSize(type->getElementType(i)).getFixedValue();
      if(position>=begin && position-begin<=size && bytes<=size-(position-begin))field=true;
     }
     if(!field){population.failures.insert("cross_field_memory_access");continue;}
     population.users.insert(instruction->getFunction());++population.accesses;
    }
   }
   // MC reads expressions and instructions rather than searching assembly
   // text. Source spellings conservatively cover renamed local IR symbols.
   if(assembly.parseFailed)population.failures.insert("module_assembly_not_accounted");
   if(assembly.references.count(object->getName().str()))population.failures.insert("assembly_object_reference");
   SmallVector<DIGlobalVariableExpression *,2> metadata;object->getDebugInfo(metadata);
   for(auto *expression:metadata) {
    auto *variable=expression->getVariable();
    if(assembly.references.count(variable->getName().str()) ||
       assembly.references.count(variable->getLinkageName().str()))
     population.failures.insert("assembly_object_reference");
   }
  }
 }
 json::Array rows;std::map<std::string,uint64_t> classes;unsigned eligible=0;
 for(auto &[type,population]:populations) {
  json::Array objects,users,failures,unclosed,descriptions;
  for(auto *object:population.objects)objects.push_back(object->getName().str());
  for(auto *function:population.users)users.push_back(function->getName().str());
  for(auto &failure:population.failures){failures.push_back(failure);++classes[failure];}
  for(auto &[kind,count]:population.unclosedUses)unclosed.push_back(json::Object{{"use",kind},{"count",count}});
  for(auto *record:population.descriptions)descriptions.push_back(json::Object{{"name",record->getName().str()},
   {"file",record->getFile()?record->getFile()->getFilename().str():""},{"line",record->getLine()}});
  if(population.failures.empty())++eligible;
  rows.push_back(json::Object{{"record",type->getName().str()},
   {"bytes",type->isSized() && !layout.getTypeAllocSize(type).isScalable()?
       int64_t(layout.getTypeAllocSize(type).getFixedValue()):0},
   {"swap_first",population.first},{"swap_second",population.second},{"fields",type->getNumElements()},
   {"objects",std::move(objects)},{"users",std::move(users)},
   {"source_records",std::move(descriptions)},{"unclosed_uses",std::move(unclosed)},
   {"field_accesses",int64_t(population.accesses)},
   {"status",population.failures.empty()?"candidate":"refused"},
   {"refusals",std::move(failures)}});
 }
 std::vector<std::pair<std::string,uint64_t>> ranked(classes.begin(),classes.end());
 llvm::sort(ranked,[](const auto &a,const auto &b){return a.second>b.second || (a.second==b.second && a.first<b.first);});
 json::Array counts;for(auto &[reason,count]:ranked)counts.push_back(json::Object{{"class",reason},{"types",int64_t(count)}});
 outs()<<json::Value(json::Object{{"records",std::move(rows)},{"ranked_failures",std::move(counts)},
  {"source_candidates",eligible},{"scope","preoptimization LLVM structure-shape discovery only; no complete live object, assembly, loaded-code, quiescence or migration claim"}})<<'\n';
}
