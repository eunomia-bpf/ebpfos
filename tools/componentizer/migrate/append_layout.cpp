// SPDX-License-Identifier: GPL-2.0-only
// Evolve an argument-owned source record by a BTF-checked tail addition.
// Existing LLVM memory operations are unchanged: every retained field keeps
// its type, extent and offset. By-value allocation/containers need relayout
// and are refused rather than being assigned this pointer-only transformation.
#include "../../ownership/btf_model.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <stdexcept>
#include <algorithm>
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
int main(int argc,char **argv) {
 if(argc!=8) { errs()<<"usage: append-layout INPUT.bc OLD.btf OLD_TYPE NEW.btf NEW_TYPE OUTPUT.bc REPORT.json\n";return 2; }
 try {
  e2::BtfModel old(argv[2]),next(argv[4]);auto &a=old.oneLayout(argv[3]);auto &z=next.oneLayout(argv[5]);
  if(z.size<=a.size || z.fields.size()!=a.fields.size()+1)throw std::runtime_error("requires one tail addition");
  const e2::Field *added=nullptr;
  for(auto &field:z.fields) {
   auto found=std::find_if(a.fields.begin(),a.fields.end(),[&](auto &before){return before.name==field.name;});
   if(found==a.fields.end()) {added=&field;continue;}
   if(field.bits!=found->bits || field.size!=found->size || field.type!=found->type || field.width)
    throw std::runtime_error("retained field changes require source relayout");
  }
  if(!added || added->bits<a.size*8 || added->bits+added->size>z.size*8 || added->width)
   throw std::runtime_error("addition overlaps retained storage");
  auto *integer=next.type(next.resolve(added->id));
  if(!btf_is_int(integer) || btf_int_encoding(integer) || btf_int_offset(integer) ||
     btf_int_bits(integer)!=unsigned(added->size) || (added->size!=8 && added->size!=16 && added->size!=32 && added->size!=64))
   throw std::runtime_error("requires a plain unsigned tail integer");
  LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module) {diagnostic.print(argv[0],errs());return 1;}
  DebugInfoFinder finder;finder.processModule(*module);DICompositeType *before=nullptr;
  for(auto *type:finder.types())if(auto *record=dyn_cast<DICompositeType>(type))
   if(record->getTag()==dwarf::DW_TAG_structure_type && record->getName()==a.name && record->getSizeInBits()) {
    if(before && before!=record)throw std::runtime_error("ambiguous source record");before=record;
   }
  if(!before || before->getSizeInBits()!=a.size*8)throw std::runtime_error("source record differs from old BTF");
  unsigned matched=0;
  for(auto *node:before->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
   auto found=std::find_if(a.fields.begin(),a.fields.end(),[&](auto &field){return field.name==member->getName();});
   if(found==a.fields.end() || member->getOffsetInBits()!=found->bits || member->getSizeInBits()!=unsigned(found->size))
    throw std::runtime_error("source member differs from old BTF");
   ++matched;
  }
  if(matched!=a.fields.size())throw std::runtime_error("incomplete source fields");
  unsigned arguments=0;
  for(auto &function:*module)if(!function.isDeclaration() && function.getSubprogram()) {
   auto signature=function.getSubprogram()->getType()->getTypeArray();
   for(unsigned i=0;i<signature.size();++i) {
    auto *type=strip(dyn_cast_or_null<DIType>(signature[i]));
    if(embeds(type,before))throw std::runtime_error("by-value signature requires relayout");
    if(auto *pointer=dyn_cast_or_null<DIDerivedType>(type))
     if(pointer->getTag()==dwarf::DW_TAG_pointer_type) {
      auto *pointee=strip(pointer->getBaseType());
      if(pointee==before)++arguments;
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
  for(auto &function:*module)for(auto &instruction:instructions(function))
   if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))
    if(embeds(debug->getVariable()->getType(),before))throw std::runtime_error("owned local/container requires allocation relayout");
  DIBuilder builder(*module,true);auto *after=builder.createStructType(before->getScope(),z.name,
   before->getFile(),before->getLine(),z.size*8,added->size,before->getFlags(),nullptr,builder.getOrCreateArray({}));
  SmallVector<Metadata *,8> members;
  for(auto *node:before->getElements()) {
   auto *member=cast<DIDerivedType>(node);
   members.push_back(builder.createMemberType(after,member->getName(),member->getFile(),member->getLine(),
    member->getSizeInBits(),member->getAlignInBits(),member->getOffsetInBits(),member->getFlags(),member->getBaseType()));
  }
  auto *addedType=builder.createBasicType(next.name(next.resolve(added->id)),added->size,dwarf::DW_ATE_unsigned);
  members.push_back(builder.createMemberType(after,added->name,before->getFile(),0,added->size,added->size,
    added->bits,DINode::FlagZero,addedType));
  builder.replaceArrays(after,builder.getOrCreateArray(members));builder.finalize();
  ValueToValueMapTy mapped;mapped.MD()[before].reset(after);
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
   if(auto *scope=function.getSubprogram())function.setSubprogram(cast<DISubprogram>(MapMetadata(scope,mapped,flags)));
   for(auto &instruction:instructions(function))RemapInstruction(&instruction,mapped,flags);
  }
  if(verifyModule(*module,&errs()))throw std::runtime_error("invalid evolved source IR");
  std::error_code error;raw_fd_ostream output(argv[6],error,sys::fs::OF_None);
  if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(*module,output);
  e2::writeJson(argv[7],json::Object{{"old_type",a.name},{"new_type",z.name},{"old_size",a.size},
    {"new_size",z.size},{"argument_users",arguments},{"added",added->name},{"added_offset",added->bits/8},
    {"from",a.version},{"to",z.version},{"source_memory_instructions_changed",0}});
  return 0;
 } catch(const std::exception &error) {errs()<<error.what()<<'\n';return 1;}
}
