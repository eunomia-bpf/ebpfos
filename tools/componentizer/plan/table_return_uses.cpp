// Report immediate SSA uses of calls receiving a typed ops-table global.
// Stops when the returned pointer enters memory or another call.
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

int main(int argc, char **argv) {
  if (argc < 3) {
    std::cerr << "usage: table_return_uses roots.tsv consumer.ll ...\n";
    return 2;
  }
  struct Root { std::string callee, table; unsigned argument; };
  std::vector<Root> roots;
  std::ifstream input(argv[1]);
  std::string line;
  while (std::getline(input, line)) {
    if (line.empty() || line[0] == '#')
      continue;
    std::istringstream fields(line);
    std::string callee, index, table;
    if (!std::getline(fields, callee, '\t') ||
        !std::getline(fields, index, '\t') ||
        !std::getline(fields, table, '\t')) {
      std::cerr << "invalid root row: " << line << "\n";
      return 1;
    }
    unsigned argument;
    if (StringRef(index).getAsInteger(10, argument)) {
      std::cerr << "invalid argument index: " << line << "\n";
      return 1;
    }
    roots.push_back({callee, table, argument});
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
  std::cout << "callee\targument_index\ttable\tcaller\tuse_kind\tsink"
               "\tsink_argument\tdestination_offset_bytes\n";
  for (const Root &root : roots) {
    std::set<std::string> rows;
    bool found_call = false;
    for (const auto &module : modules)
      for (Function &function : *module) {
        if (function.isDeclaration())
          continue;
        for (BasicBlock &block : function)
          for (Instruction &instruction : block) {
            auto *call = dyn_cast<CallBase>(&instruction);
            if (!call || !call->getCalledFunction() ||
                call->getCalledFunction()->getName() != root.callee ||
                root.argument >= call->arg_size())
              continue;
            auto *global = dyn_cast<GlobalVariable>(
                call->getArgOperand(root.argument)->stripPointerCasts());
            if (!global || global->getName() != root.table)
              continue;
            found_call = true;
            std::queue<Value *> pending;
            std::set<Value *> visited;
            pending.push(call);
            while (!pending.empty()) {
              Value *value = pending.front();
              pending.pop();
              if (!visited.insert(value).second)
                continue;
              for (User *user : value->users()) {
                if (auto *cast = dyn_cast<CastInst>(user)) {
                  if (cast->getType()->isPointerTy())
                    pending.push(cast);
                  continue;
                }
                if (auto *freeze = dyn_cast<FreezeInst>(user)) {
                  pending.push(freeze);
                  continue;
                }
                std::string kind, sink, index, offset;
                if (auto *use_call = dyn_cast<CallBase>(user)) {
                  Function *target = use_call->getCalledFunction();
                  if (!target || target->isIntrinsic())
                    continue;
                  for (unsigned i = 0; i < use_call->arg_size(); ++i)
                    if (use_call->getArgOperand(i) == value) {
                      kind = "direct_call_argument";
                      sink = target->getName().str();
                      index = std::to_string(i);
                      rows.insert(root.callee + '\t' +
                                  std::to_string(root.argument) + '\t' + root.table +
                                  '\t' + function.getName().str() + '\t' + kind +
                                  '\t' + sink + '\t' + index + '\t');
                    }
                  continue;
                }
                if (auto *store = dyn_cast<StoreInst>(user)) {
                  if (store->getValueOperand() != value)
                    continue;
                  kind = "memory_escape";
                  Value *address = store->getPointerOperand()->stripPointerCasts();
                  if (auto *argument = dyn_cast<Argument>(address)) {
                    sink = "caller_argument";
                    index = std::to_string(argument->getArgNo());
                    offset = "0";
                  } else if (auto *gep = dyn_cast<GetElementPtrInst>(address)) {
                    APInt byte_offset(64, 0);
                    auto *argument = dyn_cast<Argument>(
                        gep->getPointerOperand()->stripPointerCasts());
                    if (argument && gep->accumulateConstantOffset(
                            module->getDataLayout(), byte_offset)) {
                      sink = "caller_argument";
                      index = std::to_string(argument->getArgNo());
                      offset = std::to_string(byte_offset.getSExtValue());
                    } else {
                      sink = "gep_destination";
                    }
                  } else {
                    sink = "other_destination";
                  }
                } else if (isa<ReturnInst>(user)) {
                  kind = "return";
                  sink = function.getName().str();
                } else {
                  continue;
                }
                rows.insert(root.callee + '\t' + std::to_string(root.argument) +
                            '\t' + root.table + '\t' + function.getName().str() +
                            '\t' + kind + '\t' + sink + '\t' + index +
                            '\t' + offset);
              }
            }
          }
      }
    if (!found_call) {
      std::cerr << "root call absent: " << root.callee << " " << root.table << "\n";
      return 1;
    }
    if (rows.empty())
      std::cout << root.callee << '\t' << root.argument << '\t' << root.table
                << "\t\tunresolved\t\t\t\n";
    else
      for (const std::string &row : rows)
        std::cout << row << '\n';
  }
}
