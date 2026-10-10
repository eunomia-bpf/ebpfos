// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic: outline complete, integer-only basic-block payloads.
// PHIs and branches stay in the caller. No loop edge or source effect changes.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include <set>
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 4) return 2;
  LLVMContext c; SMDiagnostic error;
  auto m = parseIRFile(argv[1], error, c);
  if (!m) { error.print(argv[0], errs()); return 1; }
  auto *root = m->getFunction(argv[2]);
  if (!root || root->isDeclaration()) return 3;
  DIBuilder debug(*m, true);
  auto *file = debug.createFile("scalar-basic-block-cut", ".");
  auto *unit = debug.createCompileUnit(dwarf::DW_LANG_C, file, "prototype LLVM outline", true, "", 0);
  auto describe = [&](Type *t) {
    return debug.createBasicType("u" + std::to_string(t->getIntegerBitWidth()),
        t->getIntegerBitWidth(), dwarf::DW_ATE_unsigned);
  };
  outs() << "function,helper,block,instructions,inputs,input_bytes,output_bits\n";
  unsigned block = 0, serial = 0;
  for (BasicBlock &b : *root) {
    unsigned index = block++;
    SmallVector<Instruction *> body;
    std::set<const Instruction *> members;
    bool valid = true;
    for (Instruction &i : b) {
      if (isa<PHINode>(i) || isa<DbgInfoIntrinsic>(i) || i.isTerminator()) continue;
      // No reads, stores, calls, allocas, pointer arithmetic or aggregate ABI.
      // Trapping arithmetic is kept at its original dynamic execution point.
      if (!(isa<BinaryOperator>(i) || isa<CastInst>(i) || isa<ICmpInst>(i) || isa<SelectInst>(i)) ||
          !i.getType()->isIntegerTy()) { valid = false; break; }
      for (Value *v : i.operands()) if (!v->getType()->isIntegerTy()) valid = false;
      body.push_back(&i); members.insert(&i);
    }
    if (!valid || body.size() < 3) continue;
    SmallVector<Value *> inputs; std::set<Value *> seen;
    SmallVector<Instruction *> outputs;
    for (Instruction *i : body) {
      for (Value *v : i->operands()) {
        if (isa<Constant>(v) || (isa<Instruction>(v) && members.count(cast<Instruction>(v)))) continue;
        if (seen.insert(v).second) inputs.push_back(v);
      }
      bool escapes = false;
      for (User *u : i->users())
        if (auto *consumer = dyn_cast<Instruction>(u); !consumer || !members.count(consumer)) escapes = true;
      if (escapes) outputs.push_back(i);
    }
    if (inputs.size() > 5 || outputs.size() != 1) continue;
    SmallVector<Type *> types;
    SmallVector<Metadata *> signature{describe(outputs[0]->getType())};
    unsigned bytes = 0;
    for (Value *v : inputs) {
      types.push_back(v->getType()); signature.push_back(describe(v->getType()));
      bytes += m->getDataLayout().getTypeAllocSize(v->getType()).getFixedValue();
    }
    auto *f = Function::Create(FunctionType::get(outputs[0]->getType(), types, false),
        GlobalValue::ExternalLinkage, "proto_cut_" + std::to_string(serial++), *m);
    f->setSection(".text"); f->addFnAttr(Attribute::NoInline);
    auto *scope = debug.createFunction(file, f->getName(), f->getName(), file, 1,
        debug.createSubroutineType(debug.getOrCreateTypeArray(signature)), 1,
        DINode::FlagPrototyped, DISubprogram::SPFlagDefinition);
    scope->replaceUnit(unit); f->setSubprogram(scope);
    ValueToValueMapTy map;
    unsigned n = 0;
    for (Argument &a : f->args()) {
      a.setName("arg" + std::to_string(n)); map[inputs[n]] = &a;
      debug.createParameterVariable(scope, a.getName(), n + 1, file, 1,
          cast<DIType>(signature[n + 1]), true); ++n;
    }
    auto *entry = BasicBlock::Create(c, "entry", f);
    for (Instruction *i : body) {
      auto *clone = i->clone(); clone->insertInto(entry, entry->end()); map[i] = clone;
      RemapInstruction(clone, map, RF_IgnoreMissingLocals);
      clone->setDebugLoc(DILocation::get(c, 1, 0, scope));
    }
    IRBuilder<> result(entry); result.CreateRet(map[outputs[0]]);
    IRBuilder<> call(body[0]);
    auto *replacement = call.CreateCall(f, inputs);
    replacement->setDebugLoc(body[0]->getDebugLoc());
    // Only the one externally observed value escapes; its internal uses vanish.
    outputs[0]->replaceAllUsesWith(replacement);
    for (Instruction *i : llvm::reverse(body)) i->eraseFromParent();
    outs() << root->getName() << ',' << f->getName() << ',' << index << ',' << body.size()
           << ',' << inputs.size() << ',' << bytes << ',' << f->getReturnType()->getIntegerBitWidth() << '\n';
  }
  debug.finalize();
  if (verifyModule(*m, &errs())) return 4;
  std::error_code ec; raw_fd_ostream out(argv[3], ec);
  if (ec) return 5;
  WriteBitcodeToFile(*m, out);
}
