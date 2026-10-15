// SPDX-License-Identifier: GPL-2.0-only
// The real KVM regression exercises writer emission; these controls isolate
// the source-array evidence from width, pointer and interior-address guesses.
#define main field_write_table_program_main
#include "field_write_table.cpp"
#undef main
#include <cassert>
int main() {
  LLVMContext context;DataLayout layout("e-p:64:64-i64:64");
  auto *word=Type::getInt64Ty(context);
  auto *pointer=PointerType::get(context,0);
  auto *cell=StructType::get(context,{word,pointer,pointer});
  auto *array=ArrayType::get(cell,4);
  auto *view=StructType::get(context,ArrayRef<Type *>{array},false);
  auto *nested=StructType::get(context,{word,view});
  auto *two=ArrayType::get(array,2);
  assert(sourceArrayAt(array,0,cell,layout)==array);
  assert(sourceArrayAt(view,0,cell,layout)==array);
  assert(sourceArrayAt(nested,8,cell,layout)==array);
  assert(sourceArrayAt(two,96,cell,layout)==array);
  assert(!sourceArrayAt(word,0,word,layout));
  assert(!sourceArrayAt(pointer,0,cell,layout));
  assert(!sourceArrayAt(cell,0,cell,layout));
  assert(!sourceArrayAt(array,0,word,layout));
  assert(!sourceArrayAt(array,1,cell,layout));
  assert(!sourceArrayAt(array,24,cell,layout));
  assert(!sourceArrayAt(array,96,cell,layout));
  assert(!sourceArrayAt(nested,0,cell,layout));
  assert(!sourceArrayAt(ArrayType::get(cell,0),0,cell,layout));
  std::puts("SOURCE_ARRAY_STORAGE positive=4 excluded=9");
}
