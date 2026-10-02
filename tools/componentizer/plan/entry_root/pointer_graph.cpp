// SPDX-License-Identifier: GPL-2.0-only
// Report direct pointer loads and merge-dependent candidates from one argument.
// This is a bounded planning inventory, not a pointer provenance proof.
#include <llvm/IR/DataLayout.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>

#include <cstdlib>
#include <queue>
#include <set>
#include <string>

using namespace llvm;

struct PointerPath {
  Value *value;
  std::string path;
  unsigned depth;
  int64_t offset;
  bool uncertain;
};

int main(int argc, char **argv) {
  if (argc != 4) {
    errs() << "usage: pointer_graph IR FUNCTION ARGUMENT_INDEX\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) {
    diagnostic.print(argv[0], errs());
    return 1;
  }
  Function *function = module->getFunction(argv[2]);
  char *end = nullptr;
  unsigned long index = std::strtoul(argv[3], &end, 10);
  if (!function || function->isDeclaration() || !*argv[3] || *end ||
      index >= function->arg_size() ||
      !function->getArg(index)->getType()->isPointerTy()) {
    errs() << "expected a defined function and pointer argument\n";
    return 2;
  }
  const DataLayout &layout = module->getDataLayout();
  std::queue<PointerPath> queue;
  std::set<Value *> seen;
  Argument *root = function->getArg(index);
  queue.push({root, "arg" + std::to_string(index), 0, 0, false});
  seen.insert(root);
  outs() << "function\targument\tpath\tdepth\taccess\toffset_bytes\tline\tstatus\n";
  auto enqueue = [&](Value *value, const PointerPath &parent,
                     std::string path, unsigned depth, int64_t offset,
                     bool uncertain) {
    if (seen.insert(value).second)
      queue.push({value, std::move(path), depth, offset, uncertain});
    else
      outs() << function->getName() << '\t' << index << '\t' << parent.path
             << '\t' << parent.depth << "\tmerge\t" << parent.offset
             << "\t0\tunresolved_multiple_paths\n";
  };
  while (!queue.empty()) {
    PointerPath current = queue.front();
    queue.pop();
    for (User *user : current.value->users()) {
      auto *instruction = dyn_cast<Instruction>(user);
      if (!instruction || instruction->getFunction() != function) continue;
      if (auto *gep = dyn_cast<GetElementPtrInst>(instruction)) {
        if (gep->getPointerOperand() != current.value) continue;
        APInt bytes(layout.getIndexTypeSizeInBits(gep->getPointerOperandType()), 0);
        if (gep->accumulateConstantOffset(layout, bytes))
          enqueue(gep, current, current.path, current.depth,
                  current.offset + bytes.getSExtValue(), current.uncertain);
        else
          outs() << function->getName() << '\t' << index << '\t' << current.path
                 << '\t' << current.depth << "\tgep\t" << current.offset
                 << '\t' << instruction->getDebugLoc().getLine()
                 << "\tdynamic_offset_unresolved\n";
        continue;
      }
      if (isa<BitCastInst>(instruction) || isa<AddrSpaceCastInst>(instruction) ||
          isa<FreezeInst>(instruction)) {
        enqueue(instruction, current, current.path, current.depth,
                current.offset, current.uncertain);
        continue;
      }
      auto emit = [&](StringRef access, StringRef status) {
        outs() << function->getName() << '\t' << index << '\t' << current.path
               << '\t' << current.depth << '\t' << access << '\t'
               << current.offset << '\t' << instruction->getDebugLoc().getLine()
               << '\t' << (current.uncertain && access != "merge" ?
                            "candidate_after_merge" : status) << '\n';
      };
      if (auto *load = dyn_cast<LoadInst>(instruction)) {
        if (load->getPointerOperand() != current.value) continue;
        if (load->getType()->isPointerTy()) {
          emit("pointer_load", "nested_root_needs_binding");
          enqueue(load, current,
                  current.path + "+" + std::to_string(current.offset) + "*",
                  current.depth + 1, 0, current.uncertain);
        } else {
          emit("scalar_load", "direct_access");
        }
      } else if (auto *store = dyn_cast<StoreInst>(instruction)) {
        if (store->getPointerOperand() == current.value)
          emit("store", "direct_access");
        else if (store->getValueOperand() == current.value)
          emit("escape", "stored_pointer_unresolved");
      } else if (isa<PHINode>(instruction) || isa<SelectInst>(instruction)) {
        emit("merge", "merged_pointer_unresolved");
        enqueue(instruction, current, current.path + "?", current.depth,
                current.offset, true);
      } else if (isa<CallBase>(instruction)) {
        emit("call", "callee_effect_unresolved");
      }
    }
  }
  return 0;
}
