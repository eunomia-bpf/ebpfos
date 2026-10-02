// Bounded, same-build LLVM IR trace from a pointer parameter to direct stores.
// Only SSA forwarding and direct calls are followed; aliases through memory,
// indirect calls, PHIs and selects are deliberately outside this analysis.
#include <llvm/IR/Constants.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/SourceMgr.h>

#include <algorithm>
#include <fstream>
#include <iostream>
#include <map>
#include <queue>
#include <set>
#include <sstream>
#include <string>
#include <tuple>
#include <vector>

using namespace llvm;

struct State {
  Function *function;
  unsigned argument;
  std::string path;
};

int main(int argc, char **argv) {
  if (argc < 3) {
    std::cerr << "usage: table_parameter_flow roots.tsv module.ll ...\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic error;
  std::vector<std::unique_ptr<Module>> modules;
  std::map<std::string, std::vector<Function *>> definitions;
  for (int i = 2; i < argc; ++i) {
    auto module = parseIRFile(argv[i], error, context);
    if (!module) {
      error.print(argv[0], errs());
      return 1;
    }
    for (Function &function : *module)
      if (!function.isDeclaration())
        definitions[function.getName().str()].push_back(&function);
    modules.push_back(std::move(module));
  }

  std::ifstream roots(argv[1]);
  if (!roots) {
    std::cerr << "cannot read roots: " << argv[1] << "\n";
    return 1;
  }
  std::cout << "root_function\troot_argument\tstatus\tstore_function\tstruct"
               "\tstruct_size_bytes\tfield_index\toffset_bytes\tcall_path\n";
  std::string line;
  while (std::getline(roots, line)) {
    if (line.empty() || line[0] == '#')
      continue;
    std::istringstream fields(line);
    std::string root_name, index_text;
    if (!std::getline(fields, root_name, '\t') ||
        !std::getline(fields, index_text, '\t')) {
      std::cerr << "invalid root row: " << line << "\n";
      return 1;
    }
    unsigned root_index;
    if (StringRef(index_text).getAsInteger(10, root_index)) {
      std::cerr << "invalid argument index: " << line << "\n";
      return 1;
    }
    auto roots_found = definitions[root_name];
    if (roots_found.size() != 1 || root_index >= roots_found[0]->arg_size()) {
      std::cerr << "root must have one definition and a valid argument: " << line
                << "\n";
      return 1;
    }
    std::queue<State> pending;
    pending.push({roots_found[0], root_index, root_name});
    std::set<std::pair<Function *, unsigned>> visited;
    std::set<std::string> results;
    while (!pending.empty()) {
      State state = pending.front();
      pending.pop();
      if (!visited.insert({state.function, state.argument}).second)
        continue;
      std::queue<Value *> values;
      std::set<Value *> seen_values;
      values.push(state.function->getArg(state.argument));
      while (!values.empty()) {
        Value *value = values.front();
        values.pop();
        if (!seen_values.insert(value).second)
          continue;
        for (User *user : value->users()) {
          if (auto *cast = dyn_cast<CastInst>(user)) {
            if (cast->getType()->isPointerTy())
              values.push(cast);
            continue;
          }
          if (auto *freeze = dyn_cast<FreezeInst>(user)) {
            values.push(freeze);
            continue;
          }
          if (auto *store = dyn_cast<StoreInst>(user)) {
            if (store->getValueOperand() != value)
              continue;
            auto *gep = dyn_cast<GetElementPtrInst>(
                store->getPointerOperand()->stripPointerCasts());
            if (!gep)
              continue;
            auto *structure = dyn_cast<StructType>(gep->getSourceElementType());
            if (!structure || !structure->hasName() || gep->getNumIndices() < 2)
              continue;
            auto index = gep->idx_begin();
            auto *base = dyn_cast<ConstantInt>(index->get());
            auto *field = dyn_cast<ConstantInt>((++index)->get());
            if (!base || !base->isZero() || !field)
              continue;
            APInt offset(64, 0);
            if (!gep->accumulateConstantOffset(
                    state.function->getParent()->getDataLayout(), offset))
              continue;
            std::ostringstream row;
            row << root_name << '\t' << root_index << "\tdirect_ssa_store\t"
                << state.function->getName().str() << '\t'
                << structure->getName().str() << '\t'
                << state.function->getParent()->getDataLayout()
                       .getTypeAllocSize(structure) << '\t'
                << field->getZExtValue() << '\t' << offset.getSExtValue()
                << '\t' << state.path;
            results.insert(row.str());
            continue;
          }
          auto *call = dyn_cast<CallBase>(user);
          if (!call)
            continue;
          Function *callee = call->getCalledFunction();
          if (!callee || callee->isIntrinsic())
            continue;
          for (unsigned i = 0; i < call->arg_size(); ++i) {
            if (call->getArgOperand(i) != value)
              continue;
            std::vector<Function *> candidates;
            if (!callee->isDeclaration())
              candidates.push_back(callee);
            else
              for (Function *definition : definitions[callee->getName().str()])
                if (!definition->hasLocalLinkage())
                  candidates.push_back(definition);
            if (candidates.size() != 1 ||
                candidates[0]->getFunctionType() != callee->getFunctionType() ||
                candidates[0]->arg_size() <= i)
              continue;
            pending.push({candidates[0], i,
                          state.path + " -> " + callee->getName().str()});
          }
        }
      }
    }
    if (results.empty())
      std::cout << root_name << '\t' << root_index
                << "\tunresolved\t\t\t\t\t\t\n";
    else
      for (const auto &result : results)
        std::cout << result << '\n';
  }
}
