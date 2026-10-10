// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic wrapper around the real canonical tk_xtime_add, never a body rewrite.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 4) return 2;
  LLVMContext c; SMDiagnostic diagnostic;
  auto m = parseIRFile(argv[1], diagnostic, c);
  if (!m) { diagnostic.print(argv[0], errs()); return 3; }
  auto *root=m->getFunction("tk_xtime_add"); auto *state=m->getNamedGlobal("timekeeper_data");
  if (!root || !state || root->arg_size()!=1 || !root->getArg(0)->getType()->isPointerTy()) return 4;
  const DataLayout &dl=m->getDataLayout();
  uint64_t bytes=dl.getTypeAllocSize(state->getValueType());
  auto offset=[&](ArrayRef<unsigned> fields) {
    Type *type=state->getValueType(); uint64_t out=0;
    if (auto *array=dyn_cast<ArrayType>(type)) { if(array->getNumElements()!=1)abort(); type=array->getElementType(); }
    for (unsigned index:fields) {
      auto *record=cast<StructType>(type);
      out+=dl.getStructLayout(record)->getElementOffset(index);
      type=record->getElementType(index);
    }
    return out;
  };
  std::error_code error;raw_fd_ostream h(argv[3],error);if(error)return 5;
  h<<"#define STATE_BYTES "<<bytes<<"\n";
  for (auto pair:{std::pair<const char*,SmallVector<unsigned,4>>{"MONO_SHIFT",{2,0,4}},
       {"RAW_SHIFT",{2,9,4}},{"MONO_NSEC",{2,0,5}},{"RAW_NSEC",{2,9,5}},
       {"MONO_SEC",{2,1}},{"RAW_SEC",{2,10}}})
    h<<"#define "<<pair.first<<" "<<offset(pair.second)<<"\n";
  auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::get(c,0)},false),
      GlobalValue::ExternalLinkage,"subtraction_control",*m);
  entry->setSection("syscall");entry->addFnAttr(Attribute::NoInline);entry->addFnAttr(Attribute::OptimizeNone);
  IRBuilder<> b(BasicBlock::Create(c,"entry",entry));auto *ctx=entry->getArg(0);ctx->setName("ctx");
  b.CreateMemCpy(state,Align(1),ctx,Align(1),bytes);
  auto *input=b.CreateGEP(b.getInt8Ty(),ctx,b.getInt64(bytes));
  auto *call=b.CreateCall(root,{input});call->setCallingConv(root->getCallingConv());call->addFnAttr(Attribute::NoBuiltin);
  auto *output=b.CreateGEP(b.getInt8Ty(),ctx,b.getInt64(bytes+16));
  b.CreateMemCpy(output,Align(1),state,Align(1),bytes);
  b.CreateRet(b.getInt32(0));
  auto *license=new GlobalVariable(*m,ArrayType::get(b.getInt8Ty(),4),true,
      GlobalValue::ExternalLinkage,ConstantDataArray::getString(c,"GPL"),"__u_subtraction_license");
  license->setSection("license");
  raw_fd_ostream out(argv[2],error,sys::fs::OF_None);if(error)return 6;
  WriteBitcodeToFile(*m,out);return 0;
}
