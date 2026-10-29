// SPDX-License-Identifier: GPL-2.0-only
#include "../array_storage_segments.h"
#include "llvm/IR/LLVMContext.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main()
{
 LLVMContext context;DataLayout layout("e-p:64:64-i64:64-n32:64");
 auto *word=Type::getInt64Ty(context),*byte=Type::getInt8Ty(context);
 auto *pointer=PointerType::get(context,0);
 auto *record=StructType::get(context,{pointer,word});
 struct Case { const char *name;Type *physical,*element;uint64_t count;bool expected; };
 Case cases[]={
  {"prefix-tail",StructType::get(context,{ArrayType::get(word,16),ArrayType::get(word,240)},true),word,256,true},
  {"nested-runs",StructType::get(context,{ArrayType::get(ArrayType::get(word,4),2),ArrayType::get(word,8)},true),word,16,true},
  {"ordinary-record",StructType::get(context,{ArrayType::get(word,1),ArrayType::get(word,3)}),word,4,true},
  {"pointer-runs",StructType::get(context,{ArrayType::get(pointer,2),ArrayType::get(pointer,254)},true),pointer,256,true},
  {"record-runs",StructType::get(context,{ArrayType::get(record,1),ArrayType::get(record,3)},true),record,4,true},
  {"empty-run",StructType::get(context,{ArrayType::get(word,256),ArrayType::get(pointer,0)},true),word,256,true},
  {"wrong-extent",StructType::get(context,{ArrayType::get(word,16),ArrayType::get(word,239)},true),word,256,false},
  {"pointer-hidden",StructType::get(context,{ArrayType::get(word,2),ArrayType::get(pointer,254)},true),pointer,256,false},
  {"pointer-in-scalar",StructType::get(context,{ArrayType::get(pointer,2),ArrayType::get(word,254)},true),word,256,false},
  {"wrong-address-space",ArrayType::get(PointerType::get(context,1),4),pointer,4,false},
  {"partial-element",StructType::get(context,{Type::getInt32Ty(context),ArrayType::get(byte,28)},true),word,4,false},
  {"padding",StructType::get(context,{byte,word}),word,2,false},
  {"compressed-bit",ArrayType::get(Type::getInt1Ty(context),8),word,1,false},
  {"record-pointer-hidden",StructType::get(context,{ArrayType::get(StructType::get(context,{word,word}),1),ArrayType::get(record,3)},true),record,4,false},
 };
 for(auto &test:cases) {
  uint64_t bytes=layout.getTypeAllocSize(test.element).getFixedValue();
  bool matches=layout.getTypeAllocSize(test.physical).getFixedValue()==bytes*test.count &&
      ebpfos::arrayStorageSegments(test.physical,layout,bytes,[&](Type *element){return element==test.element;});
  if(matches!=test.expected){errs()<<test.name<<": unexpected storage match\n";return 1;}
  outs()<<test.name<<','<<matches<<'\n';
 }
 return 0;
}
