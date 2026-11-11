// SPDX-License-Identifier: GPL-2.0-only
// Read-only link analysis: copying a table must not change pointer comparisons.
#include "llvm/ADT/APInt.h"
#include "llvm/ADT/MapVector.h"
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
#include "native_set/native_table_entry.h"
#include "btf/source_bindings.h"
#include "pool.h"
#include <algorithm>
#include <cstdlib>
#include <deque>
#include <functional>
#include <map>
#include <optional>
#include <set>
#include <string>
#include <thread>
#include <tuple>
#include <vector>
using namespace llvm;
using Names = std::set<std::string>;

// The worker count and its memory bound come from the one shared rule
// (tools/componentizer/pool.h), so this file sizes its pool the same way the
// component stages do. It is also built standalone, which is why the rule
// lives in a header rather than in a caller.
static inline size_t tableJobs(size_t units = 1) {
 return ebpfos::parallel::jobs(units);
}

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
 uint64_t bits;
 Names methods, barriers;
 std::map<uint64_t,Function *> callbacks;
 json::Array shapes;
};

class Tables {
 Module &module;
 const DataLayout &layout;
 std::map<std::string, Table> tables;
 std::map<Value *, Names> values;
 std::map<std::string, Names> slots;
 std::map<std::string, std::vector<LoadInst *>> loads;
 std::deque<Value *> pending;
 using Bindings = std::vector<Function *>;
 struct RecordUse {
  Value *value;StructType *type;uint64_t field, offset;Bindings callbacks;Names names;
 };
 std::deque<RecordUse> recordPending;
 using RecordKey = std::tuple<Value *, StructType *, uint64_t, uint64_t, Bindings>;
 std::map<RecordKey, Names> recordValues;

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
 // Track the enclosing constant record separately from its stored table
 // value. Casts cannot change the byte location of that value. Array indices
 // may move by whole records; an unresolved displacement remains refused.
 void record(Value *value, StructType *type, uint64_t field, uint64_t offset,
             const Bindings &callbacks, const Names &names) {
  auto &known = recordValues[{value, type, field, offset, callbacks}];
  auto before = known.size();known.insert(names.begin(), names.end());
  if (known.size() != before) recordPending.push_back({value, type, field, offset, callbacks, known});
 }
 Function *callback(Value *value, const Bindings &bindings) {
  value = value->stripPointerCasts();
  if (auto *function = dyn_cast<Function>(value)) return function;
  if (auto *argument = dyn_cast<Argument>(value))
   if (argument->getArgNo() < bindings.size()) return bindings[argument->getArgNo()];
  return nullptr;
 }
 void inspectRecord(const RecordUse &state) {
  const auto &names = state.names;
  uint64_t bytes = layout.getTypeAllocSize(state.type).getFixedValue();
  auto *fields = layout.getStructLayout(state.type);
  unsigned member = fields->getElementContainingOffset(state.field);
  uint64_t pointerBytes = layout.getTypeStoreSize(state.type->getElementType(member)).getFixedValue();
  for (auto &use : state.value->uses()) {
   auto *user = use.getUser();
   if (auto *load = dyn_cast<LoadInst>(user)) {
    auto size = layout.getTypeStoreSize(load->getType());
    if (size.isScalable() || load->getType()->isAggregateType() ||
        size.getFixedValue() > bytes - state.offset) {
     reject(names, "table_record_unknown_load");continue;
    }
    uint64_t end = state.offset + size.getFixedValue();
    if (state.offset < state.field + pointerBytes && state.field < end) {
     if (state.offset != state.field || size.getFixedValue() != pointerBytes || !load->getType()->isPointerTy())
      reject(names, "table_record_representation_read");
     else mark(load, names);
    }
   } else if (auto *gep = dyn_cast<GEPOperator>(user)) {
    unsigned bits = layout.getIndexTypeSizeInBits(gep->getType());
    APInt stride(bits, bytes), constant(bits, 0);MapVector<Value *, APInt> variables;
    bool valid = !stride.isZero() && !stride.isNegative() && stride.getZExtValue() == bytes &&
                 gep->collectOffset(layout, bits, variables, constant);
    if (valid) for (auto &variable : variables) if (!variable.second.srem(stride).isZero()) valid = false;
    if (!valid) {reject(names, "table_record_unknown_offset");continue;}
    APInt remainder = constant.srem(stride);if (remainder.isNegative()) remainder += stride;
    uint64_t shift = remainder.getZExtValue();
    uint64_t offset = shift >= bytes - state.offset ? shift - (bytes - state.offset) : state.offset + shift;
    record(user, state.type, state.field, offset, state.callbacks, names);
   } else if (isa<PHINode>(user) || isa<SelectInst>(user) || isa<BitCastOperator>(user) || isa<FreezeInst>(user)) {
    record(user, state.type, state.field, state.offset, state.callbacks, names);
   } else if (isa<ICmpInst>(user)) {
    // Only the stored table is copied. The record's own address is unchanged.
   } else if (auto *call = dyn_cast<CallBase>(user)) {
    auto *callee = callback(call->getCalledOperand(), state.callbacks);
    if (!call->isArgOperand(&use) || !callee || !callee->hasExactDefinition() ||
        call->hasOperandBundles() || call->getArgOperandNo(&use) >= callee->arg_size()) {
     reject(names, "table_record_escape");
    } else {
     // Keep the actual constant callback arguments for this call, so a
     // callback forwarding record data cannot assume another call's target.
     Bindings next(callee->arg_size());
     for (unsigned i = 0; i < next.size(); ++i) next[i] = callback(call->getArgOperand(i), state.callbacks);
     record(callee->getArg(call->getArgOperandNo(&use)), state.type, state.field, state.offset, next, names);
    }
   } else reject(names, "table_record_escape");
  }
 }
 void initializer(Constant *constant, StructType *type, uint64_t field,
                  const Names &names, std::set<Constant *> &seen) {
  if (!seen.insert(constant).second) return;
  for (auto *user : constant->users()) {
   if (auto *global = dyn_cast<GlobalVariable>(user)) {
    if (!global->isConstant() || !global->hasLocalLinkage()) reject(names, "table_initializer_escape");
    else record(global, type, field, 0, {}, names);
   } else if (auto *array = dyn_cast<ConstantArray>(user)) {
    initializer(array, type, field, names, seen);
   } else reject(names, "table_initializer_escape");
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
   if (!tables.at(name).type || typeName(record) != typeName(tables.at(name).type) ||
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
     firstField &= record && record->getNumElements() &&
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
   } else if (auto *aggregate = dyn_cast<ConstantStruct>(user)) {
    auto *type = aggregate->getType();std::set<Constant *> seen;
    if (!type->isSized() || layout.getTypeAllocSize(type).isScalable()) reject(names, "table_initializer_escape");
    else initializer(aggregate, type, layout.getStructLayout(type)->getElementOffset(use.getOperandNo()), names, seen);
   } else if (auto *array = dyn_cast<ConstantArray>(user)) {
    // llvm.used retains an address for the linker, without observing it.
    // Its initializer array is the immediate user in opaque-pointer IR.
    bool metadata=!array->use_empty();
    for(auto *owner:array->users()) {
     auto *global=dyn_cast<GlobalVariable>(owner);
     metadata&=global&&(global->getName()=="llvm.used"||global->getName()=="llvm.compiler.used");
    }
    if(!metadata)reject(names,"table_address_escape");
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
std::optional<Table> one(GlobalVariable &global, const Names &types) {
  if (global.getName()=="llvm.used" || global.getName()=="llvm.compiler.used") return {};
  // The source frontend retains pointer variables solely for declaration
  // and callable type recovery; these are not Linux dispatch bindings.
  if (global.getName().starts_with("__ebpfos_source_function_type_") ||
      global.getName().starts_with("__ebpfos_source_decl_")) return {};
  auto *record = dyn_cast<StructType>(global.getValueType());
  if (!global.hasInitializer() || !global.getValueType()->isSized() ||
      (!types.empty() && !types.count(typeName(record)))) return {};
  Table table{&global, record, layout.getTypeAllocSize(global.getValueType()).getFixedValue()*8, {}, {}, {}, {}};
  // Reuse the declared callback cells for both initializer interpretation
  // and the final bindings. An integer address without a callable field is
  // ordinary data and must retain its original caller propagation.
  SmallVector<DIGlobalVariableExpression *,2> debug;
  global.getDebugInfo(debug);
  for(auto *expression:debug) {
   auto slots=ebpfos::SourceBindings::slots(expression->getVariable()->getType());
   for(auto &slot:slots)table.shapes.push_back(std::move(slot));
  }
  std::function<void(Constant *,uint64_t)> visit = [&](Constant *value,uint64_t offset) {
   Value *address=value;
   // A C union can initialize a callback's bytes through an integer member.
   // Keep a complete pointer-width conversion, not numeric address guesses
   // or arithmetic. Source/BTF field paths still supply the callable type.
   if(auto *expression=dyn_cast<ConstantExpr>(value))
    if(expression->getOpcode()==Instruction::PtrToInt &&
       value->getType()->getIntegerBitWidth()==layout.getPointerTypeSizeInBits(expression->getOperand(0)->getType()) &&
       !ebpfos::SourceBindings::callbackPaths(table.shapes,offset,table.bits).empty())
     address=expression->getOperand(0);
   if (auto *function = dyn_cast<Function>(address->stripPointerCastsAndAliases())) {
    table.callbacks[offset] = function;table.methods.insert(function->getName().str());return;
   }
   if (auto *aggregate = dyn_cast<ConstantStruct>(value)) {
    auto *positions = layout.getStructLayout(aggregate->getType());
    for (unsigned i = 0; i < aggregate->getNumOperands(); ++i)
     visit(aggregate->getOperand(i),offset + positions->getElementOffsetInBits(i));
   } else if (auto *array = dyn_cast<ConstantArray>(value)) {
    uint64_t stride = layout.getTypeAllocSize(array->getType()->getElementType()).getFixedValue() * 8;
    for (unsigned i = 0; i < array->getNumOperands(); ++i) visit(array->getOperand(i),offset + i * stride);
   }
  };
  visit(global.getInitializer(),0);
  if (table.methods.empty()) return {};
  if (!global.isConstant()) table.barriers.insert("mutable_table");
  if (!record) table.barriers.insert("non_record_storage");
  return table;
}

 json::Value run(const Names &types,Module *native=nullptr,bool addressUses=true) {
  for (auto *record : module.getIdentifiedStructTypes())
   if (record->isSized()) records[typeName(record)].push_back(record);
 // One global's table, read from read-only state: the initializer walk and
 // its source shapes touch nothing shared. The pool below calls this per
 // global and the results merge in the module's own global order, so the
 // table list is identical to the single-threaded one.
 {
  std::vector<GlobalVariable *> all;
  for (auto &global : module.globals()) all.push_back(&global);
  std::vector<std::optional<Table>> built(all.size());
  size_t jobs = tableJobs(all.size()), count = all.size();
  ebpfos::parallel::report("tables", jobs, count);
  // DataLayout builds each struct's layout lazily into a shared map, which is not safe to
  // fill from several threads (an intermittent "Invalid size request on a scalable vector").
  // Size every global's type once here so the workers only read the cache.
  for (auto *global : all)
   if (global->getValueType()->isSized()) (void)layout.getTypeAllocSize(global->getValueType());
  size_t chunk = count ? std::max<size_t>(1,(count+jobs-1)/jobs) : 0;
  auto runOne=[&](size_t begin,size_t finish) {
   for (size_t at=begin;at<finish;++at) built[at]=one(*all[at],types);
  };
  std::vector<std::thread> pool;
  for(size_t begin=0;begin<count;begin+=chunk) {
   size_t finish=std::min(count,begin+chunk);
   if(pool.size()+1<jobs)pool.emplace_back(runOne,begin,finish);else runOne(begin,finish);
  }
  for(auto &thread:pool)thread.join();
  for(size_t at=0;at<all.size();++at)
   if(built[at]) tables.emplace(all[at]->getName().str(),std::move(*built[at]));
 }
  if(addressUses) {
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
  while (!pending.empty() || !recordPending.empty()) {
   if (!pending.empty()) {auto *value = pending.front();pending.pop_front();inspect(value, values.at(value));}
   else {auto state = recordPending.front();recordPending.pop_front();inspectRecord(state);}
  }
  }
  json::Array output;
  for (auto &entry : tables) {
   auto &table = entry.second;json::Array methods, barriers;
   for (auto &method : table.methods) methods.push_back(method);
   for (auto &barrier : table.barriers) barriers.push_back(barrier);
   // Source debug paths identify callback cells. LLVM's physical aggregate
   // indices are not C/BTF field names, particularly for arrays and unions.
   json::Array bindings,exactDefinitions;bool complete = true;
   for (auto &[offset,function] : table.callbacks) {
    if(function->hasExactDefinition())exactDefinitions.push_back(function->getName().str());
    auto paths = ebpfos::SourceBindings::callbackPaths(table.shapes,offset,table.bits);
    if (paths.empty()) complete = false;
    for (auto &path : paths)
     bindings.push_back(json::Object{{"slot",path},{"function",function->getName().str()},{"bit_offset",offset}});
   }
   json::Object row{{"exact_definitions",std::move(exactDefinitions)},{"bindings",std::move(bindings)},{"bindings_complete",complete},
    {"symbol", entry.first}, {"type", typeName(table.type)},
    {"source",module.getSourceFileName()},{"internal",table.global->hasLocalLinkage()},
    {"constant",table.global->isConstant()},{"exact_definition",table.global->hasExactDefinition()},
    {"address_space",table.global->getAddressSpace()},
    {"bits",table.bits},
    {"eligible", addressUses&&table.barriers.empty()}, {"methods", std::move(methods)}, {"barriers", std::move(barriers)}};
   if(!addressUses)row["address_uses_analyzed"]=false;
   if(native)if(auto *bound=ebpfos::native_set::nativeTableDefinition(*table.global,*native))
    if(bound->getName()!=entry.first)row["native_symbol"]=bound->getName().str();
   output.push_back(std::move(row));
  }
  return json::Object{{"format", 1}, {"tables", std::move(output)},
   {"scope", "complete supplied IR; conservative refusal of unresolved address uses; source-to-image correspondence is trusted"}};
 }
};

#ifndef EBPFOS_OPERATIONS_TABLES_LIBRARY
int main(int argc, char **argv) {
 if (argc < 2) {errs() << "usage: operations-tables IMAGE.bc [--native-ir ORIGINAL.bc] [TABLE_TYPE ...]\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module = parseIRFile(argv[1], diagnostic, context);
 if (!module) {diagnostic.print(argv[0], errs());return 2;}
 Names types;std::unique_ptr<Module> native;
 for (int i = 2; i < argc; ++i) {
  if(StringRef(argv[i])=="--native-ir") {
   if(++i==argc){errs()<<"missing native IR\n";return 2;}
   native=parseIRFile(argv[i],diagnostic,context);
   if(!native){diagnostic.print(argv[0],errs());return 2;}
  }else types.insert(argv[i]);
 }
 outs() << Tables(*module).run(types,native.get()) << '\n';
}

#endif
