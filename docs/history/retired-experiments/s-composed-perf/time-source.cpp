// SPDX-License-Identifier: GPL-2.0-only
// Generate only a timed caller; keep the compiled Linux callee body intact.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Symbol("symbol", cl::Required);
static cl::opt<std::string> Output("out", cl::Required);
static cl::opt<unsigned> Calls("calls", cl::init(32));
static cl::opt<bool> Subprogram("as-subprogram", cl::init(false));
int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(Input, error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  Function *target = module->getFunction(Symbol);
  if (!target || target->isDeclaration() || target->isVarArg() ||
      target->arg_size() > 12 || !target->getReturnType()->isIntegerTy() ||
      target->getReturnType()->getIntegerBitWidth() > 64) {
    errs() << "timer requires a defined integer-return scalar function\n";
    return 1;
  }
  for (Argument &argument : target->args())
    if (!argument.getType()->isIntegerTy() ||
        argument.getType()->getIntegerBitWidth() > 64) {
      errs() << "timer requires integer arguments\n"; return 1;
    }
  Function *entry = Function::Create(FunctionType::get(Type::getInt32Ty(context),
      {PointerType::getUnqual(context)}, false), GlobalValue::ExternalLinkage,
      "s_source_entry", module.get());
  entry->setSection(Subprogram ? ".text" : "syscall");
  bool hasLicense = false;
  for (GlobalVariable &global : module->globals())
    hasLicense |= global.getSection() == "license";
  if (!hasLicense) {
    auto *license = ConstantDataArray::getString(context, "GPL");
    auto *global = new GlobalVariable(*module, license->getType(), true,
        GlobalValue::ExternalLinkage, license, "f_probe_license");
    global->setSection("license");
  }
  if (!module->getModuleFlag("Debug Info Version"))
    module->addModuleFlag(Module::Warning, "Debug Info Version", DEBUG_METADATA_VERSION);
  DIBuilder debug(*module, true);
  DIFile *file = debug.createFile("generated-source-timer", ".");
  debug.createCompileUnit(dwarf::DW_LANG_C, file, "LLVM source timer", true, "", 0);
  auto *intType = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
  auto *prototype = debug.createSubroutineType(debug.getOrCreateTypeArray(
      {intType, debug.createPointerType(nullptr, 64)}));
  auto *subprogram = debug.createFunction(file, entry->getName(), entry->getName(),
      file, 1, prototype, 1, DINode::FlagPrototyped,
      DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized |
      (Subprogram ? DISubprogram::SPFlagLocalToUnit : DISubprogram::SPFlagZero));
  entry->setSubprogram(subprogram);
  // Stripped source debug information must still describe subprograms to
  // libbpf. Add only metadata; no source instruction or signature changes.
  for (Function &function : *module) {
    if (function.isDeclaration() || &function == entry) continue;
    // These source definitions are private to this timed root, just as in
    // the subsequent internalize pass. Keep BTF linkage consistent with IR.
    function.setLinkage(GlobalValue::InternalLinkage);
    function.setVisibility(GlobalValue::DefaultVisibility);
    if (function.getSubprogram()) continue;
    SmallVector<Metadata *, 16> types;
    auto describe = [&](Type *type) -> DIType * {
      if (type->isIntegerTy())
        return debug.createBasicType("integer", type->getIntegerBitWidth(),
                                     dwarf::DW_ATE_unsigned);
      if (type->isPointerTy()) return debug.createPointerType(nullptr, 64);
      return nullptr;
    };
    types.push_back(describe(function.getReturnType()));
    for (Argument &arg : function.args()) types.push_back(describe(arg.getType()));
    auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
    auto *info = debug.createFunction(file, function.getName(), function.getName(),
        file, 1, signature, 1, DINode::FlagPrototyped,
        DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized |
        DISubprogram::SPFlagLocalToUnit);
    function.setSubprogram(info);
    unsigned parameter = 1;
    for (Argument &argument : function.args()) {
      if (!argument.hasName()) argument.setName("arg" + std::to_string(parameter));
      auto *variable = debug.createParameterVariable(info, argument.getName(),
          parameter++, file, 1, describe(argument.getType()), true);
      debug.insertDbgValueIntrinsic(&argument, variable, debug.createExpression(),
          DILocation::get(context, 1, 1, info),
          &*function.getEntryBlock().getFirstInsertionPt());
    }
    for (BasicBlock &block : function)
      for (Instruction &instruction : block)
        if (!instruction.getDebugLoc())
          instruction.setDebugLoc(DILocation::get(context, 1, 1, info));
  }
  BasicBlock *start = BasicBlock::Create(context, "start", entry);
  BasicBlock *loop = BasicBlock::Create(context, "loop", entry);
  BasicBlock *exit = BasicBlock::Create(context, "exit", entry);
  IRBuilder<> builder(start);
  builder.SetCurrentDebugLocation(DILocation::get(context, 1, 1, subprogram));
  Value *ctx = entry->getArg(0);
  entry->getArg(0)->setName("ctx");
  auto *variable = debug.createParameterVariable(subprogram, "ctx", 1, file, 1,
      debug.createPointerType(nullptr, 64), true);
  debug.insertDbgValueIntrinsic(ctx, variable, debug.createExpression(),
      DILocation::get(context, 1, 1, subprogram), start);
  SmallVector<Value *, 12> args;
  unsigned index = 0;
  for (Argument &argument : target->args()) {
    Value *address = builder.CreateGEP(builder.getInt64Ty(), ctx, builder.getInt64(index++));
    Value *value = builder.CreateLoad(builder.getInt64Ty(), address);
    args.push_back(builder.CreateTruncOrBitCast(value, argument.getType()));
  }
  auto *clockType = FunctionType::get(builder.getInt64Ty(), false);
  Constant *clock = ConstantExpr::getIntToPtr(builder.getInt64(5), builder.getPtrTy());
  Value *begin = builder.CreateCall(clockType, clock);
  builder.CreateBr(loop);
  builder.SetInsertPoint(loop);
  PHINode *counter = builder.CreatePHI(builder.getInt32Ty(), 2);
  PHINode *sum = builder.CreatePHI(builder.getInt64Ty(), 2);
  counter->addIncoming(builder.getInt32(0), start);
  sum->addIncoming(builder.getInt64(0), start);
  // No inlining or constant-argument specialization in this timed caller.
  // The complete source callee remains visible to the stock verifier.
  auto *call = builder.CreateCall(target, args);
  call->setCallingConv(target->getCallingConv());
  call->addFnAttr(Attribute::NoInline);
  Value *result = builder.CreateZExtOrTrunc(call, builder.getInt64Ty());
  Value *added = builder.CreateAdd(sum, result);
  Value *next = builder.CreateAdd(counter, builder.getInt32(1));
  counter->addIncoming(next, loop);
  sum->addIncoming(added, loop);
  builder.CreateCondBr(builder.CreateICmpULT(next, builder.getInt32(Calls)), loop, exit);
  builder.SetInsertPoint(exit);
  Value *end = builder.CreateCall(clockType, clock);
  builder.CreateStore(added, builder.CreateGEP(builder.getInt64Ty(), ctx, builder.getInt64(12)));
  builder.CreateStore(builder.CreateSub(end, begin),
      builder.CreateGEP(builder.getInt64Ty(), ctx, builder.getInt64(13)));
  builder.CreateStore(result, builder.CreateGEP(builder.getInt64Ty(), ctx, builder.getInt64(14)));
  builder.CreateRet(builder.getInt32(0));
  debug.finalize();
  if (verifyModule(*module, &errs())) return 1;
  std::error_code ec;
  raw_fd_ostream output(Output, ec, sys::fs::OF_None);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  WriteBitcodeToFile(*module, output);
}
