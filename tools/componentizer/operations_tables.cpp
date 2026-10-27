// SPDX-License-Identifier: GPL-2.0-only
// Read-only link analysis: copying a table must not change pointer comparisons.
#include "llvm/ADT/APInt.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <deque>
#include <map>
#include <set>
#include <string>
using namespace llvm;
using Names = std::set<std::string>;

static std::string typeName(StructType *type) {
 if (!type || !type->hasName()) return "";
 StringRef name = type->getName();name.consume_front("struct.");
 auto pieces = name.rsplit('.');
 if (!pieces.second.empty() && llvm::all_of(pieces.second, [](char c) {return c >= '0' && c <= '9';}))
  name = pieces.first;
 return name.str();
}
static DIType *unqualified(DIType *type) {
 while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
  auto tag = derived->getTag();
  if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
      tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type &&
      tag != dwarf::DW_TAG_atomic_type) break;
  type = derived->getBaseType();
 }
 return type;
}

struct Table {
 GlobalVariable *global;
 StructType *type;
 Names methods, barriers;
};

class Tables {
 Module &module;
 const DataLayout &layout;
 std::map<std::string, Table> tables;
 std::map<Value *, Names> values;
 std::map<std::string, Names> slots;
 std::map<std::string, std::vector<LoadInst *>> loads;
 std::deque<Value *> pending;
 struct PointerView {StructType *record; int64_t offset;};
 std::map<Value *, std::vector<PointerView>> pointerViews;
 std::map<std::string, std::vector<StructType *>> records;

 std::string key(StructType *record, uint64_t offset) {
  return typeName(record) + ":" + std::to_string(layout.getTypeAllocSize(record).getFixedValue()) +
    ":" + std::to_string(offset);
 }
 void remember(Value *pointer, StructType *record) {
  if (!pointer || !pointer->getType()->isPointerTy() || !record || !record->isSized()) return;
  int64_t offset;
  Value *base = GetPointerBaseWithConstantOffset(pointer, offset, layout);
  auto &known = pointerViews[base];
  for (auto &view : known) if (view.record == record && view.offset == offset) return;
  known.push_back({record, offset});
 }

 // A field key identifies an actual aggregate layout and byte offset. Unknown
 // stores cannot establish an object field. No source spelling is guessed.
 Names slot(Value *pointer) {
  pointer = pointer->stripPointerCasts();
  if (auto *global = dyn_cast<GlobalVariable>(pointer))
   return {"global:" + global->getName().str()};
  if (auto *allocation = dyn_cast<AllocaInst>(pointer))
   return {"stack:" + allocation->getFunction()->getName().str() + ":" + allocation->getName().str()};
  auto *gep = dyn_cast<GEPOperator>(pointer);
  if (gep) if (auto *record = dyn_cast<StructType>(gep->getSourceElementType())) {
   APInt offset(layout.getIndexTypeSizeInBits(gep->getType()), 0);
   if (record->isSized() && gep->accumulateConstantOffset(layout, offset) && !offset.isNegative())
    return {key(record, offset.getZExtValue())};
  }
  // Container-of can leave a byte GEP from an embedded inode. Retained debug
  // pointer values and structured GEPs identify enclosing source objects.
  // Keep every matching field; never select an owner by its name alone.
  int64_t offset;
  Value *base = GetPointerBaseWithConstantOffset(pointer, offset, layout);
  Names answer;
  for (auto &view : pointerViews[base]) {
   if (offset < view.offset) continue;
   uint64_t relative = uint64_t(offset) - uint64_t(view.offset);
   auto *fields = layout.getStructLayout(view.record);
   for (unsigned i = 0; i < view.record->getNumElements(); ++i)
    if (view.record->getElementType(i)->isPointerTy() && fields->getElementOffset(i) == relative)
     answer.insert(key(view.record, relative));
  }
  return answer;
 }
 void reject(const Names &names, StringRef reason) {
  for (auto &name : names) tables.at(name).barriers.insert(reason.str());
 }
 void mark(Value *value, const Names &names) {
  auto &known = values[value];auto before = known.size();
  known.insert(names.begin(), names.end());
  if (known.size() != before) pending.push_back(value);
 }
 void store(Value *pointer, const Names &names) {
  auto keys = slot(pointer);
  if (keys.empty()) {reject(names, "unresolved_table_store");return;}
  for (auto &key : keys) {
   auto &known = slots[key];auto before = known.size();
   known.insert(names.begin(), names.end());
   if (known.size() != before)
    for (auto *load : loads[key]) mark(load, known);
  }
 }
 // Only an in-bounds field address consumed by loads is a plain table read.
 // Pointer arithmetic across class objects, stores and whole-table copies
 // require more analysis and remain refused.
 bool fieldRead(GEPOperator *gep, const Names &names) {
  auto *record = dyn_cast<StructType>(gep->getSourceElementType());
  if (!record || gep->getNumIndices() != 2) return false;
  auto it = gep->idx_begin();auto *first = dyn_cast<ConstantInt>(it->get());++it;
  auto *field = dyn_cast<ConstantInt>(it->get());
  if (!first || !first->isZero() || !field || field->getZExtValue() >= record->getNumElements()) return false;
  for (auto &name : names)
   if (typeName(record) != typeName(tables.at(name).type) ||
       layout.getTypeAllocSize(record) != layout.getTypeAllocSize(tables.at(name).type)) return false;
  for (auto *use : gep->users())
   if (!isa<LoadInst>(use)) return false;
  return true;
 }
 void inspect(Value *value, const Names &names) {
  for (auto &use : value->uses()) {
   auto *user = use.getUser();
   if (auto *comparison = dyn_cast<ICmpInst>(user)) {
    Value *other = comparison->getOperand(use.getOperandNo() ? 0 : 1)->stripPointerCasts();
    if (isa<ConstantPointerNull>(other) && comparison->isEquality()) continue;
    auto *global = dyn_cast<GlobalVariable>(other);
    if (!comparison->isEquality()) {
     // Copying either operand can change ordering, even if the other one is
     // a literal table. Equality against another allocation is different.
     reject(names, global ? "table_address_ordering" : "dynamic_table_ordering");
    } else if (global && tables.count(global->getName().str())) {
     reject({global->getName().str()}, "table_address_comparison");
     // For a comparison between two literal tables both addresses matter.
     if (isa<GlobalVariable>(value)) reject(names, "table_address_comparison");
    } else if (global && global->hasInitializer() && !global->isInterposable() &&
               !global->hasGlobalUnnamedAddr() && global->getValueType()->isSized() &&
               layout.getTypeAllocSize(global->getValueType()).getFixedValue()) {
     // An address-significant, defined nonempty allocation outside the
     // candidate set cannot equal a candidate table or its private copy.
     // In particular, an empty operations table has no replaceable methods.
    } else reject(names, "dynamic_table_comparison");
   } else if (auto *read = dyn_cast<LoadInst>(user)) {
    bool firstField = true;
    for (auto &name : names) {
     auto *record = tables.at(name).type;
     firstField &= record->getNumElements() &&
       layout.getTypeStoreSize(read->getType()) <= layout.getTypeAllocSize(record->getElementType(0));
    }
    if (!firstField) reject(names, "unresolved_table_read");
   } else if (auto *write = dyn_cast<StoreInst>(user)) {
    if (use.getOperandNo() == 0) store(write->getPointerOperand(), names);
    else reject(names, "table_storage_mutation");
   } else if (auto *gep = dyn_cast<GEPOperator>(user)) {
    if (!fieldRead(gep, names)) reject(names, "unresolved_table_address_use");
   } else if (auto *call = dyn_cast<CallBase>(user)) {
    // A direct local definition exposes every use of this formal argument.
    // Follow it in the same fixed point as object fields. Returns, further
    // unknown calls and identity observations still refuse the table. A
    // declaration, replaceable binding or externally visible helper cannot
    // establish this closed body, even with read-only/nocapture attributes.
    auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
    if (!call->isArgOperand(&use) || !callee || callee->isDeclaration() ||
        callee->isInterposable() || !callee->hasLocalLinkage() || call->hasOperandBundles() ||
        call->getArgOperandNo(&use) >= callee->arg_size()) {
     reject(names, "table_address_escape");
    } else {
     mark(callee->getArg(call->getArgOperandNo(&use)), names);
    }
   } else if (isa<PHINode>(user) || isa<SelectInst>(user) || isa<FreezeInst>(user) || isa<BitCastOperator>(user)) {
    mark(user, names);
   } else if (auto *global = dyn_cast<GlobalVariable>(user)) {
    if (global->getName() != "llvm.used" && global->getName() != "llvm.compiler.used")
     reject(names, "table_initializer_escape");
   } else {
    // Calls/returns, aliases, integer encodings and aggregate copies are not
    // treated as dispatch merely because one downstream use calls a method.
    reject(names, "table_address_escape");
   }
  }
 }
public:
 explicit Tables(Module &input) : module(input), layout(input.getDataLayout()) {}
 json::Value run(const Names &types) {
  for (auto *record : module.getIdentifiedStructTypes())
   if (record->isSized()) records[typeName(record)].push_back(record);
  for (auto &global : module.globals()) {
   auto *record = dyn_cast<StructType>(global.getValueType());
   if (!record || !record->isSized() || !global.hasInitializer() ||
       (!types.empty() && !types.count(typeName(record)))) continue;
   auto *initializer = dyn_cast<ConstantStruct>(global.getInitializer());
   if (!initializer) continue;
   Names methods;
   for (auto &operand : initializer->operands())
    if (auto *function = dyn_cast<Function>(operand->stripPointerCasts())) methods.insert(function->getName().str());
   if (methods.empty()) continue;
   Table table{&global, record, std::move(methods), {}};
   if (!global.isConstant()) table.barriers.insert("mutable_table");
   tables.emplace(global.getName().str(), std::move(table));
  }
  for (auto &function : module)
   for (auto &instruction : instructions(function)) {
    if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction))
     remember(gep->getPointerOperand(), dyn_cast<StructType>(gep->getSourceElementType()));
    auto *debug = dyn_cast<DbgValueInst>(&instruction);
    if (!debug || !debug->getExpression()->getElements().empty()) continue;
    auto *pointer = dyn_cast_or_null<DIDerivedType>(unqualified(debug->getVariable()->getType()));
    if (!pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type) continue;
    auto *record = dyn_cast_or_null<DICompositeType>(unqualified(pointer->getBaseType()));
    if (!record) continue;
    StructType *chosen = nullptr;bool ambiguous = false;
    for (auto *candidate : records[record->getName().str()])
     if (layout.getTypeAllocSize(candidate).getFixedValue() * 8 == record->getSizeInBits()) {
      if (chosen && !chosen->isLayoutIdentical(candidate)) ambiguous = true;
      chosen = candidate;
     }
    if (chosen && !ambiguous) remember(debug->getValue(), chosen);
   }
  for (auto &function : module)
   for (auto &instruction : instructions(function))
    if (auto *load = dyn_cast<LoadInst>(&instruction)) {
     for (auto &key : slot(load->getPointerOperand())) loads[key].push_back(load);
    }
  for (auto &entry : tables) mark(entry.second.global, {entry.first});
  while (!pending.empty()) {
   auto *value = pending.front();pending.pop_front();inspect(value, values.at(value));
  }
  json::Array output;
  for (auto &entry : tables) {
   auto &table = entry.second;json::Array methods, barriers;
   for (auto &method : table.methods) methods.push_back(method);
   for (auto &barrier : table.barriers) barriers.push_back(barrier);
   output.push_back(json::Object{{"symbol", entry.first}, {"type", typeName(table.type)},
    {"eligible", table.barriers.empty()}, {"methods", std::move(methods)}, {"barriers", std::move(barriers)}});
  }
  return json::Object{{"format", 1}, {"tables", std::move(output)},
   {"scope", "complete supplied IR; conservative refusal of unresolved address uses; source-to-image correspondence is trusted"}};
 }
};

int main(int argc, char **argv) {
 if (argc < 2) {errs() << "usage: operations-tables IMAGE.bc [TABLE_TYPE ...]\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module = parseIRFile(argv[1], diagnostic, context);
 if (!module) {diagnostic.print(argv[0], errs());return 2;}
 Names types;for (int i = 2; i < argc; ++i) types.insert(argv[i]);
 outs() << Tables(*module).run(types) << '\n';
}
