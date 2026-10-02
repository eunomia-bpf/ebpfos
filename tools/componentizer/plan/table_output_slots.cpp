// Bounded same-TU trace from a caller-output pointer slot to direct load uses.
// This identifies candidate paths; it does not prove intervening memory effects.
#include <llvm/IR/Dominators.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/SourceMgr.h>

#include <fstream>
#include <iostream>
#include <queue>
#include <set>
#include <sstream>
#include <string>
#include <tuple>
#include <vector>

using namespace llvm;

static bool baseAndOffset(Value *value, const DataLayout &layout,
                          Value *&base, int64_t &offset) {
  if (auto *cast = dyn_cast<CastInst>(value))
    return baseAndOffset(cast->getOperand(0), layout, base, offset);
  if (auto *gep = dyn_cast<GetElementPtrInst>(value)) {
    APInt step(64, 0);
    if (!gep->accumulateConstantOffset(layout, step) ||
        !baseAndOffset(gep->getPointerOperand(), layout, base, offset))
      return false;
    offset += step.getSExtValue();
    return true;
  }
  if (!isa<Argument>(value) && !isa<AllocaInst>(value))
    return false;
  base = value;
  return true;
}

struct Root {
  std::string origin, table;
  Function *producer;
  unsigned argument;
  int64_t offset;
};

struct State {
  Function *function;
  unsigned argument;
  int64_t offset;
  std::string path;
};

int main(int argc, char **argv) {
  if (argc < 3) {
    std::cerr << "usage: table_output_slots return-uses.tsv consumer.ll ...\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic error;
  std::vector<std::unique_ptr<Module>> modules;
  for (int i = 2; i < argc; ++i) {
    auto module = parseIRFile(argv[i], error, context);
    if (!module) {
      error.print(argv[0], errs());
      return 1;
    }
    modules.push_back(std::move(module));
  }
  std::ifstream input(argv[1]);
  if (!input) {
    std::cerr << "cannot read roots: " << argv[1] << "\n";
    return 1;
  }
  std::string line;
  std::getline(input, line); // Header from table_return_uses.cpp.
  std::vector<Root> roots;
  while (std::getline(input, line)) {
    std::vector<std::string> fields;
    std::istringstream row(line);
    std::string field;
    while (std::getline(row, field, '\t'))
      fields.push_back(field);
    if (fields.size() != 8 || fields[4] != "memory_escape" ||
        fields[5] != "caller_argument")
      continue;
    unsigned argument;
    int64_t offset;
    if (StringRef(fields[6]).getAsInteger(10, argument) ||
        StringRef(fields[7]).getAsInteger(10, offset)) {
      std::cerr << "invalid output slot: " << line << "\n";
      return 1;
    }
    Function *producer = nullptr;
    for (const auto &module : modules) {
      Function *candidate = module->getFunction(fields[3]);
      if (candidate && !candidate->isDeclaration()) {
        if (producer) {
          std::cerr << "ambiguous producer: " << fields[3] << "\n";
          return 1;
        }
        producer = candidate;
      }
    }
    if (!producer || argument >= producer->arg_size()) {
      std::cerr << "missing producer or argument: " << line << "\n";
      return 1;
    }
    roots.push_back({fields[0], fields[2], producer, argument, offset});
  }
  std::cout << "origin_callee\ttable\tproducer\tproducer_argument\t"
               "slot_offset_bytes\tload_function\tsink\tsink_argument\t"
               "direct_call_path\tstatus\n";
  for (const Root &root : roots) {
    std::queue<State> pending;
    std::set<std::tuple<Function *, unsigned, int64_t>> visited;
    std::set<std::string> rows;
    pending.push({root.producer, root.argument, root.offset,
                  root.producer->getName().str()});
    while (!pending.empty()) {
      State state = pending.front();
      pending.pop();
      if (!visited.insert({state.function, state.argument, state.offset}).second)
        continue;
      // The direct call itself must dominate the load in the caller. This
      // deliberately says nothing about stores or aliasing between them.
      for (const auto &module : modules)
        for (Function &caller : *module) {
          if (caller.isDeclaration())
            continue;
          DominatorTree dom(caller);
          for (BasicBlock &block : caller)
            for (Instruction &instruction : block) {
              auto *call = dyn_cast<CallBase>(&instruction);
              if (!call || call->getCalledFunction() != state.function ||
                  state.argument >= call->arg_size())
                continue;
              Value *base = nullptr;
              int64_t actual_offset = 0;
              if (!baseAndOffset(call->getArgOperand(state.argument),
                                 module->getDataLayout(), base, actual_offset))
                continue;
              int64_t slot_offset = actual_offset + state.offset;
              std::string path = state.path + " -> " + caller.getName().str();
              if (auto *argument = dyn_cast<Argument>(base)) {
                pending.push({&caller, argument->getArgNo(), slot_offset, path});
                continue;
              }
              for (BasicBlock &load_block : caller)
                for (Instruction &load_instruction : load_block) {
                  auto *load = dyn_cast<LoadInst>(&load_instruction);
                  if (!load || !load->getType()->isPointerTy() ||
                      !dom.dominates(call, load))
                    continue;
                  Value *load_base = nullptr;
                  int64_t load_offset = 0;
                  if (!baseAndOffset(load->getPointerOperand(),
                                     module->getDataLayout(), load_base,
                                     load_offset) ||
                      load_base != base || load_offset != slot_offset)
                    continue;
                  for (User *user : load->users()) {
                    auto *sink = dyn_cast<CallBase>(user);
                    if (!sink || !sink->getCalledFunction() ||
                        sink->getCalledFunction()->isIntrinsic())
                      continue;
                    for (unsigned i = 0; i < sink->arg_size(); ++i) {
                      if (sink->getArgOperand(i) != load)
                        continue;
                      std::ostringstream result;
                      result << root.origin << '\t' << root.table << '\t'
                             << root.producer->getName().str() << '\t'
                             << root.argument << '\t' << root.offset << '\t'
                             << caller.getName().str() << '\t'
                             << sink->getCalledFunction()->getName().str()
                             << '\t' << i << '\t' << path
                             << "\tcall_dominates_matching_slot_load";
                      rows.insert(result.str());
                    }
                  }
                }
            }
        }
    }
    for (const auto &row : rows)
      std::cout << row << '\n';
  }
}
