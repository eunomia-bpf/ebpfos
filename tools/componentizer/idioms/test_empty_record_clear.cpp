// SPDX-License-Identifier: GPL-2.0-only
#include "record_representation_transfers.h"
#include "llvm/IR/DIBuilder.h"
#include <cassert>
using namespace llvm;
int main() {
  LLVMContext context; Module module("empty-storage-controls",context);
  DIBuilder debug(module); auto *file=debug.createFile("controls.c",".");
  auto *integer=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto *empty=debug.createStructType(file,"empty",file,1,0,8,DINode::FlagZero,
      nullptr,debug.getOrCreateArray({}));
  auto annotations=debug.getOrCreateArray({MDTuple::get(context,{
      MDString::get(context,"btf_decl_tag"),MDString::get(context,"owned")})});
  auto check=[&](DIType *tail,uint64_t offset,uint64_t size,bool owned,bool expected) {
    auto *word=debug.createMemberType(file,"word",file,1,64,64,0,DINode::FlagZero,integer);
    auto *member=debug.createMemberType(file,"tail",file,1,size,8,offset,DINode::FlagZero,
        tail,owned ? annotations : DINodeArray());
    auto *record=debug.createStructType(file,"record",file,1,64,64,DINode::FlagZero,
        nullptr,debug.getOrCreateArray({word,member}));
    assert(ebpfos::zeroRepresentationSpan(record,0,8)==expected);
    assert(!ebpfos::zeroRepresentationSpan(record,0,9));
  };
  check(empty,64,0,false,true); // Trailing, complete empty storage.
  check(empty,32,0,false,true); // No bytes even inside the record.
  check(empty,72,0,false,false); // Outside the declared object.
  check(empty,63,0,false,false); // Not a byte-aligned empty member.
  check(empty,64,0,true,false); // Ownership annotation stays excluded.
  check(empty,0,8,false,false); // Inconsistent member extent.
  check(nullptr,64,0,false,false); // Missing layout is not empty storage.
  check(debug.createQualifiedType(dwarf::DW_TAG_const_type,empty),64,0,false,false);
  auto *incomplete=debug.createStructType(file,"incomplete",file,1,0,8,DINode::FlagFwdDecl,
      nullptr,debug.getOrCreateArray({}));
  check(incomplete,64,0,false,false);
  auto *array=debug.createArrayType(0,8,integer,debug.getOrCreateArray({debug.getOrCreateSubrange(0,int64_t(0))}));
  check(array,64,0,false,false); // Flexible/zero arrays do not establish emptiness.
  debug.finalize();
  outs()<<"2 empty-storage controls, 8 exclusions, 10 oversized spans passed\n";
}
