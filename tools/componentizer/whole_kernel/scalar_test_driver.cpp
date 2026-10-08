// SPDX-License-Identifier: GPL-2.0-only
// Signature-based differential driver. Source bodies and storage are cloned;
// the driver supplies scalar values or unobserved pointers and records results.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required), Out("out", cl::Required);
static cl::opt<std::string> Entry("entry", cl::Required);
static cl::opt<bool> Native("native", cl::init(false));
static cl::opt<bool> ExportOnly("export-only", cl::init(false));

class References : public ValueMaterializer {
  Module &unit;
public:
  SmallVector<std::pair<GlobalVariable *, GlobalVariable *>, 8> globals;
  explicit References(Module &m) : unit(m) {}
  Value *materialize(Value *value) override {
    if (auto *f = dyn_cast<Function>(value)) {
      auto *copy = Function::Create(f->getFunctionType(), f->getLinkage(),
          f->getAddressSpace(), f->getName(), &unit);
      copy->copyAttributesFrom(f); copy->setCallingConv(f->getCallingConv());
      copy->setComdat(nullptr); return copy;
    }
    if (auto *g = dyn_cast<GlobalVariable>(value)) {
      auto *copy = new GlobalVariable(unit, g->getValueType(), g->isConstant(),
          g->isDeclaration() ? GlobalValue::ExternalLinkage : GlobalValue::InternalLinkage,
          nullptr, g->getName(), nullptr, g->getThreadLocalMode(), g->getAddressSpace());
      copy->copyAttributesFrom(g); copy->setComdat(nullptr);
      copy->setLinkage(g->isDeclaration() ? GlobalValue::ExternalLinkage : GlobalValue::InternalLinkage);
      if (g->hasInitializer()) globals.emplace_back(g, copy);
      return copy;
    }
    return nullptr;
  }
};

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext c; SMDiagnostic diagnostic;
  auto source = parseIRFile(Input, diagnostic, c);
  if (!source) { diagnostic.print(argv[0], errs()); return 1; }
  auto *original = source->getFunction(Entry);
  if (ExportOnly) {
    // Compiler controls already contain their C test driver. Export the
    // selected real body as WK does, retaining every body and call unchanged.
    if (!original || original->isDeclaration())return 2;
    original->setLinkage(GlobalValue::ExternalLinkage);
    original->setVisibility(GlobalValue::DefaultVisibility);original->setComdat(nullptr);
    if (verifyModule(*source,&errs()))return 1;
    std::error_code ec;raw_fd_ostream output(Out,ec);if(ec)return 1;
    WriteBitcodeToFile(*source,output);return 0;
  }
  if (!original || original->isDeclaration() || original->isVarArg() ||
      original->arg_size() > 5 || !original->getReturnType()->isIntegerTy() ||
      original->getReturnType()->getIntegerBitWidth() > 64) return 2;
  for (Argument &arg : original->args()) {
    if (arg.getType()->isIntegerTy(32) || arg.getType()->isIntegerTy(64)) continue;
    // An ignored pointer needs no fixture pointee. Test NULL and an aligned
    // caller frame, without fabricating data for an observed source argument.
    if (!arg.getType()->isPointerTy() || arg.getType()->getPointerAddressSpace()!=0 ||
        arg.hasNonNullAttr() || arg.getDereferenceableBytes() ||
        arg.getDereferenceableOrNullBytes() || arg.hasByValAttr()) return 2;
    for (User *user : arg.users()) if (!isa<DbgVariableIntrinsic>(user)) return 2;
  }
  // This reusable scalar test does not supply a stand-in for another body.
  // Non-leaves need their actual compiled component, not a test replacement.
  for (Instruction &i : instructions(original)) if (auto *call = dyn_cast<CallBase>(&i)) {
    auto *f = call->getCalledFunction();
    if (!f || !f->isIntrinsic()) { errs() << "scalar test requires a complete leaf body\n"; return 2; }
  }
  if (auto *units = source->getNamedMetadata("llvm.dbg.cu"))
    for (MDNode *node : units->operands()) if (auto *cu = dyn_cast<DICompileUnit>(node)) {
      cu->replaceEnumTypes(nullptr); cu->replaceRetainedTypes(nullptr);
      cu->replaceGlobalVariables(nullptr); cu->replaceImportedEntities(nullptr);
      cu->replaceMacros(nullptr);
    }
  auto unit = std::make_unique<Module>(source->getModuleIdentifier(), c);
  unit->setDataLayout(source->getDataLayout()); unit->setTargetTriple(source->getTargetTriple());
  unit->setSourceFileName(source->getSourceFileName());
  if (auto *flags = source->getModuleFlagsMetadata())
    for (MDNode *node : flags->operands()) unit->getOrInsertNamedMetadata("llvm.module.flags")->addOperand(node);
  References references(*unit); ValueToValueMapTy mapping;
  auto *root = cast<Function>(references.materialize(original)); mapping[original] = root;
  auto dest = root->arg_begin();
  for (Argument &arg : original->args()) { mapping[&arg] = &*dest++; }
  SmallVector<ReturnInst *, 8> returns;
  CloneFunctionInto(root, original, mapping, CloneFunctionChangeType::DifferentModule,
      returns, "", nullptr, nullptr, &references);
  for (size_t n = 0; n < references.globals.size(); ++n) {
    auto [from, to] = references.globals[n];
    to->setInitializer(cast<Constant>(MapValue(from->getInitializer(), mapping, RF_None, nullptr, &references)));
    SmallVector<MDNode *, 2> debug; from->getMetadata(LLVMContext::MD_dbg, debug);
    for (MDNode *node : debug) to->addMetadata(LLVMContext::MD_dbg,
        *MapMetadata(node, mapping, RF_None, nullptr, &references));
  }
  root->setLinkage(GlobalValue::ExternalLinkage);
  root->removeFnAttr(Attribute::AlwaysInline); root->addFnAttr(Attribute::NoInline);
  // Native instrumentation is outside the source algorithm in both arms.
  for (StringRef name : {"fentry-call", "fentry-record", "patchable-function-entry",
                        "patchable-function-prefix"}) root->removeFnAttr(name);
  auto *entry = Function::Create(FunctionType::get(Type::getInt32Ty(c),
      {PointerType::get(c, 0)}, false), GlobalValue::ExternalLinkage, "__v_scalar_driver", *unit);
  if (!Native) entry->setSection("syscall");
  entry->addFnAttr(Attribute::NoInline); entry->addFnAttr(Attribute::OptimizeNone);
  IRBuilder<> b(BasicBlock::Create(c, "entry", entry));
  auto *storage = ArrayType::get(b.getInt64Ty(), 6);
  SmallVector<Value *, 5> args;
  for (Argument &arg : root->args()) {
    auto *slot = b.CreateConstInBoundsGEP2_32(storage, entry->getArg(0), 0, arg.getArgNo());
    auto *word = b.CreateAlignedLoad(b.getInt64Ty(), slot, Align(8));
    if (arg.getType()->isPointerTy())
      args.push_back(b.CreateSelect(b.CreateICmpEQ(b.CreateAnd(word,b.getInt64(1)),b.getInt64(0)),
          ConstantPointerNull::get(cast<PointerType>(arg.getType())),entry->getArg(0)));
    else args.push_back(b.CreateZExtOrTrunc(word, arg.getType()));
  }
  auto *call = b.CreateCall(root, args); call->setCallingConv(root->getCallingConv());
  auto *result = b.CreateZExtOrTrunc(call, b.getInt64Ty());
  b.CreateAlignedStore(result, b.CreateConstInBoundsGEP2_32(storage, entry->getArg(0), 0, 5), Align(8));
  b.CreateRet(b.getInt32(0));
  DIBuilder debug(*unit, true);
  auto *file = debug.createFile("scalar-differential-driver", ".");
  auto *cu = debug.createCompileUnit(dwarf::DW_LANG_C, file, "LLVM scalar differential test", true, "", 0);
  auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray({
      debug.createBasicType("int", 32, dwarf::DW_ATE_signed), debug.createPointerType(nullptr, 64)}));
  auto *scope = debug.createFunction(file, entry->getName(), entry->getName(), file, 1,
      signature, 1, DINode::FlagPrototyped, DISubprogram::SPFlagDefinition);
  scope->replaceUnit(cu); entry->setSubprogram(scope);
  debug.createParameterVariable(scope, "ctx", 1, file, 1, cast<DIType>(signature->getTypeArray()[1]), true);
  for (Instruction &i : entry->getEntryBlock()) i.setDebugLoc(DILocation::get(c, 1, 0, scope));
  debug.finalize();
  if (!Native) {
    auto *license = new GlobalVariable(*unit, ArrayType::get(b.getInt8Ty(), 4), true,
        GlobalValue::ExternalLinkage, ConstantDataArray::getString(c, "GPL"), "__v_license");
    license->setSection("license");
  }
  if (verifyModule(*unit, &errs())) return 1;
  std::error_code ec; raw_fd_ostream output(Out, ec);
  if (ec) return 1;
  WriteBitcodeToFile(*unit, output); return 0;
}
