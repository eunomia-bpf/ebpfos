// SPDX-License-Identifier: GPL-2.0-only
#include "../btf_image_types.h"
#include "../idioms/source_initializer_witnesses.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
namespace ebpfos {
#include "../btf/btf_storage_types.h"
}
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;
 ebpfos::ImageTypes types(argv[2],m->getDataLayout());bool after=StringRef(argv[3])=="after";
 unsigned passed=0;
 for(StringRef name:{"one","two","three","four","five","six"}) {
  auto *global=m->getGlobalVariable(name);auto ids=types.image.find(BTF_KIND_VAR,name);
  if(!global || ids.size()!=1)return 4;
  bool result=ebpfos::matchesStorage(types,global->getValueType(),types.image.type(ids.front())->type);
  if(result!=after){errs()<<name<<" layout="<<result<<'\n';return 5;}++passed;
 }
 auto ids=types.image.find(BTF_KIND_VAR,"one");auto hidden=types.image.find(BTF_KIND_VAR,"hidden");
 if(ids.size()!=1 || hidden.size()!=1)return 4;
 unsigned id=types.image.type(ids.front())->type,hiddenId=types.image.type(hidden.front())->type;
 auto *byte=Type::getInt8Ty(c),*word=Type::getInt64Ty(c),*small=Type::getInt32Ty(c);
 auto *ptr=PointerType::get(c,0);auto *foreign=PointerType::get(c,1);
 for(auto *invalid:{StructType::get(c,{word,ArrayType::get(byte,24)}),
                    StructType::get(c,{ptr,ArrayType::get(word,3)}),
                    StructType::get(c,{ptr,ArrayType::get(byte,16)}),
                    StructType::get(c,{foreign,ArrayType::get(byte,24)}),
                    StructType::get(c,{ptr,small,ArrayType::get(byte,20)})}) {
  if(ebpfos::matchesStorage(types,invalid,id))return 6;++passed;
 }
 // A larger alternative contains pointers in the proposed byte tail.
 if(ebpfos::matchesStorage(types,StructType::get(c,{word,ArrayType::get(byte,24)}),hiddenId))return 7;++passed;
 // Its exact complete pointer array remains a valid existing layout.
 auto *global=m->getGlobalVariable("hidden");
 if(!global || !ebpfos::matchesStorage(types,global->getValueType(),hiddenId))return 8;++passed;
 outs()<<"{\"arm\":\""<<argv[3]<<"\",\"checks\":"<<passed<<",\"executed\":false}\n";
}
