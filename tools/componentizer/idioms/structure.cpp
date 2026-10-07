// SPDX-License-Identifier: GPL-2.0-only
// Read-only configured-image structure census, not a partition/code generator.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <set>
#include <string>
using namespace llvm;
namespace {
using Names = std::set<std::string>;
json::Array names(const Names &items) {
  json::Array output;
  for (auto &name : items) output.push_back(name);
  return output;
}
std::string fileName(DIFile *debug) {
  if (debug) {
    StringRef file = debug->getFilename();
    size_t start = file.find("kernel-src/");
    return (start == StringRef::npos ? file : file.substr(start + 11)).str();
  }
  return "";
}
std::string source(Function &function) {
  auto *debug = function.getSubprogram();
  return fileName(debug ? debug->getFile() : nullptr);
}
void references(Constant *constant, Names &functions, std::set<Constant *> &seen) {
  if (!seen.insert(constant).second) return;
  Value *resolved = constant->stripPointerCastsAndAliases();
  if (auto *function = dyn_cast<Function>(resolved)) {
    if (!function->isIntrinsic()) functions.insert(function->getName().str());
    return;
  }
  // Do not chase another object's initializer: it is not this table's entry.
  if (isa<GlobalVariable>(resolved)) return;
  for (Value *operand : constant->operands())
    if (auto *child = dyn_cast<Constant>(operand)) references(child, functions, seen);
}
void globals(Constant *constant, Names &objects, std::set<Constant *> &seen) {
  if (!seen.insert(constant).second) return;
  Value *resolved = constant->stripPointerCastsAndAliases();
  if (auto *global = dyn_cast<GlobalVariable>(resolved)) {
    objects.insert(global->getName().str());
    return;
  }
  if (isa<Function>(resolved)) return;
  for (Value *operand : constant->operands())
    if (auto *child = dyn_cast<Constant>(operand)) globals(child, objects, seen);
}
DICompositeType *debugType(GlobalVariable &global) {
  SmallVector<DIGlobalVariableExpression *, 2> debug;
  global.getDebugInfo(debug);
  if (debug.empty()) return nullptr;
  DIType *type = debug.front()->getVariable()->getType();
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) type = derived->getBaseType();
  return dyn_cast_or_null<DICompositeType>(type);
}
void write(Value *pointer, Names &fields, unsigned &unknown) {
  if (isa<AllocaInst>(getUnderlyingObject(pointer))) return;
  Value *value = pointer;
  std::set<Value *> seen;
  while (seen.insert(value).second) {
    if (auto *gep = dyn_cast<GEPOperator>(value)) {
      if (auto *type = dyn_cast<StructType>(gep->getSourceElementType())) {
        std::string key = type->hasName() ? type->getName().str() : "anonymous_struct";
        key += '[';
        for (Value *index : gep->indices()) {
          if (auto *integer = dyn_cast<ConstantInt>(index)) key += std::to_string(integer->getSExtValue());
          else key += '*';
          key += ',';
        }
        fields.insert(key + ']');
        return;
      }
      value = gep->getPointerOperand();
    } else if (auto *cast = dyn_cast<CastInst>(value)) value = cast->getOperand(0);
    else break;
  }
  if (auto *global = dyn_cast<GlobalVariable>(getUnderlyingObject(pointer)))
    fields.insert("global:" + global->getName().str());
  else ++unknown;
}
struct Structure : PassInfoMixin<Structure> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_STRUCTURE_OUT");
    if (!path) report_fatal_error("structure census needs EBPFOS_STRUCTURE_OUT");
    json::Array functions, interfaces;
    for (GlobalVariable &global : module.globals()) {
      if (!global.hasInitializer()) continue;
      auto *type = dyn_cast<StructType>(global.getValueType());
      if (!type || !type->hasName()) continue;
      Names entries;
      std::set<Constant *> seen;
      references(global.getInitializer(), entries, seen);
      if (!entries.empty()) {
        json::Array members;
        DICompositeType *debug = debugType(global);
        auto *layout = module.getDataLayout().getStructLayout(type);
        Constant *initializer = global.getInitializer();
        for (unsigned index = 0; index < type->getNumElements(); ++index) {
          Constant *element = initializer->getAggregateElement(index);
          if (!element) continue;
          Names callbacks;
          std::set<Constant *> visited;
          references(element, callbacks, visited);
          if (callbacks.empty()) continue;
          std::string field;
          if (debug)
            for (DINode *element : debug->getElements())
              if (auto *member = dyn_cast<DIDerivedType>(element))
                if (member->getOffsetInBits() == layout->getElementOffset(index) * 8)
                  field = member->getName().str();
          members.push_back(json::Object{{"index", index}, {"field", field},
              {"entries", names(callbacks)}});
        }
        SmallVector<DIGlobalVariableExpression *, 2> variables;
        global.getDebugInfo(variables);
        interfaces.push_back(json::Object{{"global", global.getName()},
            {"file", fileName(variables.empty() ? nullptr : variables.front()->getVariable()->getFile())},
            {"ir_type", type->getName()}, {"source_type", debug ? debug->getName() : StringRef()},
            {"members", std::move(members)}, {"entries", names(entries)}});
      }
    }
    for (Function &function : module) {
      if (function.isIntrinsic()) continue;
      Names fields, objects, writtenGlobals;
      std::set<Constant *> constants;
      unsigned unknown = 0;
      for (Instruction &instruction : instructions(function)) {
        for (Value *operand : instruction.operands())
          if (auto *constant = dyn_cast<Constant>(operand)) globals(constant, objects, constants);
        Value *pointer = nullptr;
        if (auto *store = dyn_cast<StoreInst>(&instruction)) pointer = store->getPointerOperand();
        else if (auto *atomic = dyn_cast<AtomicRMWInst>(&instruction)) pointer = atomic->getPointerOperand();
        else if (auto *atomic = dyn_cast<AtomicCmpXchgInst>(&instruction)) pointer = atomic->getPointerOperand();
        else if (auto *memory = dyn_cast<MemIntrinsic>(&instruction)) pointer = memory->getRawDest();
        if (pointer) {
          write(pointer, fields, unknown);
          if (auto *global = dyn_cast<GlobalVariable>(getUnderlyingObject(pointer)))
            writtenGlobals.insert(global->getName().str());
        }
        if (auto *call = dyn_cast<CallBase>(&instruction))
          if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand())) {
            unsigned argument = 0;
            for (auto &constraint : assembly->ParseConstraints()) {
              if (!constraint.hasArg()) continue;
              Value *operand = call->getArgOperand(argument++);
              if (constraint.Type == InlineAsm::isOutput && constraint.isIndirect)
                write(operand, fields, unknown);
              if (constraint.Type == InlineAsm::isOutput && constraint.isIndirect)
                if (auto *global = dyn_cast<GlobalVariable>(getUnderlyingObject(operand)))
                  writtenGlobals.insert(global->getName().str());
            }
          }
      }
      auto *debug = function.getSubprogram();
      DIFile *unit = debug && debug->getUnit() ? debug->getUnit()->getFile() : nullptr;
      functions.push_back(json::Object{{"function", function.getName()},
          {"unit_file", fileName(unit)}, {"ir_instructions", function.getInstructionCount()},
          {"written_globals", names(writtenGlobals)},
          {"file", source(function)}, {"local", function.hasLocalLinkage()},
          {"declaration", function.isDeclaration()}, {"address_taken", function.hasAddressTaken()},
          {"written_fields", names(fields)}, {"unresolved_write_sites", unknown}});
      functions.back().getAsObject()->insert({"referenced_globals", names(objects)});
    }
    std::error_code error;
    raw_fd_ostream output(path, error);
    if (error) report_fatal_error("cannot write structure census");
    output << formatv("{0:2}\n", json::Value(json::Object{{"schema", 1},
        {"functions", std::move(functions)}, {"interfaces", std::move(interfaces)}}));
    return PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-structure-census", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
            ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "ebpfos-structure-census") return false;
          passes.addPass(Structure()); return true;
        });
      }};
}
