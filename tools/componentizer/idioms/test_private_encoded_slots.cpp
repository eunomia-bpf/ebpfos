// SPDX-License-Identifier: GPL-2.0-only
#include "private_encoded_slots.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/ValueSymbolTable.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
using namespace llvm;
static void require(bool value, StringRef message) {
  if (!value) report_fatal_error(message);
}
int main(int argc, char **argv) {
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  require(bool(module), "fixture IR parsing failed");
  auto test = [&](StringRef name, auto edit, bool expected) {
    auto copy = CloneModule(*module);
    auto *function = copy->getFunction("decode");
    edit(*copy, *function);
    require(!verifyModule(*copy, &errs()), "invalid unsupported control");
    MapVector<StoreInst *, std::pair<Value *, Value *>> sourceStores;
    MapVector<LoadInst *, Value *> volatileObservations;
    for (Instruction &instruction : instructions(*function))
      if (auto *store = dyn_cast<StoreInst>(&instruction))
        sourceStores[store] = {store->getValueOperand(), store->getPointerOperand()};
      else if (auto *load = dyn_cast<LoadInst>(&instruction))
        if (load->isVolatile()) volatileObservations[load] = load->getPointerOperand();
    unsigned changed = ebpfos::recoverPrivateEncodedSlots(*copy);
    require(changed == unsigned(expected), name);
    require(!verifyModule(*copy, &errs()), "invalid lowering");
    if (expected) {
      for (auto &original : sourceStores)
        require(original.first->getValueOperand() == original.second.first &&
                original.first->getPointerOperand() == original.second.second,
                "source stored bytes or addresses changed");
      for (auto &original : volatileObservations)
        require(original.first->isVolatile() &&
                original.first->getPointerOperand() == original.second,
                "volatile observation or address changed");
      require(ebpfos::recoverPrivateEncodedSlots(*copy) == 0, "not idempotent");
      unsigned originalStores = 0;
      for (Instruction &instruction : instructions(*function))
        if (auto *store = dyn_cast<StoreInst>(&instruction))
          if (store->getValueOperand()->getType()->isIntegerTy(64)) ++originalStores;
      require(originalStores == 5, "source full-word stores were changed");
    }
    outs() << name << " " << (expected ? "lowered" : "excluded") << '\n';
  };
  auto value = [](Function &f, StringRef name) { return f.getValueSymbolTable()->lookup(name); };
  auto firstStore = [](Function &f) {
    for (Instruction &instruction : instructions(f))
      if (auto *store = dyn_cast<StoreInst>(&instruction)) return store;
    return static_cast<StoreInst *>(nullptr);
  };
  test("aligned private field with branch update and selected read", [](Module &, Function &) {}, true);
  test("LLVM Boolean passthrough condition", [&](Module &m, Function &f) {
    auto *branch = cast<BranchInst>(f.getEntryBlock().getTerminator());
    IRBuilder<> b(branch);
    auto *marker = Intrinsic::getDeclaration(&m, Intrinsic::bpf_passthrough,
        {b.getInt1Ty(), b.getInt1Ty()});
    branch->setCondition(b.CreateCall(marker, {b.getInt32(0), branch->getCondition()}));
  }, true);
  test("private full-word volatile observation", [&](Module &, Function &f) {
    cast<LoadInst>(value(f,"post_a"))->setVolatile(true);
    cast<LoadInst>(value(f,"post_b"))->setVolatile(true);
  }, true);
  test("public volatile observation", [&](Module &, Function &f) {
    IRBuilder<> b(cast<Instruction>(value(f,"raw")));
    b.CreateLoad(b.getInt64Ty(), f.getArg(1))->setVolatile(true);
  }, false);
  test("atomic private observation", [&](Module &, Function &f) {
    cast<LoadInst>(value(f,"post_a"))->setAtomic(AtomicOrdering::Monotonic);
  }, false);
  test("address-carrying passthrough", [&](Module &m, Function &f) {
    IRBuilder<> b(cast<Instruction>(value(f,"raw")));
    auto *marker = Intrinsic::getDeclaration(&m, Intrinsic::bpf_passthrough,
        {b.getPtrTy(), b.getPtrTy()});
    b.CreateCall(marker, {b.getInt32(0), value(f,"a")});
  }, false);
  test("private address bit in Boolean passthrough", [&](Module &m, Function &f) {
    auto *branch = cast<BranchInst>(f.getEntryBlock().getTerminator());
    IRBuilder<> b(branch);
    auto *marker = Intrinsic::getDeclaration(&m, Intrinsic::bpf_passthrough,
        {b.getInt1Ty(), b.getInt1Ty()});
    branch->setCondition(b.CreateCall(marker, {b.getInt32(0),
        b.CreateTrunc(value(f,"a_integer"), b.getInt1Ty())}));
  }, false);
  test("volatile decode", [&](Module &, Function &f) { cast<LoadInst>(value(f,"raw"))->setVolatile(true); }, false);
  test("atomic producer", [&](Module &, Function &f) { firstStore(f)->setAtomic(AtomicOrdering::Monotonic); }, false);
  test("unknown word", [&](Module &, Function &f) { firstStore(f)->setOperand(0, f.getArg(0)); }, false);
  test("missing initialization", [&](Module &, Function &f) { firstStore(f)->eraseFromParent(); }, false);
  test("noncontiguous clear mask", [&](Module &, Function &f) {
    cast<Instruction>(value(f,"cleared"))->setOperand(1, ConstantInt::get(Type::getInt64Ty(context), ~uint64_t(5)));
  }, false);
  test("tag overlaps decoded address", [&](Module &, Function &f) {
    cast<Instruction>(value(f,"tag"))->setOperand(1, ConstantInt::get(Type::getInt64Ty(context), 7));
  }, false);
  test("unaligned base", [&](Module &, Function &f) {
    cast<AllocaInst>(value(f,"a"))->setAlignment(Align(1));
    cast<AllocaInst>(value(f,"b"))->setAlignment(Align(1));
  }, false);
  test("public integer/pointer base", [&](Module &, Function &f) {
    cast<Instruction>(value(f,"a_integer"))->setOperand(0, f.getArg(1));
  }, false);
  test("partial overlapping store", [&](Module &, Function &f) {
    IRBuilder<> b(cast<Instruction>(value(f,"raw")));
    Value *p = b.CreateGEP(b.getInt8Ty(), value(f,"a"), b.getInt64(1));
    b.CreateStore(b.getInt8(7), p);
  }, false);
  test("variable private write", [&](Module &, Function &f) {
    IRBuilder<> b(cast<Instruction>(value(f,"raw")));
    b.CreateStore(b.getInt8(0), b.CreateGEP(b.getInt8Ty(), value(f,"a"), f.getArg(0)));
  }, false);
  test("encoded word escapes", [&](Module &m, Function &f) {
    IRBuilder<> b(cast<Instruction>(value(f,"cleared")));
    b.CreateStore(value(f,"raw"), m.getGlobalVariable("leak"));
  }, false);
  test("private stored pointer then loaded escape", [&](Module &m, Function &f) {
    IRBuilder<> b(cast<Instruction>(value(f,"raw")));
    Value *slot = b.CreateGEP(b.getInt8Ty(), value(f,"b"), b.getInt64(8));
    b.CreateStore(value(f,"a"), slot);
    Value *p = b.CreateLoad(b.getPtrTy(), slot);
    b.CreateStore(p, m.getGlobalVariable("pointer_leak"));
  }, false);
  test("unknown call even with readonly annotation", [&](Module &m, Function &f) {
    IRBuilder<> b(cast<Instruction>(value(f,"raw")));
    auto *callee = Function::Create(FunctionType::get(b.getVoidTy(), {b.getPtrTy()}, false),
        GlobalValue::ExternalLinkage, "unknown", m);
    callee->setMemoryEffects(MemoryEffects::readOnly());
    b.CreateCall(callee, {value(f,"a")});
  }, false);
  test("address byte escapes through memory fill", [&](Module &, Function &f) {
    IRBuilder<> b(cast<Instruction>(value(f,"cleared")));
    b.CreateMemSet(f.getArg(1), b.CreateTrunc(value(f,"raw"), b.getInt8Ty()),
                   uint64_t(8), Align(8));
  }, false);
}
