// Diagnostic only: SSA values that must survive a basic-block boundary.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/CFG.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <set>
using namespace llvm;
using Values = std::set<const Value *>;
int main(int argc, char **argv) {
  if (argc != 2) return 2;
  LLVMContext context; SMDiagnostic error;
  auto m = parseIRFile(argv[1], error, context);
  if (!m) { error.print(argv[0], errs()); return 1; }
  outs() << "function\tblocks\tir_instructions\tedges\tmax_live_values\tmax_pointer_values\tmax_live_bytes\tsummed_edge_values\n";
  for (auto &f : *m) {
    if (f.isDeclaration()) continue;
    std::map<const BasicBlock *, Values> use, def, in, out;
    unsigned instructions = 0, edges = 0;
    for (auto &b : f) for (auto &i : b) {
      ++instructions;
      if (!isa<PHINode>(i)) for (auto &operand : i.operands()) {
        auto *v = operand.get();
        if ((isa<Instruction>(v) || isa<Argument>(v)) && !def[&b].count(v)) use[&b].insert(v);
      }
      if (!i.getType()->isVoidTy()) def[&b].insert(&i);
    }
    bool changed;
    do {
      changed = false;
      for (auto &b : f) {
        Values next;
        for (auto *s : successors(&b)) {
          Values edge = in[s];
          for (auto &phi : s->phis()) {
            edge.erase(&phi);
            auto *v = phi.getIncomingValueForBlock(&b);
            if (isa<Instruction>(v) || isa<Argument>(v)) edge.insert(v);
          }
          next.insert(edge.begin(), edge.end());
        }
        Values incoming = use[&b];
        for (auto *v : next) if (!def[&b].count(v)) incoming.insert(v);
        if (next != out[&b] || incoming != in[&b]) changed = true;
        out[&b] = next; in[&b] = incoming;
      }
    } while (changed);
    uint64_t maxValues = 0, maxPointers = 0, maxBytes = 0, total = 0;
    for (auto &b : f) for (auto *s : successors(&b)) {
      ++edges;
      Values edge = in[s];
      for (auto &phi : s->phis()) {
        edge.erase(&phi);
        auto *v = phi.getIncomingValueForBlock(&b);
        if (isa<Instruction>(v) || isa<Argument>(v)) edge.insert(v);
      }
      uint64_t bytes = 0, pointers = 0;
      for (auto *v : edge) {
        auto *t = v->getType();
        pointers += t->isPointerTy();
        if (t->isSized()) bytes += m->getDataLayout().getTypeAllocSize(t).getFixedValue();
      }
      maxValues = std::max(maxValues, uint64_t(edge.size()));
      maxPointers = std::max(maxPointers, pointers);
      maxBytes = std::max(maxBytes, bytes); total += edge.size();
    }
    outs() << f.getName() << '\t' << f.size() << '\t' << instructions << '\t' << edges << '\t'
           << maxValues << '\t' << maxPointers << '\t' << maxBytes << '\t' << total << '\n';
  }
}
