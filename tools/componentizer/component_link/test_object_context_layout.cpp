// SPDX-License-Identifier: GPL-2.0-only
// Inspect actual source-record layouts and accesses for differential fixtures.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FormatVariadic.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 auto *function=module->getFunction(argv[2]);
 auto *scope=function ? function->getSubprogram():nullptr;
 if(!scope || !scope->getType() || function->arg_empty())return 4;
 auto signature=scope->getType()->getTypeArray();if(signature.size()<2)return 5;
 auto strip=[](DIType *type){
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
   unsigned tag=derived->getTag();
   if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
      tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
   type=derived->getBaseType();
  }
  return type;
 };
 auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(signature[1]));
 auto *record=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type ?
     dyn_cast_or_null<DICompositeType>(strip(pointer->getBaseType())):nullptr;
 if(!record || record->isForwardDecl())return 6;
 json::Array fields,accesses;
 for(DINode *node:record->getElements())
  if(auto *field=dyn_cast<DIDerivedType>(node);field && field->getTag()==dwarf::DW_TAG_member)
   fields.push_back(json::Object{{"name",field->getName()},{"offset_bits",field->getOffsetInBits()},
      {"size_bits",field->getSizeInBits()}});
 for(Instruction &instruction:instructions(function)) {
  Value *address=nullptr;Type *type=nullptr;bool write=false;
  if(auto *load=dyn_cast<LoadInst>(&instruction)){address=load->getPointerOperand();type=load->getType();}
  if(auto *store=dyn_cast<StoreInst>(&instruction)){address=store->getPointerOperand();type=store->getValueOperand()->getType();write=true;}
  if(!address)continue;
  int64_t offset=0;
  if(GetPointerBaseWithConstantOffset(address,offset,module->getDataLayout())!=function->getArg(0))return 7;
  accesses.push_back(json::Object{{"offset_bytes",offset},{"bytes",module->getDataLayout().getTypeStoreSize(type).getFixedValue()},{"write",write}});
 }
 json::Value result(json::Object{{"function",function->getName()},{"record",record->getName()},
    {"size_bits",record->getSizeInBits()},{"fields",std::move(fields)},{"accesses",std::move(accesses)}});
 outs()<<formatv("{0:2}\n",result);
}
