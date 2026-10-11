// SPDX-License-Identifier: GPL-2.0-only
// Scoped source-storage audit. Escapes are unresolved, never writer proofs.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/ModuleSlotTracker.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <string>
using namespace llvm;

static void cell(StringRef text) {
  outs() << '"';
  for (char c : text) {
    if (c == '"') outs() << '"';
    outs() << c;
  }
  outs() << '"';
}
static std::string expression(const Value &value, ModuleSlotTracker &slots) {
  if (auto *inst = dyn_cast<Instruction>(&value))
    slots.incorporateFunction(*inst->getFunction());
  else if (auto *arg = dyn_cast<Argument>(&value))
    slots.incorporateFunction(*arg->getParent());
  std::string text;
  raw_string_ostream stream(text);
  value.print(stream, slots);
  return text;
}
static void row(ModuleSlotTracker &slots, StringRef global, StringRef kind, const Value &value,
                const Value *stored = nullptr) {
  auto *inst = dyn_cast<Instruction>(&value);
  cell(global); outs() << ','; cell(kind); outs() << ',';
  cell(inst ? inst->getFunction()->getName() : StringRef()); outs() << ',';
  cell(expression(value, slots)); outs() << ',';
  cell(stored ? expression(*stored, slots) : StringRef()); outs() << '\n';
}
int main(int argc, char **argv) {
  if (argc < 3) {
    errs() << "usage: writer-audit IR.bc GLOBAL [GLOBAL ...]\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  ModuleSlotTracker slots(module.get(), false);
  outs() << "global,kind,function,source,stored_value\n";
  for (int n = 2; n < argc; ++n) {
    auto *global = module->getNamedGlobal(argv[n]);
    if (!global) { errs() << "missing global: " << argv[n] << '\n'; return 1; }
    if (global->hasInitializer())
      row(slots, global->getName(), "initializer", *global->getInitializer());
    else row(slots, global->getName(), "external_initializer_unresolved", *global);
    SmallVector<Value *, 32> pending{global};
    SmallPtrSet<Value *, 32> visited;
    while (!pending.empty()) {
      auto *address = pending.pop_back_val();
      if (!visited.insert(address).second) continue;
      for (auto &use : address->uses()) {
        auto *user = use.getUser();
        unsigned operand = use.getOperandNo();
        if ((isa<GEPOperator>(user) || isa<BitCastOperator>(user) ||
             isa<AddrSpaceCastOperator>(user)) && operand == 0) {
          pending.push_back(user); continue;
        }
        if (auto *store = dyn_cast<StoreInst>(user)) {
          if (operand == StoreInst::getPointerOperandIndex())
            row(slots, global->getName(), "store", *store, store->getValueOperand());
          else row(slots, global->getName(), "address_escape_store", *store);
        } else if (auto *load = dyn_cast<LoadInst>(user)) {
          row(slots, global->getName(), "load", *load);
        } else if (auto *rmw = dyn_cast<AtomicRMWInst>(user)) {
          row(slots, global->getName(), "atomic_writer", *rmw, rmw->getValOperand());
        } else if (auto *cx = dyn_cast<AtomicCmpXchgInst>(user)) {
          row(slots, global->getName(), "conditional_atomic_writer", *cx, cx->getNewValOperand());
        } else if (isa<CallBase>(user)) {
          row(slots, global->getName(), "call_or_assembly_escape_unresolved", *user);
        } else {
          // Integer addresses, aliases, joins and unsupported address users
          // are not evidence that this storage has no other writers.
          row(slots, global->getName(), "address_escape_unresolved", *user);
        }
      }
    }
  }
}
