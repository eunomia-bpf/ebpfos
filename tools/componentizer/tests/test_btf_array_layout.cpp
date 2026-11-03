// SPDX-License-Identifier: GPL-2.0-only
#include "../btf/btf_object_layout.h"
#include "../btf/btf_debug_types.h"
#include "llvm/Support/FileSystem.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
  assert(argc==2);btf *image=btf__new_empty();assert(image);
  int word=btf__add_int(image,"unsigned long",8,0);
  int small=btf__add_int(image,"unsigned int",4,0);
  int constant=btf__add_const(image,word);
  int pointer=btf__add_ptr(image,word);
  int rcu=btf__add_type_tag(image,"rcu",word),qualified=btf__add_ptr(image,rcu);
  int cpu=btf__add_type_tag(image,"percpu",word),cpuPointer=btf__add_ptr(image,cpu);
  int flat=btf__add_array(image,small,word,42);
  int row=btf__add_array(image,small,word,6),nested=btf__add_array(image,small,row,7);
  int constFlat=btf__add_array(image,small,constant,42);
  int pointers=btf__add_array(image,small,pointer,42);
  int qualifiedPointers=btf__add_array(image,small,qualified,42);
  int empty=btf__add_array(image,small,word,0);
  __u32 bytes=0;auto *raw=btf__raw_data(image,&bytes);assert(raw);
  std::error_code error;raw_fd_ostream out(argv[1],error,sys::fs::OF_None);assert(!error);
  out.write(static_cast<const char *>(raw),bytes);out.close();btf__free(image);
  LLVMContext context;ebpfos::ImageTypes types(argv[1],DataLayout("e-p:64:64"));
  Module module("arrays",context);DIBuilder debug(module,true);
  auto *file=debug.createFile("arrays.c","/");debug.createCompileUnit(dwarf::DW_LANG_C11,file,"test",true,"",0);
  ebpfos::DebugTypes native(types,debug,file);
  auto *leaf=native.get(word),*shortLeaf=native.get(small),*pointerLeaf=native.get(pointer);
  auto *constLeaf=native.get(constant),*rcuLeaf=native.get(qualified);
  auto *cpuLeaf=native.get(cpuPointer);assert(native.supported);
  auto array=[&](DIType *base,ArrayRef<int64_t> counts,uint64_t bits) {
    SmallVector<Metadata *,4> dimensions;
    for(int64_t count:counts)dimensions.push_back(debug.getOrCreateSubrange(0,count));
    return debug.createArrayType(bits,64,base,debug.getOrCreateArray(dimensions));
  };
  auto *two=array(leaf,{7,6},42*64),*three=array(leaf,{7,3,2},42*64);
  auto *inner=array(leaf,{6},6*64),*outer=array(inner,{7},42*64);
  unsigned cases=0;
  auto check=[&](unsigned id,DIType *source,bool expected) {
    bool actual=ebpfos::objectParameterLayout(types,id,source);
    if(actual!=expected)errs()<<"array case "<<cases+1<<" id="<<id<<" expected="<<expected<<" actual="<<actual<<"\n";
    assert(actual==expected);++cases;
  };
  check(flat,two,true);check(flat,three,true);check(nested,two,true);
  check(flat,outer,true);check(nested,outer,true);
  check(flat,array(leaf,{42},42*64),true);
  check(constFlat,array(constLeaf,{7,6},42*64),true);
  check(pointers,array(pointerLeaf,{7,6},42*64),true);
  check(qualifiedPointers,array(rcuLeaf,{7,6},42*64),true);
  check(flat,array(leaf,{7,7},49*64),false);
  check(flat,array(shortLeaf,{7,12},42*64),false);
  check(flat,array(debug.createBasicType("long",64,dwarf::DW_ATE_signed),{7,6},42*64),false);
  check(flat,array(pointerLeaf,{7,6},42*64),false);
  check(pointers,two,false);check(constFlat,two,false);
  check(flat,array(constLeaf,{7,6},42*64),false);
  check(pointers,array(rcuLeaf,{7,6},42*64),false);
  // Unspecified source tags retain the existing checked native contract.
  check(qualifiedPointers,array(pointerLeaf,{7,6},42*64),true);
  check(qualifiedPointers,array(cpuLeaf,{7,6},42*64),false);
  check(flat,array(leaf,{7,6},41*64),false);
  check(flat,array(leaf,{7,6},0),false);
  check(flat,array(leaf,{},42*64),false);
  check(empty,array(leaf,{0,42},0),false);
  check(empty,array(leaf,{-1,42},0),false);
  check(flat,array(leaf,{INT64_MAX,INT64_MAX},42*64),false);
  check(empty,array(leaf,{0},0),true);
  check(empty,array(leaf,{-1},0),true);
  // A dynamic dimension is not a proved extent.
  auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({leaf}));
  auto *scope=debug.createFunction(file,"bounds","bounds",file,1,signature,1,
      DINode::FlagZero,DISubprogram::SPFlagDefinition);
  auto *dynamic=debug.createAutoVariable(scope,"n",file,1,leaf);
  auto *range=DISubrange::get(context,dynamic,nullptr,nullptr,nullptr);
  auto *unproved=debug.createArrayType(42*64,64,leaf,debug.getOrCreateArray({range}));
  check(flat,unproved,false);
  debug.finalize();outs()<<"ARRAY_SOURCE_LAYOUT cases="<<cases<<" fixed_dimensions_and_contract_refusals\n";
}
