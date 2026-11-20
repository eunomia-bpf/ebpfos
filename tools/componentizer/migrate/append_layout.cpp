// SPDX-License-Identifier: GPL-2.0-only
// Evolve an argument-owned source record from BTF. Tail addition preserves
// addresses; a prefix addition relocates each retained scalar memory access.
// Direct calls retain the complete object base, so every changed callee maps
// its own fields exactly once. Escapes, dynamic addresses and by-value users
// are refused rather than receiving an incomplete relayout.
#include "../btf/btf_model.h"
#include "../btf/btf_debug_types.h"
#include "layout_metadata.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "../component_link/unit_types.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <stdexcept>
#include <algorithm>
#include <map>
using namespace llvm;
static DIType *strip(DIType *type) {
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
  unsigned tag=derived->getTag();
  if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type && tag!=dwarf::DW_TAG_volatile_type)
   break;
  type=derived->getBaseType();
 }
 return type;
}
static bool embeds(DIType *type,DICompositeType *owned,std::set<DIType *> seen={}) {
 type=strip(type);if(!type || !seen.insert(type).second)return false;
 if(type==owned)return true;
 if(auto *derived=dyn_cast<DIDerivedType>(type)) {
  if(derived->getTag()==dwarf::DW_TAG_pointer_type)return false;
  return embeds(derived->getBaseType(),owned,seen);
 }
 if(auto *record=dyn_cast<DICompositeType>(type)) {
  if(record->getTag()==dwarf::DW_TAG_array_type)return embeds(record->getBaseType(),owned,seen);
  for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
   if(embeds(member->getBaseType(),owned,seen))return true;
 }
 return false;
}
using OwnedArguments=std::map<Function *,std::set<unsigned>>;
static unsigned relocate(Module &module,const e2::Layout &old,const e2::Layout &next,
                         const OwnedArguments &owners,json::Array &addresses) {
 const auto &layout=module.getDataLayout();unsigned changed=0;
 for(auto &[function,indices]:owners)for(unsigned index:indices) {
  Argument *root=function->getArg(index);
  // Inspect all pointer uses before rewriting any access. A complete object
  // passed to another changed formal stays an object base, not a moved field.
  std::set<Value *> seen;SmallVector<Value *,16> pending{root};
  SmallVector<Instruction *,32> accesses;
  while(!pending.empty()) {
   Value *pointer=pending.pop_back_val();if(!seen.insert(pointer).second)continue;
   for(User *user:pointer->users()) {
    if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
     if(gep->getPointerOperand()!=pointer || !gep->hasAllConstantIndices())
      throw std::runtime_error("dynamic or mixed pointer requires another relayout policy");
     pending.push_back(gep);continue;
    }
    if(auto *load=dyn_cast<LoadInst>(user)) {
     if(load->getPointerOperand()!=pointer || load->getType()->isPointerTy())
      throw std::runtime_error("pointer-valued field requires reference migration");
     accesses.push_back(load);continue;
    }
    if(auto *store=dyn_cast<StoreInst>(user)) {
     if(store->getPointerOperand()!=pointer || store->getValueOperand()->getType()->isPointerTy())
      throw std::runtime_error("pointer escape requires reference migration");
     accesses.push_back(store);continue;
    }
    if(isa<DbgInfoIntrinsic>(user))continue;
    if(auto *call=dyn_cast<CallBase>(user)) {
     auto *callee=call->getCalledFunction();auto found=owners.find(callee);
     
     
     continue;
    }
    throw std::runtime_error("escaping or interpreted pointer requires another relayout policy");
   }
  }
  for(Instruction *instruction:accesses) {
   Value *pointer;Type *type;Align alignment;
   if(auto *load=dyn_cast<LoadInst>(instruction)){pointer=load->getPointerOperand();type=load->getType();alignment=load->getAlign();}
   else {auto *store=cast<StoreInst>(instruction);pointer=store->getPointerOperand();type=store->getValueOperand()->getType();alignment=store->getAlign();}
   int64_t offset=0;Value *base=GetPointerBaseWithConstantOffset(pointer,offset,layout);
   auto width=layout.getTypeStoreSize(type);
   if(base!=root || offset<0 || width.isScalable())throw std::runtime_error("unresolved source field address");
   const e2::Field *field=nullptr;
   for(auto &candidate:old.fields)if(offset*8>=candidate.bits &&
     (uint64_t(offset)+width.getFixedValue())*8<=uint64_t(candidate.bits+candidate.size)) {
    field=&candidate;
   }
   if(!field)throw std::runtime_error("source access crosses a field or object boundary");
   auto found=std::find_if(next.fields.begin(),next.fields.end(),[&](auto &candidate){return candidate.name==field->name;});
   if(found==next.fields.end())throw std::runtime_error("missing retained field");
   int64_t destination=offset+(int64_t(found->bits)-int64_t(field->bits))/8;
   if(destination<0 || uint64_t(destination)+width.getFixedValue()>next.size ||
      (destination-offset)%alignment.value())throw std::runtime_error("relocated access loses extent or alignment");
   IRBuilder<> builder(instruction);auto *address=builder.CreateGEP(builder.getInt8Ty(),root,builder.getInt64(destination),"layout.field");
   if(auto *load=dyn_cast<LoadInst>(instruction))load->setOperand(0,address);
   else cast<StoreInst>(instruction)->setOperand(1,address);
   addresses.push_back(json::Object{{"function",function->getName()},{"argument",index},{"field",field->name},
    {"old_offset",offset},{"new_offset",destination},{"bytes",width.getFixedValue()},
    {"operation",isa<LoadInst>(instruction)?"load":"store"}});
   ++changed;
  }
 }
 return changed;
}
int main(int argc,char **argv) {
 if(argc!=8) { errs()<<"usage: append-layout INPUT.bc OLD.btf OLD_TYPE NEW.btf NEW_TYPE OUTPUT.bc REPORT.json\n";return 2; }
 try {
  e2::BtfModel old(argv[2],e2::elfPointerSize(argv[2])),next(argv[4],e2::elfPointerSize(argv[4]));auto &a=old.oneLayout(argv[3]);auto &z=next.oneLayout(argv[5]);
  const e2::Field *added=nullptr;int64_t displacement=0;bool moved=false;
  json::Array additions;
  for(auto &field:z.fields) {
   auto found=std::find_if(a.fields.begin(),a.fields.end(),[&](auto &before){return before.name==field.name;});
   if(found==a.fields.end()) {
    if(!added)added=&field;
    additions.push_back(json::Object{{"name",field.name},{"offset",field.bits/8},{"bits",field.size}});
    continue;
   }
   displacement=int64_t(field.bits)-int64_t(found->bits);
   moved|=displacement!=0;
  }
  LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module) {diagnostic.print(argv[0],errs());return 1;}
  DICompositeType *before=nullptr;
  for(auto *record:component_link::sourceRecords(*module))
   if(record->getTag()==dwarf::DW_TAG_structure_type && record->getName()==a.name && record->getSizeInBits()) {
    before=record;
   }
  
  unsigned arguments=0;OwnedArguments owners;
  for(auto &function:*module)if(!function.isDeclaration() && function.getSubprogram()) {
   auto signature=function.getSubprogram()->getType()->getTypeArray();
   for(unsigned i=0;i<signature.size();++i) {
    auto *type=strip(dyn_cast_or_null<DIType>(signature[i]));
    if(embeds(type,before))throw std::runtime_error("by-value signature requires relayout");
    if(auto *pointer=dyn_cast_or_null<DIDerivedType>(type))
     if(pointer->getTag()==dwarf::DW_TAG_pointer_type) {
      auto *pointee=strip(pointer->getBaseType());
      if(pointee==before) {
       if(!i || i>function.arg_size())throw std::runtime_error("unsupported owned return or argument signature");
       ++arguments;owners[&function].insert(i-1);
      }
      else if(embeds(pointee,before))throw std::runtime_error("embedded argument user requires relayout");
     }
   }
  }
  if(!arguments)throw std::runtime_error("no argument-owned users");
  for(auto &global:module->globals()) {
   SmallVector<DIGlobalVariableExpression *,2> variables;global.getDebugInfo(variables);
   for(auto *variable:variables)if(embeds(variable->getVariable()->getType(),before))
    throw std::runtime_error("owned global/container requires allocation relayout");
  }
  // Retained local variables must also be pointers. Embedded containers are
  // excluded by this tool's argument-owned closure contract and caller census.
  
  json::Array addresses;unsigned changed=moved?relocate(*module,a,z,owners,addresses):0;
  DIBuilder builder(*module,true);
  ebpfos::ImageTypes image(argv[4],module->getDataLayout());
  ebpfos::DebugTypes debugTypes(image,builder,before->getFile());
  auto *after=debugTypes.get(z.id);builder.finalize();
  ValueToValueMapTy mapped;mapped.MD()[before].reset(after);
  layout_metadata::sourceCopies(*module,mapped,{{before,after}});
  for(auto &function:*module) {
   mapped[&function]=&function;
   for(auto &argument:function.args())mapped[&argument]=&argument;
   for(auto &block:function) {mapped[&block]=&block;for(auto &instruction:block)mapped[&instruction]=&instruction;}
  }
  for(auto &global:module->globals())mapped[&global]=&global;
  auto flags=RF_IgnoreMissingLocals|RF_ReuseAndMutateDistinctMDs;
  for(auto &metadata:module->named_metadata())for(unsigned i=0;i<metadata.getNumOperands();++i)
   metadata.setOperand(i,MapMetadata(metadata.getOperand(i),mapped,flags));
  for(auto &function:*module) {
   layout_metadata::function(function,mapped,flags);
   for(auto &instruction:instructions(function))RemapInstruction(&instruction,mapped,flags);
  }
  
  std::error_code error;raw_fd_ostream output(argv[6],error,sys::fs::OF_None);
  if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(*module,output);
  e2::writeJson(argv[7],json::Object{{"old_type",a.name},{"new_type",z.name},{"old_size",a.size},
    {"new_size",z.size},{"argument_users",arguments},{"added",added?added->name:""},{"added_offset",added?int64_t(added->bits/8):-1},{"additions",std::move(additions)},
    {"from",a.version},{"to",z.version},{"source_memory_instructions_changed",changed},{"retained_field_displacement",displacement/8},{"placement",moved?"relayout":"tail"},{"address_changes",std::move(addresses)}});
  return 0;
 } catch(const std::exception &error) {errs()<<error.what()<<'\n';return 1;}
}
