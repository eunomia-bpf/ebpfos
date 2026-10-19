// SPDX-License-Identifier: GPL-2.0-only
// Native ABI classification only; ordinary program verification is unchanged.
#include "native_entry_abi.h"
#include "../btf_image.h"
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/SourceMgr.h>
#include <cassert>
#include <cstdio>
using u32=uint32_t;
#define btf_type_by_id btf__type_by_id
#include "../../../kernel/kernel/ebpfos/function_scalar_record_abi.h"
#undef btf_type_by_id
int main(int argc,char **argv) {
 unsigned controls=0;
 for(unsigned mode=0;mode<24;++mode) {
  auto *n=btf__new_empty(),*c=btf__new_empty();
  int byte=btf__add_int(n,"byte",1,0),word=btf__add_int(n,"word",4,0);
  int wide=btf__add_int(n,"wide",8,0),boolean=btf__add_int(n,"bool",1,BTF_INT_BOOL);
  int leaf=mode==6?btf__add_ptr(n,word):mode==7||mode==23?btf__add_float(n,"float",4):
      mode==8?btf__add_const(n,word):mode==9?btf__add_type_tag(n,"protected",word):
      mode==16?btf__add_typedef(n,"alias",word):word;
  int array=btf__add_array(n,word,mode==20?btf__add_ptr(n,byte):byte,mode==18?0:8);
  int inner=btf__add_struct(n,"inner",4);assert(!btf__add_field(n,"value",word,0,0));
  bool isUnion=mode==4||mode==23;
  int record=isUnion?btf__add_union(n,"record",8):btf__add_struct(n,"record",mode==15?16:8);
  if(mode==2||mode==18||mode==20)assert(!btf__add_field(n,"bytes",array,0,0));
  else if(mode==4){assert(!btf__add_field(n,"whole",wide,0,0));assert(!btf__add_field(n,"part",word,0,0));}
  else if(mode!=17) {
   assert(!btf__add_field(n,"first",mode==3?inner:word,0,mode==14?8:0));
   unsigned offset=mode==23?0:mode==11?8:mode==12?16:mode==13?64:32;
   assert(!btf__add_field(n,"second",mode==0||mode==5?byte:leaf,offset,0));
   if(mode==0||mode==5)assert(!btf__add_field(n,"third",mode==5?boolean:byte,40,0));
  }
  if(mode==10)assert(btf__add_decl_tag(n,"field:protected",record,0)>0);
  int input=mode==22?btf__add_const(n,record):record;
  int actual=btf__add_int(c,"transport",mode==21?4:8,0);
  bool expected=mode==0||mode==1||mode==2||mode==3||mode==4||mode==5||mode==16||mode==19;
  assert(ebpfos::component_link::singleScalarRecordRegister(n,input,c,actual)==expected);
  assert(cell_single_scalar_record_register(n,input,c,actual)==expected);
  assert(ebpfos::component_link::entryRegisterType(n,input,c,actual,false)==expected);
  btf__free(n);btf__free(c);++controls;
 }
 // Preserve the old single-wrapper recursion limit: depth counts records,
 // not the scalar leaf at their end. An extra record still fails closed.
 {
  auto *n=btf__new_empty();int id=btf__add_int(n,"word",4,0);
  for(unsigned depth=0;depth<18;++depth) {
   int inner=id;id=btf__add_struct(n,"wrapper",4);
   assert(!btf__add_field(n,"value",inner,0,0));
   unsigned expected=depth<17?32:0;
   assert(ebpfos::component_link::singleScalarRecordBits(n,id)==expected);
   assert(cell_single_scalar_record_bits(n,id,0)==expected);
   ++controls;
  }
  btf__free(n);
 }
 assert(argc==3);
 ebpfos::BTF image(argv[1]);assert(image.data);
 llvm::LLVMContext context;llvm::SMDiagnostic error;
 auto module=llvm::parseIRFile(argv[2],error,context);assert(module);
 unsigned native=0;
 for(auto &function:*module) {
  bool allowed=function.getName().starts_with("allowed_");
  if(!allowed&&!function.getName().starts_with("excluded_"))continue;
  auto ids=image.find(BTF_KIND_FUNC,function.getName());assert(ids.size()==1);
  auto *prototype=image.type(image.type(ids[0])->type);assert(btf_vlen(prototype)==1);
  unsigned bits=ebpfos::component_link::singleScalarRecordBits(image.data,prototype->type);
  if(bool(bits)!=allowed)std::fprintf(stderr,"native ABI case %s: bits %u, expected %u\n",function.getName().str().c_str(),bits,allowed);
  assert(bool(bits)==allowed);
  assert(bits==cell_single_scalar_record_bits(image.data,prototype->type,0));
  if(bits) {
   // Independent Clang SysV ABI oracle: a stack/sret or split-register
   // record cannot be accepted merely because our two predicates agree.
   assert(function.arg_size()==1 && function.getArg(0)->getType()->isIntegerTy(bits));
   assert(function.getReturnType()->isIntegerTy(bits));
  }
  ++native;
 }
 assert(native==11);
 std::printf("integer records: %u synthetic parity/negative controls; %u independent Clang ABI layouts pass\n",controls,native);
}
