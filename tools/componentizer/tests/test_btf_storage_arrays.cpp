// SPDX-License-Identifier: GPL-2.0-only
#include "../btf_image_types.h"
#include "../idioms/source_initializer_witnesses.h"
#include "llvm/IR/Operator.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"
#include <cassert>
namespace ebpfos {
#include "../btf/btf_storage_types.h"
}
using namespace llvm;
int main(int argc,char **argv) {
  assert(argc==2);
  btf *data=btf__new_empty();assert(data && !libbpf_get_error(data));
  assert(!btf__set_pointer_size(data,8));
  int i64=btf__add_int(data,"unsigned long",8,0),i32=btf__add_int(data,"index",4,0);
  int pointer=btf__add_ptr(data,i64);
  int flat=btf__add_array(data,i32,i64,42),empty=btf__add_array(data,i32,i64,0);
  int row=btf__add_array(data,i32,i64,6),nested=btf__add_array(data,i32,row,7);
  int ptrs=btf__add_array(data,i32,pointer,42);
  int record=btf__add_struct(data,"ops",344);assert(record>0);
  assert(btf__add_field(data,"values",flat,0,0)==0);
  assert(btf__add_field(data,"callback",pointer,336*8,0)==0);
  __u32 bytes=0;auto *raw=btf__raw_data(data,&bytes);assert(raw);
  std::error_code error;raw_fd_ostream output(argv[1],error,sys::fs::OF_None);assert(!error);
  output.write(static_cast<const char *>(raw),bytes);output.close();btf__free(data);
  LLVMContext context;DataLayout layout("e-p:64:64");ebpfos::ImageTypes types(argv[1],layout);
  auto *word=Type::getInt64Ty(context),*small=Type::getInt32Ty(context);auto *ptr=PointerType::get(context,0);
  auto *shape=ArrayType::get(ArrayType::get(ArrayType::get(word,2),3),7);
  auto *other=ArrayType::get(ArrayType::get(word,7),6);
  assert(ebpfos::matchesStorage(types,shape,flat));
  assert(ebpfos::matchesStorage(types,shape,nested));
  assert(ebpfos::matchesStorage(types,other,flat));
  assert(ebpfos::matchesStorage(types,ArrayType::get(word,42),nested));
  assert(!ebpfos::matchesStorage(types,ArrayType::get(word,43),flat));
  assert(!ebpfos::matchesStorage(types,ArrayType::get(small,84),flat));
  assert(!ebpfos::matchesStorage(types,ArrayType::get(ptr,42),flat));
  assert(!ebpfos::matchesStorage(types,shape,ptrs));
  assert(ebpfos::matchesStorage(types,ArrayType::get(ArrayType::get(ptr,6),7),ptrs));
  assert(ebpfos::matchesStorage(types,ArrayType::get(word,0),empty));
  assert(!ebpfos::matchesStorage(types,ArrayType::get(ArrayType::get(word,7),0),empty));
  assert(ebpfos::matchesStorage(types,StructType::get(context,{shape,ptr}),record));
  assert(!ebpfos::matchesStorage(types,StructType::get(context,{shape,word}),record));
  outs()<<"13 array storage controls passed\n";
}
