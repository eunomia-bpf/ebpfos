// SPDX-License-Identifier: GPL-2.0-only
// Scoped diagnostic: wrap canonical SHA IR; never rewrite its source body.
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "../../tools/componentizer/debug_linkage.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 5) return 2;
  LLVMContext c; SMDiagnostic diagnostic;
  auto m = parseIRFile(argv[1], diagnostic, c);
  if (!m) { diagnostic.print(argv[0], errs()); return 3; }
  auto *root = m->getFunction("sha256_blocks_generic");
  if (!root || root->arg_size() != 3) return 4;
  StringRef mode(argv[3]); unsigned blocks = 0;
  if (StringRef(argv[4]).getAsInteger(10, blocks) || (blocks != 1 && blocks != 2)) return 5;
  bool native = mode == "native";
  if (!native && mode != "global" && mode != "static") return 6;
  auto *entry = Function::Create(FunctionType::get(Type::getInt32Ty(c),
      {PointerType::get(c, 0)}, false), GlobalValue::ExternalLinkage, "sha_control", *m);
  entry->setSection("syscall"); entry->addFnAttr(Attribute::NoInline);
  entry->addFnAttr(Attribute::OptimizeNone);
  entry->getArg(0)->setName("ctx");
  // Private test storage, with original 32-byte state and 128-byte input.
  // Kernel read helpers must observe kernel memory, not userspace addresses.
  auto *storage = new GlobalVariable(*m, ArrayType::get(Type::getInt8Ty(c), 160),
      false, GlobalValue::InternalLinkage,
      ConstantAggregateZero::get(ArrayType::get(Type::getInt8Ty(c), 160)), "sha_test_storage");
  IRBuilder<> b(BasicBlock::Create(c, "entry", entry)); auto *ctx = entry->getArg(0);
  b.CreateMemCpy(storage, Align(8), ctx, Align(8), 160);
  auto *input = b.CreateGEP(b.getInt8Ty(), storage, b.getInt64(32));
  CallInst *call;
  if (native) call = b.CreateCall(root, {storage, input, b.getInt64(blocks)});
  else {
    if (!root->getArg(1)->getType()->isIntegerTy(64) ||
        !root->getArg(2)->getType()->isPointerTy()) return 7;
    auto *tail = b.CreateAlloca(b.getInt64Ty());
    // Physical ABI: state, numeric block count, packet holding input address.
    b.CreateStore(b.CreatePtrToInt(input, b.getInt64Ty()), tail);
    call = b.CreateCall(root, {storage, b.getInt64(blocks), tail});
    if (mode == "static") {
      root->setLinkage(GlobalValue::InternalLinkage);
      ebpfos::normalizeDebugLinkage(*root);
    }
  }
  call->setCallingConv(root->getCallingConv());
  auto *output = b.CreateGEP(b.getInt8Ty(), ctx, b.getInt64(160));
  b.CreateMemCpy(output, Align(8), storage, Align(8), 32);
  b.CreateRet(b.getInt32(0));
  DIBuilder debug(*m);
  auto *file = debug.createFile("sha_prepare.cpp", "/diagnostic");
  auto *unit = debug.createCompileUnit(dwarf::DW_LANG_C_plus_plus, file, "scoped SHA control", false, "", 0);
  auto *integer = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
  auto *pointer = debug.createPointerType(nullptr, 64);
  auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray({integer, pointer}));
  auto *sp = debug.createFunction(unit, "sha_control", "sha_control", file, 1,
      signature, 1, DINode::FlagZero, DISubprogram::SPFlagDefinition);
  entry->setSubprogram(sp);
  for (auto &instruction : entry->getEntryBlock())
    instruction.setDebugLoc(DILocation::get(c, 1, 0, sp));
  auto *parameter = debug.createParameterVariable(sp, "ctx", 1, file, 1, pointer, true);
  debug.insertDbgValueIntrinsic(ctx, parameter, debug.createExpression(),
      DILocation::get(c, 1, 0, sp), &*entry->getEntryBlock().begin());
  debug.finalize();
  if (!native) {
    auto *license = new GlobalVariable(*m, ArrayType::get(b.getInt8Ty(), 4), true,
        GlobalValue::ExternalLinkage, ConstantDataArray::getString(c, "GPL"), "__u_sha_license");
    license->setSection("license");
  }
  std::error_code error; raw_fd_ostream out(argv[2], error); if (error) return 8;
  WriteBitcodeToFile(*m, out); return 0;
}
