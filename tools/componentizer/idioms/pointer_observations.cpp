// SPDX-License-Identifier: GPL-2.0-only
// Read-only address-observation census. No migration or admission rule.
#include "llvm/ADT/DenseSet.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/ModuleSlotTracker.h"
#include "llvm/IR/Operator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <map>
#include <set>
using namespace llvm;
namespace {
bool integerShape(Type *type) {
  return type->isIntOrIntVectorTy();
}
bool pointerShape(Type *type) {
  return type->isPtrOrPtrVectorTy();
}
std::string spelling(Value *value, ModuleSlotTracker &slots) {
  std::string result;
  raw_string_ostream output(result);
  value->printAsOperand(output, false, slots);
  return result;
}
void constantSeeds(Constant *value, DenseSet<Value *> &seeds,
                   DenseSet<Constant *> &seen) {
  if (!seen.insert(value).second || isa<GlobalValue>(value)) return;
  if (auto *expr = dyn_cast<ConstantExpr>(value))
    if (expr->getOpcode() == Instruction::PtrToInt) seeds.insert(expr);
  for (Value *operand : value->operands())
    if (auto *child = dyn_cast<Constant>(operand)) constantSeeds(child, seeds, seen);
}
// Preserve only syntactic integer data flow, never memory or callee returns.
// A select condition is control flow, not address-bearing data.
bool propagates(Instruction &instruction, Value *input) {
  if (!integerShape(instruction.getType())) return false;
  if (auto *select = dyn_cast<SelectInst>(&instruction))
    return select->getTrueValue() == input || select->getFalseValue() == input;
  return isa<PHINode>(instruction) || isa<BinaryOperator>(instruction) ||
         isa<CastInst>(instruction) || isa<FreezeInst>(instruction) ||
         isa<ExtractElementInst>(instruction) || isa<InsertElementInst>(instruction) ||
         isa<ShuffleVectorInst>(instruction);
}
struct Observations : PassInfoMixin<Observations> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_POINTER_OBSERVATIONS_OUT");
    if (!path) report_fatal_error("pointer census needs EBPFOS_POINTER_OBSERVATIONS_OUT");
    json::Array functions;
    std::map<std::string, unsigned> totals;
    unsigned definitions = 0;
    ModuleSlotTracker slots(&module, false);
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      slots.incorporateFunction(function);
      auto spelling = [&slots](Value *value) { return ::spelling(value, slots); };
      ++definitions;
      DenseSet<Value *> seeds, tainted;
      DenseSet<Constant *> constants;
      for (Instruction &instruction : instructions(function)) {
        if (isa<PtrToIntInst>(instruction)) seeds.insert(&instruction);
        for (Value *operand : instruction.operands())
          if (auto *constant = dyn_cast<Constant>(operand))
            constantSeeds(constant, seeds, constants);
      }
      SmallVector<Value *, 32> queue;
      for (Value *seed : seeds) { tainted.insert(seed); queue.push_back(seed); }
      for (size_t head = 0; head < queue.size(); ++head)
        for (User *user : queue[head]->users()) {
          if (auto *instruction = dyn_cast<Instruction>(user)) {
            if (instruction->getFunction() == &function &&
                propagates(*instruction, queue[head]) && tainted.insert(user).second)
              queue.push_back(user);
          } else if (auto *expr = dyn_cast<ConstantExpr>(user)) {
            if (integerShape(expr->getType()) && tainted.insert(expr).second)
              queue.push_back(expr);
          }
        }
      json::Array sites, constantOrigins;
      std::set<std::string> originNames;
      for (Value *seed : seeds)
        if (auto *expr = dyn_cast<ConstantExpr>(seed))
          originNames.insert(spelling(expr));
      for (auto &name : originNames) constantOrigins.push_back(name);
      unsigned ordinal = 0;
      for (Instruction &instruction : instructions(function)) {
        ++ordinal;
        auto record = [&](StringRef category, std::initializer_list<json::Value> operands) {
          ++totals[category.str()];
          auto location = instruction.getDebugLoc();
          json::Array values;
          for (const auto &value : operands) values.push_back(value);
          sites.push_back(json::Object{{"instruction", ordinal}, {"category", category},
            {"opcode", instruction.getOpcodeName()}, {"operands", std::move(values)},
            {"file", location ? location->getFilename() : StringRef()},
            {"line", location ? location.getLine() : 0},
            {"column", location ? location.getCol() : 0}});
        };
        if (auto *cmp = dyn_cast<ICmpInst>(&instruction)) {
          if (pointerShape(cmp->getOperand(0)->getType())) {
            bool null = false;
            for (Value *value : cmp->operands())
              if (auto *constant = dyn_cast<Constant>(value)) null |= constant->isNullValue();
            StringRef category = cmp->isEquality() ?
                (null ? "pointer_null_comparison" : "pointer_equality") : "pointer_order";
            record(category, {CmpInst::getPredicateName(cmp->getPredicate()).str(),
                             spelling(cmp->getOperand(0)), spelling(cmp->getOperand(1))});
          } else if (tainted.contains(cmp->getOperand(0)) || tainted.contains(cmp->getOperand(1)))
            record("encoded_comparison", {CmpInst::getPredicateName(cmp->getPredicate()).str(),
                    spelling(cmp->getOperand(0)), spelling(cmp->getOperand(1))});
        }
        if (auto *cast = dyn_cast<PtrToIntInst>(&instruction))
          record("pointer_to_integer", {spelling(cast->getPointerOperand())});
        if (auto *cast = dyn_cast<IntToPtrInst>(&instruction))
          if (tainted.contains(cast->getOperand(0)))
            record("encoded_reconstruction", {spelling(cast->getOperand(0))});
        if (isa<BinaryOperator>(instruction) && tainted.contains(&instruction))
          record("encoded_arithmetic", {spelling(instruction.getOperand(0)),
                                        spelling(instruction.getOperand(1))});
        Value *condition = nullptr;
        if (auto *branch = dyn_cast<BranchInst>(&instruction)) {
          if (branch->isConditional()) condition = branch->getCondition();
        } else if (auto *dispatch = dyn_cast<SwitchInst>(&instruction))
          condition = dispatch->getCondition();
        else if (auto *select = dyn_cast<SelectInst>(&instruction))
          condition = select->getCondition();
        if (condition && tainted.contains(condition))
          record("encoded_control", {spelling(condition)});
        if (auto *store = dyn_cast<StoreInst>(&instruction))
          if (tainted.contains(store->getValueOperand()))
            record("encoded_store", {spelling(store->getValueOperand()),
                                     spelling(store->getPointerOperand())});
        if (auto *atomic = dyn_cast<AtomicRMWInst>(&instruction))
          if (tainted.contains(atomic->getValOperand()))
            record("encoded_atomic", {spelling(atomic->getValOperand()), spelling(atomic->getPointerOperand())});
        if (auto *atomic = dyn_cast<AtomicCmpXchgInst>(&instruction))
          if (tainted.contains(atomic->getCompareOperand()) || tainted.contains(atomic->getNewValOperand()))
            record("encoded_atomic", {spelling(atomic->getCompareOperand()),
                    spelling(atomic->getNewValOperand()), spelling(atomic->getPointerOperand())});
        if (auto *ret = dyn_cast<ReturnInst>(&instruction))
          if (ret->getReturnValue() && tainted.contains(ret->getReturnValue()))
            record("encoded_return", {spelling(ret->getReturnValue())});
        if (auto *call = dyn_cast<CallBase>(&instruction)) {
          if (isa<DbgInfoIntrinsic>(call)) continue;
          json::Array arguments;
          for (unsigned index = 0; index < call->arg_size(); ++index)
            if (tainted.contains(call->getArgOperand(index))) arguments.push_back(index);
          if (!arguments.empty())
            record(call->isInlineAsm() ? "encoded_assembly_argument" : "encoded_call_argument",
                   {spelling(call->getCalledOperand()), std::move(arguments)});
        }
      }
      if (sites.empty() && constantOrigins.empty()) continue;
      auto *debug = function.getSubprogram();
      functions.push_back(json::Object{{"function", function.getName()},
        {"file", debug ? debug->getFilename() : StringRef()},
        {"constant_address_origins", std::move(constantOrigins)},
        {"sites", std::move(sites)}});
    }
    json::Object counts;
    for (auto &[key, value] : totals) counts[key] = value;
    std::error_code error;
    raw_fd_ostream output(path, error);
    if (error) report_fatal_error("cannot write pointer census");
    output << formatv("{0:2}\n", json::Value(json::Object{{"schema", 1},
      {"definitions", definitions}, {"site_counts", std::move(counts)},
      {"functions", std::move(functions)}}));
    return PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-pointer-observations", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
          ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-pointer-observations") return false;
        passes.addPass(Observations()); return true;
      });
    }};
}
