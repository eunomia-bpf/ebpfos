// SPDX-License-Identifier: GPL-2.0-only
// Source effects for co-running native or eBPF versions. No IR rewriting.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/GlobalIFunc.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <set>

using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Root("function", cl::Required);
static cl::opt<std::string> Output("output", cl::Required);
static cl::opt<bool> SharedState("shared-state", cl::desc("Compare shared storage effects; allow an entry return change"));

static std::string irType(Type *type) {
  std::string text;
  raw_string_ostream out(text);
  type->print(out);
  return text;
}

// Retain complete source layouts, including pointees, field names and offsets.
// Source paths, line numbers and parameter spelling are not layout identity.
static std::string sourceType(DIType *type, SmallPtrSetImpl<DIType *> &active) {
  if (!type) return "void";
  if (type->isForwardDecl()) return "unresolved-forward-type:" + type->getName().str();
  if (type->getTag() == dwarf::DW_TAG_union_type) return "unresolved-union-layout";
  std::string key = std::to_string(type->getTag()) + ":" + type->getName().str() +
      ":" + std::to_string(type->getSizeInBits()) + ":" +
      std::to_string(type->getAlignInBits()) + ":" +
      std::to_string(type->getOffsetInBits());
  if (!active.insert(type).second) return "recursive(" + key + ")";
  if (auto *basic = dyn_cast<DIBasicType>(type))
    key += ":encoding=" + std::to_string(basic->getEncoding());
  if (auto *derived = dyn_cast<DIDerivedType>(type))
    key += "(" + sourceType(derived->getBaseType(), active) + ")";
  if (auto *signature = dyn_cast<DISubroutineType>(type))
    for (DIType *argument : signature->getTypeArray())
      key += "(" + sourceType(argument, active) + ")";
  if (auto *composite = dyn_cast<DICompositeType>(type)) {
    key += "(" + sourceType(composite->getBaseType(), active);
    for (DINode *element : composite->getElements()) {
      if (auto *field = dyn_cast<DIType>(element))
        key += ";" + sourceType(field, active);
      else if (auto *range = dyn_cast<DISubrange>(element)) {
        auto count = range->getCount().dyn_cast<ConstantInt *>();
        if (!count) key += ";unresolved-array-bound";
        else key += ";count=" + std::to_string(count->getSExtValue());
      } else key += ";unresolved-layout-element";
    }
    key += ")";
  }
  active.erase(type);
  return key;
}


// Pointer fields describe an address, not the storage of every object reachable
// from it. Shared mode refuses dereferences through loaded pointers below.
static std::string sharedType(DIType *type, SmallPtrSetImpl<DIType *> &active,
                              bool followPointer = true) {
  if (!type) return "void";
  std::string key = std::to_string(type->getTag()) + ":" + type->getName().str() +
      ":" + std::to_string(type->getSizeInBits()) + ":" +
      std::to_string(type->getAlignInBits()) + ":" + std::to_string(type->getOffsetInBits());
  if (type->isForwardDecl()) return "unresolved-forward-storage:" + key;
  if (!active.insert(type).second) return "recursive(" + key + ")";
  if (auto *basic = dyn_cast<DIBasicType>(type))
    key += ":encoding=" + std::to_string(basic->getEncoding());
  if (auto *derived = dyn_cast<DIDerivedType>(type)) {
    auto *base = derived->getBaseType();
    if (derived->getTag() == dwarf::DW_TAG_pointer_type && !followPointer) {
      // Preserve qualifiers and nominal pointee identity, including forward
      // declarations. No memory access may follow this opaque pointer field.
      key += "(pointee";
      while (base) {
        key += ":" + std::to_string(base->getTag()) + ":" + base->getName().str();
        auto *modifier = dyn_cast<DIDerivedType>(base);
        if (!modifier || modifier->getTag() == dwarf::DW_TAG_member) break;
        base = modifier->getBaseType();
      }
      key += ")";
    } else key += "(" + sharedType(base, active, false) + ")";
  }
  if (auto *signature = dyn_cast<DISubroutineType>(type))
    for (DIType *argument : signature->getTypeArray()) key += "(" + sharedType(argument, active) + ")";
  if (auto *composite = dyn_cast<DICompositeType>(type)) {
    key += "(" + sharedType(composite->getBaseType(), active, false);
    for (DINode *element : composite->getElements()) {
      if (auto *field = dyn_cast<DIType>(element)) key += ";" + sharedType(field, active, false);
      else if (auto *range = dyn_cast<DISubrange>(element)) {
        auto count = range->getCount().dyn_cast<ConstantInt *>();
        key += count ? ";count=" + std::to_string(count->getSExtValue()) : ";unresolved-array-bound";
      } else key += ";unresolved-layout-element";
    }
    key += ")";
  }
  active.erase(type);
  return key;
}

static DIType *storageType(DIType *type) {
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (derived->getTag() == dwarf::DW_TAG_pointer_type) break;
    type = derived->getBaseType();
  }
  return type;
}

static bool touchesUnion(DIType *type, int64_t offset, uint64_t bits,
                         SmallPtrSetImpl<DIType *> &active) {
  type = storageType(type);
  if (!type || !active.insert(type).second) return false;
  bool result = false;
  if (type->getSizeInBits() && (offset >= int64_t(type->getSizeInBits()) || offset + int64_t(bits) <= 0)) {
    active.erase(type);return false;
  }
  if (type->getTag() == dwarf::DW_TAG_union_type)
    result = offset < int64_t(type->getSizeInBits()) && offset + int64_t(bits) > 0;
  else if (auto *record = dyn_cast<DICompositeType>(type)) {
    if (record->getTag() == dwarf::DW_TAG_array_type) {
      // A shared access to an array containing a union remains unresolved.
      result = touchesUnion(record->getBaseType(), 0, UINT64_MAX / 4, active);
    } else for (DINode *element : record->getElements()) {
      auto *member = dyn_cast<DIDerivedType>(element);
      if (member && member->getTag() == dwarf::DW_TAG_member)
        result |= touchesUnion(member->getBaseType(), offset - member->getOffsetInBits(), bits, active);
    }
  }
  active.erase(type);
  return result;
}

struct Reader {
  Module &module;
  std::set<std::string> errors;
  std::map<std::string, json::Object> definitions;
  std::set<Function *> scanning, finished;
  DenseMap<const BasicBlock *, unsigned> blocks;
  DenseMap<const Instruction *, unsigned> positions;
  SmallPtrSet<const Value *, 32> resolving;

  explicit Reader(Module &m) : module(m) {}

  std::string layout(DIType *type, SmallPtrSetImpl<DIType *> &active) {
    return SharedState ? sharedType(type, active) : sourceType(type, active);
  }

  void memory(const Value *pointer, Type *access) {
    if (!SharedState) return;
    int64_t offset = 0;
    const Value *base = GetPointerBaseWithConstantOffset(pointer, offset, module.getDataLayout());
    DIType *type = nullptr;
    if (auto *argument = dyn_cast<Argument>(base)) {
      auto *debug = argument->getParent()->getSubprogram();
      if (debug && debug->getType() && debug->getType()->getTypeArray().size() > argument->getArgNo() + 1) {
        type = storageType(debug->getType()->getTypeArray()[argument->getArgNo() + 1]);
        auto *ptr = dyn_cast_or_null<DIDerivedType>(type);
        type = ptr && ptr->getTag() == dwarf::DW_TAG_pointer_type ? ptr->getBaseType() : nullptr;
      }
    } else if (auto *global = dyn_cast<GlobalVariable>(base)) {
      SmallVector<DIGlobalVariableExpression *> debug;
      global->getDebugInfo(debug);
      if (debug.size() == 1) type = debug[0]->getVariable()->getType();
    } else {
      unknown("unresolved_shared_memory_base");return;
    }
    if (!type) { unknown("memory_without_source_storage");return; }
    SmallPtrSet<DIType *, 16> active;
    if (offset < 0 || uint64_t(offset) > uint64_t(INT64_MAX / 8) || touchesUnion(type, offset * 8, module.getDataLayout().getTypeStoreSize(access).getFixedValue() * 8, active))
      unknown("union_or_negative_storage_access");
  }

  std::string unknown(const Twine &reason) {
    errors.insert(reason.str());
    return "unknown(" + reason.str() + ")";
  }

  std::string identity(const Instruction *instruction) {
    return "b" + std::to_string(blocks.lookup(instruction->getParent())) +
        ".i" + std::to_string(positions.lookup(instruction));
  }

  std::string attributes(AttributeList list) {
    std::string text;
    raw_string_ostream out(text);
    list.print(out);
    return text;
  }

  std::string value(const Value *v) {
    if (!resolving.insert(v).second) return unknown("cyclic_value");
    std::string result = resolve(v);
    resolving.erase(v);
    return result;
  }

  std::string aggregate(const Value *v, Type *type, SmallVectorImpl<unsigned> &indices) {
    if (!type->isAggregateType()) {
      Value *element = FindInsertedValue(const_cast<Value *>(v), indices);
      return element ? value(element) : unknown("unresolved_aggregate_element");
    }
    std::string text = "aggregate:" + irType(type) + "(";
    unsigned count = type->isStructTy() ? cast<StructType>(type)->getNumElements() :
        cast<ArrayType>(type)->getNumElements();
    for (unsigned i = 0; i < count; ++i) {
      indices.push_back(i);
      Type *element = type->isStructTy() ? cast<StructType>(type)->getElementType(i) :
          cast<ArrayType>(type)->getElementType();
      text += std::to_string(i) + "=" + aggregate(v, element, indices) + ";";
      indices.pop_back();
    }
    return text + ")";
  }

  std::string resolve(const Value *v) {
    if (auto *a = dyn_cast<Argument>(v)) return "arg" + std::to_string(a->getArgNo());
    if (isa<GlobalAlias>(v) || isa<GlobalIFunc>(v)) return unknown("unresolved_global_alias");
    if (isa<Function>(v)) return unknown("address_taken_function");
    if (auto *g = dyn_cast<GlobalVariable>(v)) {
      if (g->isThreadLocal()) return unknown("thread_local_storage");
      SmallVector<DIGlobalVariableExpression *> debug;
      g->getDebugInfo(debug);
      if (debug.size() != 1) return unknown("global_without_unique_source_type");
      SmallPtrSet<DIType *, 16> active;
      auto type = layout(debug[0]->getVariable()->getType(), active);
      if (StringRef(type).contains("unresolved")) unknown("incomplete_global_source_layout");
      return "global(" + g->getName().str() + ":" +
          type + ")";
    }
    if (auto *a = dyn_cast<AllocaInst>(v))
      return "local(" + identity(a) + ":" + irType(a->getAllocatedType()) + ")";
    if (auto *g = dyn_cast<GEPOperator>(v)) {
      APInt offset(module.getDataLayout().getIndexSizeInBits(g->getPointerAddressSpace()), 0);
      if (!g->accumulateConstantOffset(module.getDataLayout(), offset))
        return unknown("dynamic_field_address");
      SmallString<32> number;
      offset.toString(number, 10, true);
      return "field(" + value(g->getPointerOperand()) + ":" +
          irType(g->getSourceElementType()) + ":" + number.str().str() +
          (g->isInBounds() ? ":inbounds" : "") + ")";
    }
    if (auto *op = dyn_cast<Operator>(v)) {
      if (op->getOpcode() == Instruction::BitCast)
        return value(op->getOperand(0));
      if (op->getOpcode() == Instruction::IntToPtr ||
          op->getOpcode() == Instruction::AddrSpaceCast)
        return unknown("erased_pointer_address");
    }
    if (isa<ConstantExpr>(v)) return unknown("unmodeled_constant_expression");
    if (isa<BlockAddress>(v)) return unknown("block_address");
    if (auto *load = dyn_cast<LoadInst>(v))
      return "load(" + irType(load->getType()) + ":" + value(load->getPointerOperand()) + ")";
    if (auto *call = dyn_cast<CallBase>(v)) return "call-result(" + identity(call) + ")";
    if (auto *a = dyn_cast<AtomicRMWInst>(v)) return "atomic-result(" + identity(a) + ")";
    if (auto *a = dyn_cast<AtomicCmpXchgInst>(v)) return "cmpxchg-result(" + identity(a) + ")";
    if (isa<InsertValueInst>(v)) {
      SmallVector<unsigned> indices;
      return aggregate(v, v->getType(), indices);
    }
    if (isa<ConstantPointerNull>(v)) return "null";
    if (isa<UndefValue>(v) || isa<PoisonValue>(v)) return unknown("undefined_value");
    if (auto *c = dyn_cast<Constant>(v)) {
      std::string text;
      raw_string_ostream out(text);
      c->printAsOperand(out, true);
      return text;
    }
    auto *instruction = dyn_cast<Instruction>(v);
    if (!instruction) return unknown("unsupported_value");
    if (v->getType()->isPointerTy()) return unknown("unresolved_pointer_alias");
    if (isa<PHINode>(v)) return unknown("cyclic_or_merged_scalar");
    std::string text = std::string(instruction->getOpcodeName()) + ":" + irType(v->getType()) + "(";
    if (auto *compare = dyn_cast<CmpInst>(v)) text += std::to_string(compare->getPredicate()) + ":";
    if (auto *overflow = dyn_cast<OverflowingBinaryOperator>(v))
      text += std::string(overflow->hasNoUnsignedWrap() ? "nuw:" : "") +
          (overflow->hasNoSignedWrap() ? "nsw:" : "");
    text += "flags=" + std::to_string(instruction->getRawSubclassOptionalData()) + ":";
    if (auto *extract = dyn_cast<ExtractValueInst>(v))
      for (unsigned index : extract->getIndices()) text += "index=" + std::to_string(index) + ":";
    if (auto *insert = dyn_cast<InsertValueInst>(v))
      for (unsigned index : insert->getIndices()) text += "index=" + std::to_string(index) + ":";
    if (auto *shuffle = dyn_cast<ShuffleVectorInst>(v))
      for (int lane : shuffle->getShuffleMask()) text += "lane=" + std::to_string(lane) + ":";
    for (const Value *operand : instruction->operands()) text += value(operand) + ";";
    return text + ")";
  }

  std::string ordering(AtomicOrdering order, SyncScope::ID scope) {
    SmallVector<StringRef> names;
    module.getContext().getSyncScopeNames(names);
    return std::to_string(unsigned(order)) + ":scope=" + names[scope].str();
  }

  json::Object read(Function &function) {
    auto saved_blocks = std::move(blocks);
    auto saved_positions = std::move(positions);
    unsigned n = 0;
    for (auto &block : function) {
      blocks[&block] = n++;
      unsigned position = 0;
      for (auto &instruction : block) positions[&instruction] = position++;
    }
    json::Array signature, graph;
    auto *debug = function.getSubprogram();
    if (!debug || !debug->getType()) unknown("function_without_source_type:" + function.getName());
    else for (DIType *type : debug->getType()->getTypeArray()) {
      SmallPtrSet<DIType *, 16> active;
      auto description = layout(type, active);
      if (StringRef(description).contains("unresolved")) unknown("incomplete_source_layout");
      signature.push_back(description);
    }
    for (auto &block : function) {
      json::Array events, successors;
      for (auto &instruction : block) {
        json::Object event;
        if (auto *load = dyn_cast<LoadInst>(&instruction)) {
          memory(load->getPointerOperand(), load->getType());
          event = json::Object{ {"kind", "read"}, {"address", value(load->getPointerOperand())},
              {"type", irType(load->getType())}, {"volatile", load->isVolatile()},
              {"alignment", load->getAlign().value()},
              {"order", ordering(load->getOrdering(), load->getSyncScopeID())} };
        } else if (auto *store = dyn_cast<StoreInst>(&instruction)) {
          memory(store->getPointerOperand(), store->getValueOperand()->getType());
          event = json::Object{ {"kind", "write"}, {"address", value(store->getPointerOperand())},
              {"value", value(store->getValueOperand())}, {"type", irType(store->getValueOperand()->getType())},
              {"volatile", store->isVolatile()},
              {"alignment", store->getAlign().value()},
              {"order", ordering(store->getOrdering(), store->getSyncScopeID())} };
        } else if (auto *atomic = dyn_cast<AtomicRMWInst>(&instruction)) {
          memory(atomic->getPointerOperand(), atomic->getValOperand()->getType());
          event = json::Object{ {"kind", "atomic"}, {"operation", AtomicRMWInst::getOperationName(atomic->getOperation())},
              {"address", value(atomic->getPointerOperand())}, {"value", value(atomic->getValOperand())},
              {"volatile", atomic->isVolatile()},
              {"alignment", atomic->getAlign().value()},
              {"order", ordering(atomic->getOrdering(), atomic->getSyncScopeID())} };
        } else if (auto *atomic = dyn_cast<AtomicCmpXchgInst>(&instruction)) {
          memory(atomic->getPointerOperand(), atomic->getNewValOperand()->getType());
          event = json::Object{ {"kind", "cmpxchg"}, {"address", value(atomic->getPointerOperand())},
              {"compare", value(atomic->getCompareOperand())}, {"value", value(atomic->getNewValOperand())},
              {"weak", atomic->isWeak()}, {"volatile", atomic->isVolatile()},
              {"alignment", atomic->getAlign().value()},
              {"order", ordering(atomic->getSuccessOrdering(), atomic->getSyncScopeID())},
              {"failure_order", ordering(atomic->getFailureOrdering(), atomic->getSyncScopeID())} };
        } else if (auto *fence = dyn_cast<FenceInst>(&instruction)) {
          event = json::Object{ {"kind", "fence"}, {"order", ordering(fence->getOrdering(), fence->getSyncScopeID())} };
        } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
          auto *target = call->getCalledFunction();
          if (isa<DbgInfoIntrinsic>(call) || (target && target->isIntrinsic() &&
              (target->getIntrinsicID() == Intrinsic::lifetime_start ||
               target->getIntrinsicID() == Intrinsic::lifetime_end))) continue;
          if (SharedState && isa<MemIntrinsic>(call)) unknown("unresolved_shared_memory_intrinsic");
          if (call->hasOperandBundles()) unknown("unmodeled_call_operand_bundle");
          if (!target) {
            unknown(call->isInlineAsm() ? "opaque_inline_assembly" : "indirect_call");
            event = json::Object{{"kind", "unresolved_call"}};
          } else {
            json::Array arguments;
            for (const Value *argument : call->args()) arguments.push_back(value(argument));
            event = json::Object{{"kind", "call"}, {"callee", target->getName()},
                {"arguments", std::move(arguments)}, {"signature", irType(target->getFunctionType())},
                {"calling_convention", unsigned(call->getCallingConv())},
                {"attributes", attributes(call->getAttributes())}};
            if (!target->isIntrinsic()) {
              if (target->isDeclaration()) unknown("unresolved_external:" + target->getName());
              else scan(*target);
            } else if (call->mayReadOrWriteMemory() && !isa<MemIntrinsic>(call)) {
              unknown("unmodeled_memory_intrinsic:" + target->getName());
            }
          }
        } else if (instruction.mayReadOrWriteMemory()) unknown("unmodeled_memory_instruction");
        if (!event.empty()) events.push_back(std::move(event));
      }
      auto *terminator = block.getTerminator();
      for (auto *successor : llvm::successors(&block)) successors.push_back(blocks.lookup(successor));
      json::Object node{{"events", std::move(events)}, {"successors", std::move(successors)}};
      node["terminator"] = terminator->getOpcodeName();
      if (auto *branch = dyn_cast<BranchInst>(terminator)) {
        if (branch->isConditional()) node["condition"] = value(branch->getCondition());
      } else if (auto *branch = dyn_cast<SwitchInst>(terminator)) {
        node["condition"] = value(branch->getCondition());
        json::Array cases;
        for (auto &item : branch->cases()) cases.push_back(value(item.getCaseValue()));
        node["cases"] = std::move(cases);
      } else if (auto *returned = dyn_cast<ReturnInst>(terminator)) {
        if (const Value *result = returned->getReturnValue()) {
          if (!SharedState || function.getName() != Root || !result->getType()->isIntegerTy() ||
              isa<UndefValue>(result) || isa<PoisonValue>(result)) node["return"] = value(result);
        }
      } else if (!isa<UnreachableInst>(terminator))
        unknown("unsupported_control_flow");
      graph.push_back(std::move(node));
    }
    blocks = std::move(saved_blocks);
    positions = std::move(saved_positions);
    return json::Object{{"signature", std::move(signature)}, {"ir_signature", irType(function.getFunctionType())},
        {"attributes", attributes(function.getAttributes())},
        {"calling_convention", unsigned(function.getCallingConv())}, {"blocks", std::move(graph)}};
  }

  void scan(Function &function) {
    if (finished.count(&function)) return;
    if (!scanning.insert(&function).second) { unknown("recursive_call_graph"); return; }
    definitions[function.getName().str()] = read(function);
    scanning.erase(&function);
    finished.insert(&function);
  }

  json::Object report(Function &function) {
    scan(function);
    json::Object bodies;
    for (auto &entry : definitions)
      bodies[SharedState && entry.first == function.getName() ? "$entry" : entry.first] = std::move(entry.second);
    json::Array unresolved;
    for (const auto &error : errors) unresolved.push_back(error);
    return json::Object{{"format", 1}, {"function", SharedState ? StringRef("$entry") : function.getName()},
        {"comparison", SharedState ? "shared-state" : "complete-source"},
        {"target", module.getTargetTriple()}, {"data_layout", module.getDataLayoutStr()},
        {"complete", errors.empty()}, {"unresolved", std::move(unresolved)},
        {"definitions", std::move(bodies)}};
  }
};

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(Input, diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  auto *function = module->getFunction(Root);
  if (!function || function->isDeclaration()) { errs() << "source definition unavailable\n"; return 2; }
  Reader reader(*module);
  std::error_code error;
  raw_fd_ostream output(Output, error);
  if (error) { errs() << error.message() << '\n'; return 2; }
  output << json::Value(reader.report(*function)) << '\n';
  return 0;
}
