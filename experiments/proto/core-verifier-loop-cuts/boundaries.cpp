// Diagnostic only: SSA values that must survive a basic-block boundary.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <set>
#include <fstream>
using namespace llvm;
using Values = std::set<const Value *>;
int main(int argc, char **argv) {
  if (argc != 2 && argc != 3) return 2;
  LLVMContext context; SMDiagnostic error;
  auto m = argc == 3 ? getLazyIRFileModule(argv[1], error, context, true)
                    : parseIRFile(argv[1], error, context);
  if (!m) { error.print(argv[0], errs()); return 1; }
  std::set<std::string> selection;
  if (argc == 3) {
    std::ifstream input(argv[2]); std::string name;
    while (input >> name) selection.insert(name);
    if (selection.empty()) return 3;
  }
  outs() << "function\tblocks\tir_instructions\tedges\tmax_live_values\tmax_pointer_values\tmax_live_bytes\tsummed_edge_values\tloops\tconstant_max_trip_loops\tunknown_max_trip_loops\tlargest_constant_max_trip\tpointer_phis\tsource_file\tsource_line\n";
  for (auto &f : *m) {
    if (f.isDeclaration()) continue;
    if (argc == 3 && !selection.count(f.getName().str())) continue;
    if (auto e = f.materialize()) { logAllUnhandledErrors(std::move(e), errs()); return 4; }
    DominatorTree dt(f); LoopInfo li(dt); AssumptionCache ac(f);
    TargetLibraryInfoImpl impl(Triple(m->getTargetTriple())); TargetLibraryInfo tli(impl);
    ScalarEvolution se(f, tli, ac, dt, li);
    unsigned loops = 0, bounded = 0, maximum = 0, pointerPhis = 0;
    for (Loop *loop : li.getLoopsInPreorder()) {
      ++loops; unsigned count = se.getSmallConstantMaxTripCount(loop);
      bounded += count != 0; maximum = std::max(maximum, count);
    }
    std::map<const BasicBlock *, Values> use, def, in, out;
    unsigned instructions = 0, edges = 0;
    for (auto &b : f) for (auto &i : b) {
      ++instructions;
      pointerPhis += isa<PHINode>(i) && i.getType()->isPointerTy();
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
           << maxValues << '\t' << maxPointers << '\t' << maxBytes << '\t' << total << '\t'
           << loops << '\t' << bounded << '\t' << loops - bounded << '\t' << maximum << '\t'
           << pointerPhis << '\t';
    if (auto *scope = f.getSubprogram()) outs() << scope->getFile()->getFilename() << '\t' << scope->getLine();
    else outs() << "\t";
    outs() << '\n';
  }
}
