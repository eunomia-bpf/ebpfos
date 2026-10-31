// SPDX-License-Identifier: GPL-2.0-only
#include "native_value_abi.h"
#include <llvm/IR/Module.h>
#include <llvm/IR/LLVMContext.h>
#include <llvm/IR/DerivedTypes.h>
#include <cassert>
#include <cstdio>
int main() {
  llvm::LLVMContext context;
  for (unsigned bytes : {1u, 2u, 4u, 8u}) for (unsigned mode = 0; mode < 18; ++mode) {
    auto *types = btf__new_empty();
    int scalar = btf__add_int(types, "scalar", bytes, mode == 17 ? BTF_INT_BOOL : 0);
    int field = scalar;
    if (mode == 1) field = btf__add_ptr(types, scalar);
    if (mode == 2) field = btf__add_float(types, "floating", 4);
    if (mode == 3) field = btf__add_const(types, scalar);
    if (mode == 4) field = btf__add_type_tag(types, "protected", scalar);
    if (mode == 5) field = btf__add_typedef(types, "alias", scalar);
    int record = btf__add_struct(types, "record", mode == 6 ? 16 : bytes);
    assert(btf__add_field(types, "value", field, mode == 7 ? 8 : 0, mode == 8 ? bytes * 8 : 0) == 0);
    if (mode == 9) assert(btf__add_field(types, "other", scalar, bytes * 8, 0) == 0);
    if (mode == 10) assert(btf__add_decl_tag(types, "field:protected", record, 0) > 0);
    int input = record;
    if (mode == 11) input = btf__add_typedef(types, "record_alias", record);
    if (mode == 12) input = btf__add_const(types, record);
    if (mode == 13) {
      input = btf__add_struct(types, "outer", bytes);
      assert(btf__add_field(types, "inner", record, 0, 0) == 0);
    }
    llvm::Type *physical = llvm::Type::getIntNTy(context, mode == 14 ? bytes * 8 + 1 : bytes * 8);
    if (mode == 15) physical = llvm::PointerType::get(context, 0);
    if (mode == 16) physical = llvm::Type::getVoidTy(context);
    bool expected = mode == 0 || mode == 5 || mode == 6 || mode == 8 || mode == 11 || mode == 13 || mode == 17;
    assert(ebpfos::native_set::integerRecordResult(types, physical, input) == expected);
    btf__free(types);
  }
  // Every byte of these records carries an integer field, across either
  // one or two native return registers. Reordered or truncated words fail.
  for (unsigned bytes = 1; bytes <= 16; ++bytes) {
    auto *types = btf__new_empty();
    int byte = btf__add_int(types, "byte", 1, 0);
    int array = btf__add_array(types, byte, byte, bytes);
    int record = btf__add_struct(types, "bytes", bytes);
    assert(btf__add_field(types, "data", array, 0, 0) == 0);
    llvm::Type *physical = llvm::Type::getIntNTy(context, bytes * 8);
    if (bytes > 8) physical = llvm::StructType::get(context,
        {llvm::Type::getInt64Ty(context), llvm::Type::getIntNTy(context, (bytes - 8) * 8)});
    assert(ebpfos::native_set::integerRecordResult(types, physical, record));
    if (bytes > 8) assert(!ebpfos::native_set::integerRecordResult(types,
        llvm::Type::getInt64Ty(context), record));
    btf__free(types);
  }
  for(unsigned bytes:{8u,16u})for(unsigned mode=0;mode<9;mode++) {
    auto *types=btf__new_empty();
    int word=btf__add_int(types,"word",8,0),byte=btf__add_int(types,"byte",1,0);
    int words=btf__add_array(types,word,word,bytes/8);
    int other=btf__add_array(types,word,byte,bytes);
    if(mode==2)other=btf__add_ptr(types,word);
    if(mode==3)other=btf__add_float(types,"float",4);
    if(mode==4)other=word;
    int value=btf__add_union(types,"value",bytes);
    assert(!btf__add_field(types,"words",words,0,0));
    assert(!btf__add_field(types,"other",other,0,mode==4?32:0));
    if(mode==5)assert(btf__add_decl_tag(types,"field:protected",value,0)>0);
    unsigned input=mode==1?btf__add_typedef(types,"alias",value):value;
    if(mode==6||mode==8) {
      input=btf__add_struct(types,"outer",bytes+(mode==8));
      assert(!btf__add_field(types,"value",value,mode==8?8:0,0));
    }
    std::array<ebpfos::native_set::NativeWord,2> occupied{};
    if(mode==7)occupied[0]={64,unsigned(btf__add_ptr(types,word))};
    bool expected=mode==0||mode==1||mode==4||mode==6;
    assert(ebpfos::native_set::nativeRecordWords(types,input,0,occupied)==expected);
    if(expected) {
      assert(occupied[0].bits==64&&!occupied[0].pointer);
      assert(occupied[1].bits==(bytes==16?64:0)&&!occupied[1].pointer);
    }
    btf__free(types);
  }
  for(unsigned bytes:{8u,16u}) {
    auto *types=btf__new_empty();
    int word=btf__add_int(types,"word",8,0),array=btf__add_array(types,word,word,bytes/8);
    int record=btf__add_union(types,"record",bytes);assert(!btf__add_field(types,"words",array,0,0));
    int proto=btf__add_func_proto(types,record);
    for(unsigned i=0;i<7;i++)assert(!btf__add_func_param(types,"prefix",word));
    assert(!btf__add_func_param(types,"value",record));
    llvm::Module module("stack union ABI",context);
    auto *i64=llvm::Type::getInt64Ty(context);
    std::vector<llvm::Type *> inputs(7+bytes/8,i64);
    llvm::Type *output=bytes==8?static_cast<llvm::Type *>(i64):llvm::StructType::get(context,{i64,i64});
    auto *function=llvm::Function::Create(llvm::FunctionType::get(output,inputs,false),
        llvm::GlobalValue::ExternalLinkage,"stack_union",module);
    auto scalar=[&](llvm::Type *type,unsigned id){return id==unsigned(word)&&type->isIntegerTy(64);};
    auto storage=[](llvm::Type *,unsigned){return false;};
    assert(ebpfos::native_set::nativeValueABI(*function,types,btf__type_by_id(types,proto),scalar,storage)==(bytes==8));
    btf__free(types);
  }
  for(unsigned mode=0;mode<9;mode++) {
    auto *types=btf__new_empty();
    int word=btf__add_int(types,"unsigned",4,0),byte=btf__add_int(types,"byte",1,0);
    int leaf=word;
    if(mode==3)leaf=btf__add_ptr(types,word);
    if(mode==4)leaf=btf__add_float(types,"float",4);
    if(mode==5) {leaf=btf__add_enum(types,"enum",4);assert(!btf__add_enum_value(types,"zero",0));}
    if(mode==6)leaf=btf__add_int(types,"bool",1,BTF_INT_BOOL);
    int record=btf__add_struct(types,"fields",4);
    assert(!btf__add_field(types,"a",leaf,0,mode==6?2:3));
    assert(!btf__add_field(types,"b",word,mode==1?2:3,5));
    assert(!btf__add_field(types,"c",word,8,9));
    assert(!btf__add_field(types,"d",word,17,mode==2?16:15));
    if(mode==7)assert(btf__add_decl_tag(types,"field:protected",record,0)>0);
    unsigned input=record;
    if(mode==8) {
      assert(btf__add_decl_tag(types,"bpf:abi-align:1",record,-1)>0);
      input=btf__add_struct(types,"packed_outer",5);
      assert(!btf__add_field(types,"lead",byte,0,0));
      assert(!btf__add_field(types,"fields",record,8,0));
    }
    std::array<ebpfos::native_set::NativeWord,2> occupied{};
    bool expected=mode==0||mode==5||mode==8;
    assert(ebpfos::native_set::nativeRecordWords(types,input,0,occupied)==expected);
    if(expected)assert(occupied[0].bits==(mode==8?40:32)&&!occupied[0].pointer&&!occupied[1].bits);
    btf__free(types);
  }
  // Empty C aggregates carry logical type identity but no physical word.
  for(unsigned kind=0;kind<2;kind++) {
    auto *types=btf__new_empty();
    int word=btf__add_int(types,"word",8,0);
    int empty=kind?btf__add_union(types,"empty",0):btf__add_struct(types,"empty",0);
    assert(ebpfos::native_set::nativeRecordResult(types,llvm::Type::getVoidTy(context),empty));
    assert(!ebpfos::native_set::nativeRecordResult(types,llvm::Type::getInt64Ty(context),empty));
    int proto=btf__add_func_proto(types,empty);
    assert(!btf__add_func_param(types,"ignored",empty));
    assert(!btf__add_func_param(types,"value",word));
    llvm::Module module("empty aggregate ABI",context);
    auto *function=llvm::Function::Create(llvm::FunctionType::get(llvm::Type::getVoidTy(context),
        {llvm::Type::getInt64Ty(context)},false),llvm::GlobalValue::ExternalLinkage,"empty",module);
    auto scalar=[&](llvm::Type *type,unsigned id){return id==unsigned(word)&&type->isIntegerTy(64);};
    auto storage=[](llvm::Type *,unsigned){return false;};
    assert(ebpfos::native_set::nativeValueABI(*function,types,btf__type_by_id(types,proto),scalar,storage));
    auto *extra=llvm::Function::Create(llvm::FunctionType::get(llvm::Type::getVoidTy(context),
        {llvm::Type::getInt64Ty(context),llvm::Type::getInt64Ty(context)},false),
        llvm::GlobalValue::ExternalLinkage,"extra",module);
    assert(!ebpfos::native_set::nativeValueABI(*extra,types,btf__type_by_id(types,proto),scalar,storage));
    if(kind) {
      assert(btf__add_decl_tag(types,"record:protected",empty,-1)>0);
      assert(!ebpfos::native_set::nativeRecordResult(types,llvm::Type::getVoidTy(context),empty));
      assert(!ebpfos::native_set::nativeValueABI(*function,types,btf__type_by_id(types,proto),scalar,storage));
    }
    btf__free(types);
  }
  // Pointer words retain their typed carrier beside named scalar bitfields.
  for(unsigned mode=0;mode<8;mode++) {
    auto *types=btf__new_empty();
    int word=btf__add_int(types,"word",8,0),readonly=btf__add_const(types,word);
    int pointer=btf__add_ptr(types,readonly);
    bool reverse=mode==1;
    int leaf=word;
    if(mode==3)leaf=pointer;
    if(mode==4)leaf=btf__add_float(types,"float",4);
    if(mode==5)leaf=btf__add_int(types,"bool",1,BTF_INT_BOOL);
    if(mode==6)leaf=btf__add_const(types,word);
    int record=btf__add_struct(types,"mixed",16);
    if(reverse) {
      assert(!btf__add_field(types,"a",leaf,0,37));
      assert(!btf__add_field(types,"b",word,37,27));
      assert(!btf__add_field(types,"data",pointer,64,0));
    } else {
      assert(!btf__add_field(types,"data",pointer,0,0));
      assert(!btf__add_field(types,"a",leaf,mode==2?63:64,mode==5?2:37));
      assert(!btf__add_field(types,"b",word,101,27));
    }
    if(mode==7)assert(btf__add_decl_tag(types,"field:protected",record,1)>0);
    std::array<ebpfos::native_set::NativeWord,2> occupied{};
    bool expected=mode<2;
    assert(ebpfos::native_set::nativeRecordWords(types,record,0,occupied)==expected);
    if(expected) {
      assert(occupied[reverse?1:0].pointer==unsigned(pointer));
      assert(!occupied[reverse?0:1].pointer&&occupied[reverse?0:1].bits==64);
      auto *ptr=llvm::PointerType::get(context,0);auto *i64=llvm::Type::getInt64Ty(context);
      auto *actual=reverse?llvm::StructType::get(context,{i64,ptr}):llvm::StructType::get(context,{ptr,i64});
      assert(ebpfos::native_set::nativeRecordResult(types,actual,record));
      assert(!ebpfos::native_set::nativeRecordResult(types,llvm::StructType::get(context,{i64,i64}),record));
      assert(!ebpfos::native_set::integerRecordResult(types,llvm::StructType::get(context,{i64,i64}),record));
      int proto=btf__add_func_proto(types,word);
      assert(!btf__add_func_param(types,"value",record));
      assert(!btf__add_func_param(types,"x",word));
      llvm::Module module("mixed record ABI",context);
      auto *fn=llvm::Function::Create(llvm::FunctionType::get(i64,
          {actual->getElementType(0),actual->getElementType(1),i64},false),
          llvm::GlobalValue::ExternalLinkage,"mixed",module);
      auto scalar=[&](llvm::Type *type,unsigned id){return id==unsigned(word)&&type->isIntegerTy(64);};
      auto storage=[](llvm::Type *,unsigned){return false;};
      assert(ebpfos::native_set::nativeValueABI(*fn,types,btf__type_by_id(types,proto),scalar,storage));
      auto *forged=llvm::Function::Create(llvm::FunctionType::get(i64,{i64,i64,i64},false),
          llvm::GlobalValue::ExternalLinkage,"forged",module);
      assert(!ebpfos::native_set::nativeValueABI(*forged,types,btf__type_by_id(types,proto),scalar,storage));
    }
    btf__free(types);
  }
  // An unaligned ordinary member makes the aggregate MEMORY even while
  // argument registers are available. The following scalar keeps its slot.
  for(bool variadic:{false,true}) {
    auto *types=btf__new_empty();
    int byte=btf__add_int(types,"byte",1,0),word=btf__add_int(types,"word",8,0);
    int packed=btf__add_struct(types,"packed",9);
    assert(!btf__add_field(types,"tag",byte,0,0));
    assert(!btf__add_field(types,"value",word,8,0));
    assert(btf__add_decl_tag(types,"bpf:abi-align:1",packed,-1)>0);
    auto *i64=llvm::Type::getInt64Ty(context);
    auto *physical=llvm::StructType::get(context,{llvm::Type::getInt8Ty(context),i64},true);
    int proto=btf__add_func_proto(types,word);
    assert(!btf__add_func_param(types,"record",packed));
    assert(!btf__add_func_param(types,"value",word));
    if(variadic)assert(!btf__add_func_param(types,"",0));
    llvm::Module module("packed MEMORY argument",context);
    auto *function=llvm::Function::Create(llvm::FunctionType::get(i64,
        {llvm::PointerType::get(context,0),i64},variadic),llvm::GlobalValue::ExternalLinkage,"packed",module);
    function->addParamAttr(0,llvm::Attribute::getWithByValType(context,physical));
    function->addParamAttr(0,llvm::Attribute::getWithAlignment(context,llvm::Align(8)));
    auto scalar=[&](llvm::Type *type,unsigned id){return id==unsigned(word)&&type->isIntegerTy(64);};
    auto storage=[&](llvm::Type *type,unsigned id){return id==unsigned(packed)&&type==physical;};
    assert(ebpfos::native_set::nativeValueABI(*function,types,btf__type_by_id(types,proto),scalar,storage));
    auto *registers=llvm::Function::Create(llvm::FunctionType::get(i64,{i64,i64,i64},variadic),
        llvm::GlobalValue::ExternalLinkage,"registers",module);
    assert(!ebpfos::native_set::nativeValueABI(*registers,types,btf__type_by_id(types,proto),scalar,storage));
    btf__free(types);
  }
  std::puts("integer_record_result_controls_pass");
}
