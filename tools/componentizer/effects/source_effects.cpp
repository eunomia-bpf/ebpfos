// SPDX-License-Identifier: GPL-2.0-only
// Source effects for co-running native or eBPF versions. No IR rewriting.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/BasicAliasAnalysis.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/CFG.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/DebugInfo.h"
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
#include "../native_set/native_alias.h"
// The shared query header also defines lowering entry points. This reader
// calls only its non-mutating MC memory-effect and operand-binding queries.
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wunused-function"
#pragma clang diagnostic ignored "-Wmissing-field-initializers"
#include "../indirect_calls/asm_memory_effects.h"
#pragma clang diagnostic pop
#include <map>
#include <set>
#include "../idioms/source_stored_integer_bounds.h"

using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Root("function", cl::init(""));
static cl::opt<std::string> Output("output", cl::Required);
static cl::opt<bool> Inventory("inventory",cl::desc("Emit direct whole-image calls and source protocol uses as CSV"));
static cl::opt<bool> CodeData("code-data",cl::desc("Audit executable source bodies and data independently of debug metadata"));
static cl::opt<bool> RecordChoices("record-choices", cl::desc("List source-typed record pointer choices for focused effect queries"));
static cl::opt<bool> LoadedRecords("loaded-records", cl::desc("List source-typed record pointer loads for focused effect queries"));
static cl::opt<std::string> MemoryDiagnostics("memory-diagnostics", cl::desc("Write unresolved source memory accesses as diagnostic JSON"));
static cl::opt<std::string> AssemblyDiagnostics("assembly-diagnostics", cl::desc("Write source inline assembly sites as diagnostic JSON"));
static cl::opt<std::string> AddressDiagnostics("address-diagnostics", cl::desc("Write source pointer/integer conversions as diagnostic JSON"));
static cl::opt<std::string> UnionDiagnostics("union-diagnostics", cl::desc("Write source union and negative-offset accesses as diagnostic JSON"));
static cl::opt<bool> SharedState("shared-state", cl::desc("Compare shared storage effects; allow an entry return change"));
static cl::opt<bool> LinuxPrimitives("linux-primitives", cl::desc("Assume stock Linux spin_lock/unlock, RCU read-side and get_file/fput contracts"));

static std::string irType(Type *type) {
  std::string text;
  raw_string_ostream out(text);
  type->print(out);
  return text;
}

// Metadata retention can renumber anonymous LLVM records. Audit their
// physical layouts and constant values, rather than those printed labels.
static std::string codeType(Type *type) {
  if (auto *record=dyn_cast<StructType>(type)) {
    if (record->isOpaque()) return "opaque:"+record->getName().str();
    std::string result=record->isPacked() ? "packed{" : "struct{";
    for (auto *element:record->elements()) result+=codeType(element)+";";
    return result+"}";
  }
  if (auto *array=dyn_cast<ArrayType>(type)) return "array:"+std::to_string(array->getNumElements())+":"+codeType(array->getElementType());
  if (auto *vector=dyn_cast<VectorType>(type)) return "vector:"+std::to_string(vector->getElementCount().getKnownMinValue())+
      (vector->getElementCount().isScalable() ? ":scalable:" : ":fixed:")+codeType(vector->getElementType());
  if (auto *function=dyn_cast<FunctionType>(type)) {
    std::string result=codeType(function->getReturnType())+"(";
    for (auto *parameter:function->params()) result+=codeType(parameter)+";";
    return result+(function->isVarArg() ? "...)" : ")");
  }
  return irType(type);
}

static std::string codeConstant(const Constant *value) {
  if (auto *global=dyn_cast<GlobalValue>(value)) return "symbol:"+std::to_string(global->getName().size())+":"+global->getName().str();
  std::string result=codeType(value->getType())+":";
  if (auto *address=dyn_cast<BlockAddress>(value)) {
    unsigned index=0;for (auto &block:*address->getFunction()) { if (&block==address->getBasicBlock()) break;++index; }
    return result+"block:"+address->getFunction()->getName().str()+":"+std::to_string(index);
  }
  if (auto *expression=dyn_cast<ConstantExpr>(value)) {
    result+="expression:"+std::to_string(expression->getOpcode())+":"+std::to_string(expression->getRawSubclassOptionalData());
    if (auto *gep=dyn_cast<GEPOperator>(expression)) result+=":"+codeType(gep->getSourceElementType());
    if (expression->isCompare()) result+=":predicate="+std::to_string(expression->getPredicate());
  } else if (isa<ConstantAggregate>(value)) result+="aggregate";
  else { std::string text;raw_string_ostream stream(text);value->printAsOperand(stream,false);return result+text; }
  result+="(";
  for (auto &operand:value->operands()) {
    auto text=codeConstant(cast<Constant>(operand.get()));result+=std::to_string(text.size())+":"+text;
  }
  return result+")";
}

static json::Array codeAttributes(AttributeSet attributes) {
  json::Array result;
  for (auto attribute:attributes)
    result.push_back(attribute.isTypeAttribute() ?
        std::to_string(attribute.getKindAsEnum())+":"+codeType(attribute.getValueAsType()) : attribute.getAsString());
  return result;
}

// Enum constants are source layout identity, not memory operations or
// inferred value bounds. Preserve names, representation and signedness;
// declaration order does not change the represented values.
static std::string enumerationType(const DICompositeType &type) {
  std::vector<std::string> constants;
  for (auto *element:type.getElements()) {
    auto *enumerator=dyn_cast<DIEnumerator>(element);
    if (!enumerator) return ";unresolved-layout-element";
    SmallString<40> value;
    enumerator->getValue().toString(value,10,!enumerator->isUnsigned());
    constants.push_back(";enumerator("+std::to_string(enumerator->getName().size())+":"+
        enumerator->getName().str()+":bits="+std::to_string(enumerator->getValue().getBitWidth())+
        (enumerator->isUnsigned() ? ":unsigned:" : ":signed:")+value.str().str()+")");
  }
  llvm::sort(constants);
  std::string result;
  for (auto &constant:constants) result+=constant;
  return result;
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
    if (composite->getTag()==dwarf::DW_TAG_enumeration_type) key+=enumerationType(*composite);
    else for (DINode *element : composite->getElements()) {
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


// Pointer fields describe an address, not every reachable object's layout.
// Shared mode separately records any source pointee layout actually accessed.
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
      // declarations. A memory access must separately resolve its source layout.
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
    if (composite->getTag()==dwarf::DW_TAG_enumeration_type) key+=enumerationType(*composite);
    else for (DINode *element : composite->getElements()) {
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

static bool touchesPointerStorage(DIType *type, uint64_t offset, uint64_t bits,
                                  SmallPtrSetImpl<DIType *> &active) {
  type=storageType(type);
  if (!type || !bits || offset>=type->getSizeInBits() || !active.insert(type).second) return false;
  bits=std::min(bits,type->getSizeInBits()-offset);
  bool result=type->getTag()==dwarf::DW_TAG_pointer_type;
  if (auto *record=dyn_cast<DICompositeType>(type)) {
    if (record->getTag()==dwarf::DW_TAG_array_type) {
      auto *element=storageType(record->getBaseType());
      uint64_t size=element ? element->getSizeInBits() : 0;
      while (size && bits && !result) {
        uint64_t part=std::min(bits,size-offset%size);
        result=touchesPointerStorage(element,offset%size,part,active);offset+=part;bits-=part;
      }
    } else for (auto *node:record->getElements()) {
      auto *member=dyn_cast<DIDerivedType>(node);
      if (!member || member->getTag()!=dwarf::DW_TAG_member) continue;
      auto *field=storageType(member->getBaseType());
      uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
      if (!size && field) size=field->getSizeInBits();
      if (start>type->getSizeInBits() || size>type->getSizeInBits()-start) {result=true;break;}
      uint64_t begin=std::max(offset,start),end=std::min(offset+bits,start+size);
      if (begin<end) result|=touchesPointerStorage(field,begin-start,end-begin,active);
    }
  }
  active.erase(type);return result;
}

struct Reader {
  Module &module;
  std::set<std::string> errors;
  std::map<std::string, json::Object> definitions;
  std::set<Function *> scanning, finished;
  DenseMap<const BasicBlock *, unsigned> blocks;
  DenseMap<const Instruction *, unsigned> positions;
  DenseMap<const LoadInst *, unsigned> reads;
  SmallPtrSet<const Value *, 32> resolving;
  std::map<std::string, std::string> loadedStorage;
  std::map<std::string, std::string> chosenStorage;
  std::map<std::string, std::string> declaredStorage;
  std::map<std::string, json::Object> globalStorage;
  std::map<std::string, json::Object> overlappingStorage;
  std::map<std::string, json::Object> functionAddresses;
  std::map<std::string, json::Object> qualifiedStorage;
  std::map<DIType *, json::Object> qualifierTypes;
  SmallPtrSet<DIType *,32> inspectedQualifierTypes;
  std::set<std::pair<std::string,DIType *>> qualifierQueries;
  std::map<std::string,bool> qualifierPresence;
  SmallPtrSet<DIType *,32> flexibleArrays;
  SmallPtrSet<const Value *,32> flexibleValues;
  std::map<std::string,json::Object> flexibleDeclarations;
  SmallPtrSet<const Value *,32> scalarByteValues;
  std::map<std::string,json::Object> scalarByteViews;
  std::set<Function *> addressedFunctions;
  SmallPtrSet<const StoreInst *, 32> overlappingWrites;
  json::Array missingMemory;
  json::Array unionSites;
  json::Array assemblySites;
  json::Array addressSites;
  std::set<std::pair<const Function *, const Value *>> seenAddresses;
  const Instruction *memorySite = nullptr;
  SmallPtrSet<const Value *, 32> invalidSourceAddresses;
  SmallPtrSet<const Value *, 32> resolvingPointerCells;
  std::map<std::pair<std::string, unsigned>, std::optional<ebpfos::AssemblyMemoryEffects>> assemblyCache;

  explicit Reader(Module &m) : module(m) {}

  void unresolvedMemory(const Value *pointer, const Value *base, uint64_t bytes) {
    unknown("unresolved_shared_memory_base");
    if (MemoryDiagnostics.empty()) return;
    std::string address, origin, operation;
    raw_string_ostream a(address), b(origin), c(operation);
    pointer->printAsOperand(a, true);base->printAsOperand(b, true);
    if (memorySite) memorySite->print(c);
    auto *instruction = dyn_cast<Instruction>(base);
    const Value *erased = nullptr;
    SmallPtrSet<const Value *, 32> seen;
    // Diagnostic traversal is structural only; it must not add type bindings
    // or change unresolved obligations while explaining an address.
    erasedAddress(pointer, seen, &erased, false);
    std::string cast, inputKind;
    if (erased) {
      raw_string_ostream out(cast);erased->print(out);
      auto *op = dyn_cast<Operator>(erased);
      const Value *input = op ? op->getOperand(0) : nullptr;
      auto *call = dyn_cast_or_null<CallBase>(input);
      auto *operation = dyn_cast_or_null<Instruction>(input);
      inputKind = call && call->isInlineAsm() ? "inline_assembly" :
          operation ? operation->getOpcodeName() : isa_and_nonnull<ConstantInt>(input) ? "integer_constant" :
          isa_and_nonnull<Argument>(input) ? "integer_argument" : "other";
    }
    missingMemory.push_back(json::Object{{"function", memorySite ? memorySite->getFunction()->getName() : ""},
        {"instruction", operation}, {"pointer", address}, {"base", origin},
        {"base_kind", instruction ? instruction->getOpcodeName() : "other"}, {"bytes", bytes},
        {"erased_origin",cast},{"erased_input_kind",inputKind}});
  }

  // Constant data can supply a written value through a load or callee. Its
  // name and source layout alone do not bind that value. Retain its complete
  // initializer and all referenced globals, including cycles. Mutable global
  // initializers are not current state and supply no field invariant.
  void bindGlobal(const GlobalVariable &root) {
    SmallVector<const GlobalVariable *, 16> pending{&root};
    while (!pending.empty()) {
      const auto *global = pending.pop_back_val();
      auto name = global->getName().str();
      if (globalStorage.count(name)) continue;
      json::Object binding{{"type", irType(global->getValueType())},
          {"constant", global->isConstant()}, {"address_space", global->getAddressSpace()},
          {"alignment", global->getAlign().valueOrOne().value()}};
      SmallVector<DIGlobalVariableExpression *, 1> debug;
      global->getDebugInfo(debug);
      if (debug.size() != 1) unknown("global_without_unique_source_type");
      else if (debug[0]->getExpression()->getNumElements()) unknown("partial_global_source_binding");
      else {
        SmallPtrSet<DIType *, 16> active;
        auto source = layout(debug[0]->getVariable()->getType(), active);
        if (StringRef(source).contains("unresolved")) unknown("incomplete_global_source_layout");
        binding["source"] = std::move(source);
        if (auto *annotations=debug[0]->getVariable()->getRawAnnotations()) {
          SmallVector<const Metadata *,8> active;
          binding["source_annotations"]=primitiveMetadata(annotations,active);
        }
      }
      if (global->isThreadLocal()) unknown("thread_local_storage");
      SmallVector<const Constant *, 16> operands;
      if (global->isConstant() && global->hasInitializer()) {
        std::string text;raw_string_ostream out(text);
        global->getInitializer()->printAsOperand(out, true);
        binding["initializer"] = text;
        operands.push_back(global->getInitializer());
      }
      globalStorage[name] = std::move(binding);
      SmallPtrSet<const Constant *, 32> seen;
      while (!operands.empty()) {
        const auto *operand = operands.pop_back_val();
        if (!seen.insert(operand).second) continue;
        if (auto *referenced = dyn_cast<GlobalVariable>(operand)) pending.push_back(referenced);
        else if (isa<GlobalAlias>(operand) || isa<GlobalIFunc>(operand)) unknown("unresolved_global_alias");
        else if (auto *target = dyn_cast<Function>(operand)) functionAddress(*target);
        else if (isa<BlockAddress>(operand)) unknown("block_address");
        else if (isa<UndefValue>(operand) || isa<PoisonValue>(operand)) unknown("undefined_global_initializer");
        else for (const auto &child : operand->operands())
          if (auto *constant = dyn_cast<Constant>(child.get())) operands.push_back(constant);
      }
    }
  }

  std::string layout(DIType *type, SmallPtrSetImpl<DIType *> &active) {
    return SharedState ? sharedType(type, active) : sourceType(type, active);
  }

  std::string storageLayout(DIType *type) {
    SmallPtrSet<DIType *, 16> types;
    auto description = sharedType(type, types);
    auto *cell = dyn_cast_or_null<DIDerivedType>(storageType(type));
    // A pointer cell has its own complete layout even when its target is
    // forward-declared. Keep all previously known target layouts; fall back
    // to the nominal target only when it has no complete source description.
    if (StringRef(description).contains("unresolved") && cell &&
        cell->getTag() == dwarf::DW_TAG_pointer_type &&
        !cell->getDWARFAddressSpace().value_or(0) && cell->getAnnotations().empty()) {
      types.clear();description = sharedType(type, types, false);
    }
    return description;
  }

  bool bindSourceStorage(const Value *pointer, DIType *type) {
    auto *storage = storageType(type);
    if (!storage || !storage->getSizeInBits() || storage->isForwardDecl()) return false;
    auto description = storageLayout(type);
    if (StringRef(description).contains("unresolved")) return false;
    std::string function = memorySite->getFunction()->getName() == Root ? "$entry" : memorySite->getFunction()->getName().str();
    auto inserted = declaredStorage.emplace(function+":"+value(pointer), description);
    if (!inserted.second && inserted.first->second != description) unknown("ambiguous_source_pointer_layout");
    retainQualifiers(function+":"+value(pointer)+":storage",type);
    return true;
  }

  // Retain storage type flags and annotations as well as all union members.
  // Pointer targets are nominal here; their fields require a separate access.
  void overlapTypes(DIType *type, const std::string &path, json::Array &details,
                    SmallPtrSetImpl<DIType *> &active, bool nominal = false, bool followPointers = false) {
    if (!type) return;
    json::Object part{{"path",path},{"tag",unsigned(type->getTag())},{"name",type->getName()},
        {"bits",type->getSizeInBits()},{"alignment",type->getAlignInBits()},
        {"offset",type->getOffsetInBits()},{"flags",unsigned(type->getFlags())}};
    if (!active.insert(type).second) { part["recursive"] = true;details.push_back(std::move(part));return; }
    const Metadata *annotations = nullptr;
    if (auto *derived = dyn_cast<DIDerivedType>(type)) {
      annotations = derived->getRawAnnotations();
      part["address_space"] = derived->getDWARFAddressSpace().value_or(0);
    } else if (auto *record = dyn_cast<DICompositeType>(type)) annotations = record->getRawAnnotations();
    if (annotations) {
      SmallVector<const Metadata *, 8> metadata;
      part["annotations"] = primitiveMetadata(annotations, metadata);
    }
    details.push_back(std::move(part));
    if (auto *derived = dyn_cast<DIDerivedType>(type)) {
      bool pointer = derived->getTag() == dwarf::DW_TAG_pointer_type;
      overlapTypes(derived->getBaseType(),path+"/base",details,active,nominal || (pointer && !followPointers),followPointers);
    } else if (!nominal) if (auto *record = dyn_cast<DICompositeType>(type)) {
      unsigned index = 0;
      for (auto *element : record->getElements()) {
        if (auto *member = dyn_cast<DIType>(element))
          overlapTypes(member,path+"/"+std::to_string(index),details,active,false,followPointers);
        ++index;
      }
      if (record->getTag() == dwarf::DW_TAG_array_type)
        overlapTypes(record->getBaseType(),path+"/element",details,active,false,followPointers);
    }
    active.erase(type);
  }

  // A source tag describes the pointer's domain/protocol, not its lifetime.
  // Keep every tag and surrounding declaration in the comparison, including
  // tags on unused fields of an accessed source object. No tag grants an
  // index, non-NULL, RCU read-side or ordinary-pointer fact to the compiler.
  void retainQualifiers(const std::string &key, DIType *type) {
    if (!qualifierQueries.emplace(key,type).second) return;
    if (inspectedQualifierTypes.insert(type).second) {
      json::Array details;SmallPtrSet<DIType *,16> active;
      overlapTypes(type,"",details,active,false,!SharedState);
      bool tagged = false;
      for (const auto &part : details) tagged |= part.getAsObject()->get("annotations") != nullptr;
      if (tagged) qualifierTypes[type] = json::Object{{"source",storageLayout(type)},{"details",std::move(details)}};
    }
    auto description = qualifierTypes.find(type);
    bool present = description != qualifierTypes.end();
    auto previousPresence = qualifierPresence.emplace(key,present);
    if (!previousPresence.second && previousPresence.first->second != present)
      unknown("ambiguous_source_pointer_qualifiers");
    if (description == qualifierTypes.end()) {
      if (qualifiedStorage.count(key)) unknown("ambiguous_source_pointer_qualifiers");
      return;
    }
    json::Object binding(description->second);
    auto prior = qualifiedStorage.find(key);
    if (prior != qualifiedStorage.end() && json::Value(json::Object(prior->second)) != json::Value(json::Object(binding)))
      unknown("ambiguous_source_pointer_qualifiers");
    qualifiedStorage[key] = std::move(binding);
  }

  DIType *sourcePointee(const Value *address, DIType *type) {
    auto *pointer = dyn_cast_or_null<DIDerivedType>(storageType(type));
    if (!pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type ||
        pointer->getDWARFAddressSpace().value_or(0)) return nullptr;
    auto *annotations = dyn_cast_or_null<MDNode>(pointer->getRawAnnotations());
    if (pointer->getRawAnnotations() && !annotations) {
      unknown("unsupported_source_pointer_qualifier");return nullptr;
    }
    if (annotations) for (const auto &annotation : annotations->operands()) {
      auto *node = dyn_cast_or_null<MDTuple>(annotation.get());
      auto *kind = node && node->getNumOperands()==2 ? dyn_cast_or_null<MDString>(node->getOperand(0)) : nullptr;
      auto *name = kind ? dyn_cast_or_null<MDString>(node->getOperand(1)) : nullptr;
      if (!kind || kind->getString() != "btf_type_tag" || !name || name->getString().empty()) {
        unknown("unsupported_source_pointer_qualifier");return nullptr;
      }
    }
    std::string function = memorySite->getFunction()->getName()==Root ? "$entry" : memorySite->getFunction()->getName().str();
    retainQualifiers(function+":"+value(address)+":pointee",type);
    return pointer->getBaseType();
  }

  bool bindOverlappingStorage(const Value *base, DIType *type, int64_t offset, uint64_t bytes) {
    auto *storage = storageType(type);
    if (!storage || offset < 0 || !bytes || uint64_t(offset) > storage->getSizeInBits()/8 ||
        bytes > storage->getSizeInBits()/8-uint64_t(offset)) return false;
    SmallPtrSet<DIType *, 16> active;
    auto description = sharedType(type,active);
    if (StringRef(description).contains("unresolved")) return false;
    json::Array details;active.clear();overlapTypes(type,"",details,active);
    std::string function = memorySite->getFunction()->getName() == Root ? "$entry" : memorySite->getFunction()->getName().str();
    std::string key = function+":"+value(base)+":"+std::to_string(offset)+":"+std::to_string(bytes);
    json::Object record{{"source",description},{"details",std::move(details)},
        {"offset",offset},{"bytes",bytes},{"active_member","unproved"}};
    auto found = overlappingStorage.find(key);
    if (found != overlappingStorage.end() && json::Value(json::Object(found->second)) != json::Value(json::Object(record))) {
      unknown("ambiguous_overlapping_source_storage");return false;
    }
    overlappingStorage[key] = std::move(record);
    if (auto *store = dyn_cast<StoreInst>(memorySite)) overlappingWrites.insert(store);
    return true;
  }

  // A complete dbg.value binds a C pointer declaration to this exact SSA
  // value. Retain the accessed source layout, never a live-pointer or index
  // fact. Expressions/fragments and conflicting non-void declarations do not
  // identify one source object. Opaque aliases supply no competing layout.
  DIType *declaredPointer(const Value *value) {
    if (!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace()) return nullptr;
    SmallVector<DbgValueInst *, 8> bindings;
    findDbgValues(bindings, const_cast<Value *>(value));
    DIType *result = nullptr;
    std::string description;
    for (auto *binding : bindings) {
      if (memorySite && binding->getFunction() != memorySite->getFunction()) continue;
      auto *pointer = dyn_cast_or_null<DIDerivedType>(storageType(binding->getVariable()->getType()));
      if (!pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type) continue;
      if (binding->hasArgList() || binding->getNumVariableLocationOps() != 1 ||
          binding->getVariableLocationOp(0) != value || binding->getExpression()->getNumElements() ||
          pointer->getDWARFAddressSpace().value_or(0) || !pointer->getAnnotations().empty()) return nullptr;
      DIType *pointee = pointer->getBaseType();
      auto *storage = storageType(pointee);
      if (!storage || !storage->getSizeInBits() || storage->isForwardDecl()) continue;
      if (auto *record = dyn_cast<DICompositeType>(storage); record && !record->getAnnotations().empty()) return nullptr;
      SmallPtrSet<DIType *, 16> active;
      auto candidate = sharedType(pointee, active);
      if (StringRef(candidate).contains("unresolved")) return nullptr;
      if (!result) { result = pointee;description = std::move(candidate); }
      else if (candidate != description) return nullptr;
    }
    return result;
  }

  bool arrayShape(DICompositeType &array, SmallVectorImpl<uint64_t> &dimensions) {
    auto *element = storageType(array.getBaseType());
    uint64_t size = element ? element->getSizeInBits() : 0;
    if (!size || !array.getSizeInBits() || array.getSizeInBits() % size ||
        array.getElements().empty() || !array.getAnnotations().empty() ||
        array.getRawDataLocation() || array.getRawAssociated() || array.getRawAllocated() || array.getRawRank()) return false;
    uint64_t count = 1, limit = array.getSizeInBits() / size;
    for (auto *dimension : array.getElements()) {
      auto *range = dyn_cast<DISubrange>(dimension);
      auto *length = range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
      auto lower = range ? range->getLowerBound() : DISubrange::BoundType();
      auto *start = lower.dyn_cast<ConstantInt *>();
      if (!length || length->isNegative() || length->isZero() || length->getValue().getActiveBits() > 64 ||
          (lower && (!start || !start->isZero())) || range->getStride() || range->getRawUpperBound() ||
          length->getZExtValue() > limit / count) return false;
      dimensions.push_back(length->getZExtValue());count *= length->getZExtValue();
    }
    return count == limit;
  }

  DIType *sourceMember(DIType *type, uint64_t offset, uint64_t width) {
    auto *record = dyn_cast_or_null<DICompositeType>(storageType(type));
    if (!record || record->getTag() != dwarf::DW_TAG_structure_type || !record->getAnnotations().empty()) return nullptr;
    DIType *result = nullptr;
    unsigned overlaps = 0;
    if (offset > record->getSizeInBits() || width > record->getSizeInBits()-offset) return nullptr;
    for (auto *element : record->getElements()) {
      auto *member = dyn_cast<DIDerivedType>(element);
      if (!member || member->getTag() != dwarf::DW_TAG_member) continue;
      auto *storage = storageType(member->getBaseType());
      uint64_t start = member->getOffsetInBits(), size = member->getSizeInBits();
      if (!size && storage) size = storage->getSizeInBits();
      if (start > record->getSizeInBits() || size > record->getSizeInBits()-start) return nullptr;
      if (!width && start==offset && flexibleMember(*record,*member)) {
        ++overlaps;result=member->getBaseType();continue;
      }
      if (start >= offset+width || start+size <= offset) continue;
      ++overlaps;
      if (start == offset && size == width && !member->isBitField() && member->getAnnotations().empty())
        result = member->getBaseType();
    }
    return overlaps == 1 ? result : nullptr;
  }

  // A trailing, source-declared C flexible/GNU zero-length array identifies
  // its elements without supplying an allocation extent or an index bound.
  // Unknown globals, interior zero-length arrays and variable bounds do not.
  bool flexibleMember(DICompositeType &owner, DIDerivedType &member) {
    auto *array=dyn_cast_or_null<DICompositeType>(storageType(member.getBaseType()));
    if (owner.getTag()!=dwarf::DW_TAG_structure_type || !owner.getSizeInBits() ||
        owner.getElements().empty() || owner.getElements()[owner.getElements().size()-1]!=&member ||
        member.getName().empty() || member.getSizeInBits() || member.isBitField() ||
        !member.getAnnotations().empty() || !array || array->getTag()!=dwarf::DW_TAG_array_type ||
        array->getSizeInBits() || array->getElements().size()!=1 || !array->getAnnotations().empty() ||
        array->getRawDataLocation() || array->getRawAssociated() || array->getRawAllocated() || array->getRawRank()) return false;
    auto *range=dyn_cast<DISubrange>(array->getElements()[0]);
    auto *count=range ? range->getCount().dyn_cast<ConstantInt *>() : nullptr;
    auto lower=range ? range->getLowerBound() : DISubrange::BoundType();
    auto *start=lower.dyn_cast<ConstantInt *>();
    auto *element=storageType(array->getBaseType());
    if (!count || (!count->isZero() && !count->isMinusOne()) ||
        (lower && (!start || !start->isZero())) || range->getStride() || range->getRawUpperBound() ||
        !element || !element->getSizeInBits() || element->isForwardDecl()) return false;
    for (auto *node:owner.getElements()) {
      if (node==&member) break;
      auto *prior=dyn_cast<DIDerivedType>(node);
      auto *storage=prior ? storageType(prior->getBaseType()) : nullptr;
      uint64_t bits=prior ? prior->getSizeInBits() : 0;
      if (!bits && storage) bits=storage->getSizeInBits();
      if (!prior || prior->getTag()!=dwarf::DW_TAG_member || prior->getOffsetInBits()>member.getOffsetInBits() ||
          bits>member.getOffsetInBits()-prior->getOffsetInBits()) return false;
    }
    flexibleArrays.insert(array);
    auto source=storageLayout(&owner);
    json::Array details;SmallPtrSet<DIType *,16> active;overlapTypes(&owner,"",details,active);
    std::string scope=memorySite->getFunction()->getName()==Root ? "$entry" : memorySite->getFunction()->getName().str();
    auto key=scope+":"+source+":"+member.getName().str()+":"+std::to_string(member.getOffsetInBits());
    json::Object declaration{{"owner",source},{"member",member.getName()},
        {"offset_bits",member.getOffsetInBits()},{"array",storageLayout(member.getBaseType())},
        {"element",storageLayout(array->getBaseType())},{"element_bits",element->getSizeInBits()},
        {"extent_proved",false},{"details",std::move(details)}};
    auto prior=flexibleDeclarations.find(key);
    if (prior!=flexibleDeclarations.end() && json::Value(json::Object(prior->second))!=json::Value(json::Object(declaration)))
      unknown("ambiguous_flexible_array_declaration");
    flexibleDeclarations[key]=std::move(declaration);
    return true;
  }

  bool hasFlexibleIndex(const Value *pointer) {
    while (auto *gep=dyn_cast<GEPOperator>(pointer)) {
      Type *type=gep->getSourceElementType();bool first=true;
      for (auto &index:gep->indices()) {
        if (first) {first=false;continue;}
        if (auto *array=dyn_cast<ArrayType>(type)) {
          if (!array->getNumElements()) return true;
          type=array->getElementType();
        } else if (auto *record=dyn_cast<StructType>(type)) {
          auto *number=dyn_cast<ConstantInt>(index);
          if (!number || number->getValue().getActiveBits()>32 || number->getZExtValue()>=record->getNumElements()) return false;
          type=record->getElementType(number->getZExtValue());
        } else break;
      }
      pointer=gep->getPointerOperand();
    }
    return false;
  }

  // A declaration cannot supply storage for an integer-derived address,
  // including one forwarded through pointer choices or a direct helper.
  // A whole source pointer cell loaded as an integer is still that cell;
  // recover its declared pointee, never a live object or a numeric bound.
  DIType *integerPointerCell(const Operator &conversion) {
    const auto &data = module.getDataLayout();
    if (conversion.getOpcode() != Instruction::IntToPtr || !conversion.getType()->isPointerTy() ||
        conversion.getType()->getPointerAddressSpace() || data.isNonIntegralPointerType(conversion.getType()) ||
        !conversion.getOperand(0)->getType()->isIntegerTy(data.getPointerSizeInBits(0)) ||
        !resolvingPointerCells.insert(&conversion).second) return nullptr;
    const Value *address = nullptr;
    if (auto *load = dyn_cast<LoadInst>(conversion.getOperand(0))) {
      if (!load->getPointerAddressSpace()) address = load->getPointerOperand();
    } else if (auto *call = dyn_cast<CallBase>(conversion.getOperand(0)); call && call->isInlineAsm()) {
      auto &assembly = *const_cast<CallBase *>(call);
      auto *effects = decodedAssembly(assembly);
      if (effects && effects->pointerRead && !effects->writes && !effects->unknownWrites &&
          effects->pointerRead->access.bytes * 8 == data.getPointerSizeInBits(0))
        address = ebpfos::assemblyPointerReadAddress(assembly, *effects);
    }
    DIType *result = nullptr;
    if (address) {
      // Queries across a helper's return path use that helper's declarations,
      // rather than binding its argument ordinals in the caller's scope.
      const Instruction *saved = memorySite;
      if (auto *site = dyn_cast<Instruction>(&conversion)) memorySite = site;
      SmallPtrSet<const Value *, 32> active;
      auto *cell = sourceAddress(address, active);
      auto *pointer = dyn_cast_or_null<DIDerivedType>(storageType(cell));
      if (pointer && pointer->getTag() == dwarf::DW_TAG_pointer_type &&
          pointer->getSizeInBits() == data.getPointerSizeInBits(0) &&
          !pointer->getDWARFAddressSpace().value_or(0) && pointer->getAnnotations().empty())
        result = pointer->getBaseType();
      memorySite = saved;
    }
    resolvingPointerCells.erase(&conversion);
    return result;
  }

  bool erasedAddress(const Value *pointer, SmallPtrSetImpl<const Value *> &seen,
                     const Value **origin = nullptr, bool resolveCells = true) {
    if (!seen.insert(pointer).second) return false;
    if (auto *op = dyn_cast<Operator>(pointer)) {
      if (op->getOpcode() == Instruction::IntToPtr || op->getOpcode() == Instruction::AddrSpaceCast) {
        if (resolveCells && op->getOpcode() == Instruction::IntToPtr && integerPointerCell(*op)) return false;
        if (origin) *origin=pointer;return true;
      }
      if (op->getOpcode() == Instruction::BitCast) return erasedAddress(op->getOperand(0), seen, origin, resolveCells);
    }
    if (auto *gep = dyn_cast<GEPOperator>(pointer)) return erasedAddress(gep->getPointerOperand(), seen, origin, resolveCells);
    if (auto *merge = dyn_cast<PHINode>(pointer)) {
      for (const Value *arm : merge->incoming_values()) if (erasedAddress(arm, seen, origin, resolveCells)) return true;
    } else if (auto *choice = dyn_cast<SelectInst>(pointer))
      return erasedAddress(choice->getTrueValue(), seen, origin, resolveCells) || erasedAddress(choice->getFalseValue(), seen, origin, resolveCells);
    else if (auto *call = dyn_cast<CallBase>(pointer)) {
      // Without a return-dependency proof, conservatively retain any erased
      // pointer argument as well as conversions in the helper's return path.
      for (const Value *argument : call->args())
        if (argument->getType()->isPointerTy() && erasedAddress(argument, seen, origin, resolveCells)) return true;
      if (auto *target = call->getCalledFunction(); target && !target->isDeclaration())
        for (const auto &block : *target)
          if (auto *exit = dyn_cast<ReturnInst>(block.getTerminator()); exit && exit->getReturnValue())
            if (erasedAddress(exit->getReturnValue(), seen, origin, resolveCells)) return true;
    }
    return false;
  }

  // Recover a declaration path through source arrays/records, loads and
  // direct call results. Indices remain symbolic in value(); no index range,
  // pointer lifetime or termination fact follows from a source element type.
  DIType *sourceAddress(const Value *pointer, SmallPtrSetImpl<const Value *> &active) {
    if (!pointer->getType()->isPointerTy() || pointer->getType()->getPointerAddressSpace() ||
        !active.insert(pointer).second) return nullptr;
    SmallPtrSet<const Value *, 32> addressPath;
    if (erasedAddress(pointer, addressPath)) {
      invalidSourceAddresses.insert(pointer);active.erase(pointer);return nullptr;
    }
    DIType *result = nullptr;
    bool mayDeclare = true;
    auto pointee = [&](DIType *type) { return sourcePointee(pointer,type); };
    if (auto *argument = dyn_cast<Argument>(pointer)) {
      auto *debug = argument->getParent()->getSubprogram();
      if (debug && debug->getType() && debug->getType()->getTypeArray().size() > argument->getArgNo()+1)
        result = pointee(debug->getType()->getTypeArray()[argument->getArgNo()+1]);
    } else if (auto *global = dyn_cast<GlobalVariable>(pointer)) {
      SmallVector<DIGlobalVariableExpression *, 1> debug;global->getDebugInfo(debug);
      if (debug.size() == 1 && !debug[0]->getExpression()->getNumElements()) result = debug[0]->getVariable()->getType();
    } else if (auto *allocation = dyn_cast<AllocaInst>(pointer)) result = localStorage(*allocation);
    else if (auto *load = dyn_cast<LoadInst>(pointer)) {
      if (!load->getPointerAddressSpace()) {
        auto *cell = sourceAddress(load->getPointerOperand(), active);
        auto *storage = storageType(cell);
        if (storage && storage->getSizeInBits() == module.getDataLayout().getTypeStoreSizeInBits(load->getType()).getFixedValue())
          result = pointee(cell);
        if ((storage && storage->getTag() != dwarf::DW_TAG_pointer_type) ||
            invalidSourceAddresses.count(load->getPointerOperand())) mayDeclare = false;
      }
    } else if (auto *call = dyn_cast<CallBase>(pointer)) {
      if (auto *target = call->getCalledFunction()) if (auto *debug = target->getSubprogram())
        if (debug->getType() && debug->getType()->getTypeArray().size()) result = pointee(debug->getType()->getTypeArray()[0]);
    } else if (auto *op = dyn_cast<Operator>(pointer); op && op->getOpcode() == Instruction::IntToPtr) {
      result = integerPointerCell(*op);
      if (!result) mayDeclare = false;
    } else if (isa<GEPOperator>(pointer)) {
      // Clang can split a multidimensional subscript across several GEPs.
      // Carry the existing source dimensions through the complete chain;
      // a partial array view is not a new C declaration or an inferred bound.
      SmallVector<const GEPOperator *, 8> path;
      const auto *last = cast<GEPOperator>(pointer);
      path.push_back(last);
      const Value *root = last->getPointerOperand();
      DIType *current = sourceAddress(root, active);
      // Stop at the nearest complete source view, including a genuine local
      // declaration for a flexible-array element. Flatten only missing views.
      while (!current) {
        const auto *part = dyn_cast<GEPOperator>(root);
        if (!part) break;
        path.push_back(part);root = part->getPointerOperand();
        current = sourceAddress(root, active);
      }
      unsigned dimension = 0;
      bool flexible=flexibleValues.count(root);
      bool scalarBytes=scalarByteValues.count(root);
      bool valid = true;
      for (const auto *part : reverse(path)) {
        Type *physical = part->getSourceElementType();
        bool first = true;
        for (auto &index : part->indices()) {
          auto *storage = storageType(current);
          uint64_t bits = storage ? storage->getSizeInBits() : 0;
          if (dimension) {
            auto *source = dyn_cast_or_null<DICompositeType>(storage);
            SmallVector<uint64_t, 4> dimensions;
            if (!source || source->getTag() != dwarf::DW_TAG_array_type || !arrayShape(*source, dimensions) ||
                dimension >= dimensions.size()) { valid = false;break; }
            for (unsigned n = 0; n < dimension; ++n) bits /= dimensions[n];
          }
          // C byte offsets into a declared integer retain that integer's
          // storage type. The exact byte address stays in value(); this is
          // neither an element identity nor an allocation/index bound.
          // Aggregates, pointer cells and float representations need other
          // source views and cannot obtain one from this byte stride.
          auto *scalar=dyn_cast_or_null<DIBasicType>(storage);
          bool integer=scalar && (scalar->getEncoding()==dwarf::DW_ATE_signed ||
              scalar->getEncoding()==dwarf::DW_ATE_unsigned);
          if (first && !dimension && part->getNumIndices()==1 && physical->isIntegerTy(8) &&
              integer && bits>8 && bits%8==0) {
            auto *constant=dyn_cast<ConstantInt>(index);
            if (constant && constant->isNegative()) {valid=false;break;}
            scalarBytes=true;first=false;continue;
          }
          if (!storage || !physical->isSized() || module.getDataLayout().getTypeAllocSizeInBits(physical).isScalable() ||
              bits != module.getDataLayout().getTypeAllocSizeInBits(physical).getFixedValue()) {
            valid = false;break;
          }
          if (first) { first = false;continue; }
          if (auto *record = dyn_cast<StructType>(physical)) {
            auto *field = dyn_cast<ConstantInt>(index);
            if (!field || field->getValue().getActiveBits() > 32 || field->getZExtValue() >= record->getNumElements()) { valid = false;break; }
            unsigned number = unsigned(field->getZExtValue());
            auto *element = record->getElementType(number);
            if (!element->isSized() || module.getDataLayout().getTypeAllocSizeInBits(element).isScalable()) { valid = false;break; }
            current = sourceMember(current, module.getDataLayout().getStructLayout(record)->getElementOffsetInBits(number),
                module.getDataLayout().getTypeAllocSizeInBits(element).getFixedValue());
            flexible |= flexibleArrays.count(storageType(current));
            physical = element;
          } else if (auto *array = dyn_cast<ArrayType>(physical)) {
            auto *source = dyn_cast<DICompositeType>(storage);
            if (source && !array->getNumElements() && flexibleArrays.count(source) && !dimension) {
              auto *element=storageType(source->getBaseType());
              if (!element || !array->getElementType()->isSized() ||
                  module.getDataLayout().getTypeAllocSizeInBits(array->getElementType()).isScalable() ||
                  element->getSizeInBits()!=module.getDataLayout().getTypeAllocSizeInBits(array->getElementType()).getFixedValue()) {
                valid=false;break;
              }
              if (auto *number=dyn_cast<ConstantInt>(index);number && number->isNegative()) {valid=false;break;}
              current=source->getBaseType();physical=array->getElementType();continue;
            }
            SmallVector<uint64_t, 4> dimensions;
            if (!source || source->getTag() != dwarf::DW_TAG_array_type || !arrayShape(*source, dimensions) ||
                dimension >= dimensions.size() || dimensions[dimension] != array->getNumElements()) { valid = false;break; }
            if (auto *number = dyn_cast<ConstantInt>(index); number &&
                (number->isNegative() || number->getValue().getActiveBits() > 64 || number->getZExtValue() >= dimensions[dimension])) {
              valid = false;break;
            }
            physical = array->getElementType();
            if (++dimension == dimensions.size()) { current = source->getBaseType();dimension = 0; }
          } else { valid = false;break; }
        }
        if (!valid) break;
        // Preserve every previously recorded complete intermediate view.
        // Partial multidimensional views carry dimensions without inventing
        // a new source type; the final cell still needs a complete layout.
        if (!dimension && part != pointer) {
          bindSourceStorage(part, current);
          if (flexible) flexibleValues.insert(part);
          if (scalarBytes) scalarByteValues.insert(part);
        }
      }
      if (valid && !dimension) {
        result=current;
        if (scalarBytes) {
          scalarByteValues.insert(pointer);
          auto scope=memorySite->getFunction()->getName()==Root ? "$entry" : memorySite->getFunction()->getName().str();
          json::Array details;SmallPtrSet<DIType *,16> types;overlapTypes(current,"",details,types);
          json::Object view{{"source",storageLayout(current)},{"details",std::move(details)},
              {"extent_proved",false},{"element_identity_proved",false}};
          auto key=scope+":"+value(pointer);auto prior=scalarByteViews.find(key);
          if (prior!=scalarByteViews.end() && json::Value(json::Object(prior->second))!=json::Value(json::Object(view)))
            unknown("ambiguous_scalar_byte_view");
          scalarByteViews[key]=std::move(view);
        }
        if (flexible) {
          // Keep an existing explicit record view over a byte tail (e.g.
          // ring-buffer event headers), and compatible typedef views. The
          // declaration supplies a type, never an allocation-length proof.
          auto *declared=declaredPointer(pointer);auto *storage=storageType(current);
          auto *byte=dyn_cast_or_null<DIBasicType>(storage);
          bool character=byte && byte->getSizeInBits()==8 &&
              (byte->getEncoding()==dwarf::DW_ATE_signed_char || byte->getEncoding()==dwarf::DW_ATE_unsigned_char);
          if (declared && (character || storageType(declared)==storage)) result=declared;
          flexibleValues.insert(pointer);
        }
      }
      else if (current || invalidSourceAddresses.count(root)) mayDeclare = false;
    }
    if (!result && mayDeclare) result = declaredPointer(pointer);
    if (!mayDeclare) invalidSourceAddresses.insert(pointer);
    if (!bindSourceStorage(pointer, result)) result = nullptr;
    active.erase(pointer);
    return result;
  }

  DIType *localStorage(const AllocaInst &allocation) {
    auto *count = dyn_cast<ConstantInt>(allocation.getArraySize());
    if (!count || !count->isOne() || !allocation.getAllocatedType()->isSized() ||
        module.getDataLayout().getTypeAllocSize(allocation.getAllocatedType()).isScalable()) {
      unknown("unresolved_local_extent");return nullptr;
    }
    SmallPtrSet<DIType *, 4> types;
    for (auto *declaration : findDbgDeclares(const_cast<AllocaInst *>(&allocation))) {
      if (declaration->getFunction() != allocation.getFunction() ||
          declaration->getExpression()->getNumElements()) {
        unknown("unresolved_local_source_binding");return nullptr;
      }
      types.insert(declaration->getVariable()->getType());
    }
    if (types.size() != 1 || !*types.begin()) {
      unknown("local_without_unique_source_type");return nullptr;
    }
    DIType *type = storageType(*types.begin());
    if (!type || !type->getSizeInBits() || type->isForwardDecl() ||
        type->getSizeInBits() != module.getDataLayout().getTypeAllocSizeInBits(
            allocation.getAllocatedType()).getFixedValue()) {
      unknown("unresolved_local_source_extent");return nullptr;
    }
    return *types.begin();
  }

  // Match one whole declared pointer cell. A cast/GEP layout cannot substitute
  // for the declaration of its owning object. Fixed arrays must have complete
  // dimensions and an exact element extent; unions/overlaps stay unresolved.
  DIDerivedType *pointerField(DIType *type, uint64_t offset, uint64_t width,
                              SmallPtrSetImpl<DIType *> &active) {
    type = storageType(type);
    if (!type || type->isForwardDecl() || !type->getSizeInBits() ||
        offset > type->getSizeInBits() || width > type->getSizeInBits() - offset ||
        !active.insert(type).second) return nullptr;
    DIDerivedType *result = nullptr;
    if (auto *pointer = dyn_cast<DIDerivedType>(type);
        pointer && pointer->getTag() == dwarf::DW_TAG_pointer_type) {
      if (!offset && width == pointer->getSizeInBits() &&
          !pointer->getDWARFAddressSpace().value_or(0) && pointer->getAnnotations().empty()) result = pointer;
    } else if (auto *array = dyn_cast<DICompositeType>(type);
               array && array->getTag() == dwarf::DW_TAG_array_type && array->getAnnotations().empty() &&
               !array->getRawDataLocation() && !array->getRawAssociated() &&
               !array->getRawAllocated() && !array->getRawRank()) {
      SmallVector<uint64_t, 4> dimensions;
      if (arrayShape(*array, dimensions)) {
        uint64_t size = storageType(array->getBaseType())->getSizeInBits();
        if (offset / size < array->getSizeInBits()/size && width <= size-offset%size)
          result = pointerField(array->getBaseType(), offset%size, width, active);
      }
    } else if (auto *record = dyn_cast<DICompositeType>(type);
               record && record->getTag() == dwarf::DW_TAG_structure_type &&
               record->getAnnotations().empty()) {
      unsigned overlaps = 0;
      for (auto *element : record->getElements()) {
        auto *member = dyn_cast<DIDerivedType>(element);
        if (!member || member->getTag() != dwarf::DW_TAG_member) continue;
        auto *field = storageType(member->getBaseType());
        uint64_t start = member->getOffsetInBits(), size = member->getSizeInBits();
        if (!size && field) size = field->getSizeInBits();
        if (start > type->getSizeInBits() || size > type->getSizeInBits() - start) {
          result = nullptr;overlaps = 2;break;
        }
        if (start >= offset + width || start + size <= offset) continue;
        ++overlaps;
        if (member->isBitField() || !member->getAnnotations().empty() || offset < start ||
            width > size || offset - start > size - width) continue;
        result = pointerField(member->getBaseType(), offset - start, width, active);
      }
      if (overlaps != 1) result = nullptr;
    }
    active.erase(type);
    return result;
  }

  // Resolve only acyclic loads from exact source pointer fields. This describes
  // effects; it proves neither a live/non-NULL pointer nor permission to access it.
  DIType *loadedRecord(const LoadInst &load, SmallPtrSetImpl<const LoadInst *> &active) {
    if (!load.getType()->isPointerTy() || load.getType()->getPointerAddressSpace() ||
        load.getPointerAddressSpace() || !active.insert(&load).second) return nullptr;
    int64_t offset = 0;
    const Value *base = GetPointerBaseWithConstantOffset(load.getPointerOperand(), offset, module.getDataLayout());
    DIType *object = nullptr;
    if (auto *argument = dyn_cast<Argument>(base)) {
      auto *debug = argument->getParent()->getSubprogram();
      if (debug && debug->getType() && debug->getType()->getTypeArray().size() > argument->getArgNo() + 1) {
        auto *pointer = dyn_cast_or_null<DIDerivedType>(storageType(debug->getType()->getTypeArray()[argument->getArgNo() + 1]));
        if (pointer && pointer->getTag() == dwarf::DW_TAG_pointer_type) object = pointer->getBaseType();
      }
    } else if (auto *global = dyn_cast<GlobalVariable>(base)) {
      SmallVector<DIGlobalVariableExpression *, 1> debug;
      global->getDebugInfo(debug);
      if (debug.size() == 1 && !debug[0]->getExpression()->getNumElements())
        object = debug[0]->getVariable()->getType();
    } else if (auto *allocation = dyn_cast<AllocaInst>(base)) object = localStorage(*allocation);
    else if (auto *previous = dyn_cast<LoadInst>(base)) object = loadedRecord(*previous, active);
    DIType *result = nullptr;
    if (object && offset >= 0 && uint64_t(offset) <= UINT64_MAX / 8) {
      SmallPtrSet<DIType *, 16> path;
      auto *field = pointerField(object, uint64_t(offset) * 8,
          module.getDataLayout().getTypeStoreSizeInBits(load.getType()).getFixedValue(), path);
      auto *pointee = field ? storageType(field->getBaseType()) : nullptr;
      if (pointee && pointee->getTag() == dwarf::DW_TAG_structure_type && !pointee->isForwardDecl() &&
          pointee->getSizeInBits() && cast<DICompositeType>(pointee)->getAnnotations().empty()) {
        SmallPtrSet<DIType *, 16> types;
        if (!StringRef(sharedType(field->getBaseType(), types)).contains("unresolved")) result = field->getBaseType();
      }
    }
    active.erase(&load);
    return result;
  }

  // Join only acyclic pointer alternatives with identical complete source
  // record layouts. Keep their addresses/conditions/edges in value()/read().
  // No live object, NULL exclusion, index range or loop bound is inferred.
  DIType *recordChoice(const Value *pointer, SmallPtrSetImpl<const Value *> &active,
                       DenseMap<const Value *, DIType *> &known) {
    if (!pointer->getType()->isPointerTy() || pointer->getType()->getPointerAddressSpace()) return nullptr;
    if (auto found = known.find(pointer); found != known.end()) return found->second;
    if (!active.insert(pointer).second) return nullptr;
    DIType *result = nullptr;
    int64_t offset = 0;
    const Value *base = GetPointerBaseWithConstantOffset(pointer, offset, module.getDataLayout());
    if (!offset) {
      if (base != pointer) result = recordChoice(base, active, known);
      else if (auto *argument = dyn_cast<Argument>(base)) {
        auto *debug = argument->getParent()->getSubprogram();
        if (debug && debug->getType() && debug->getType()->getTypeArray().size() > argument->getArgNo() + 1) {
          auto *type = dyn_cast_or_null<DIDerivedType>(storageType(debug->getType()->getTypeArray()[argument->getArgNo() + 1]));
          if (type && type->getTag() == dwarf::DW_TAG_pointer_type) result = type->getBaseType();
        }
      } else if (auto *global = dyn_cast<GlobalVariable>(base)) {
        SmallVector<DIGlobalVariableExpression *, 1> debug;
        global->getDebugInfo(debug);
        if (debug.size() == 1 && !debug[0]->getExpression()->getNumElements())
          result = debug[0]->getVariable()->getType();
      } else if (auto *allocation = dyn_cast<AllocaInst>(base)) result = localStorage(*allocation);
      else if (auto *load = dyn_cast<LoadInst>(base)) {
        SmallPtrSet<const LoadInst *, 16> loads;
        result = loadedRecord(*load, loads);
      } else if (isa<SelectInst>(base) || isa<PHINode>(base)) {
        bool failed = false;
        std::string description;
        auto accept = [&](const Value *arm) {
          DIType *type = recordChoice(arm, active, known);
          if (!type) { failed = true;return; }
          SmallPtrSet<DIType *, 16> types;
          auto candidate = sharedType(type, types);
          if (!result) { result = type;description = std::move(candidate); }
          else if (candidate != description) failed = true;
        };
        if (auto *select = dyn_cast<SelectInst>(base)) {
          accept(select->getTrueValue());accept(select->getFalseValue());
        } else for (const Value *arm : cast<PHINode>(base)->incoming_values()) accept(arm);
        if (failed) result = nullptr;
      }
    }
    auto *record = dyn_cast_or_null<DICompositeType>(storageType(result));
    if (!record || record->getTag() != dwarf::DW_TAG_structure_type || record->isForwardDecl() ||
        !record->getSizeInBits() || !record->getAnnotations().empty()) result = nullptr;
    if (result) {
      SmallPtrSet<DIType *, 16> types;
      if (StringRef(sharedType(result, types)).contains("unresolved")) result = nullptr;
    }
    active.erase(pointer);
    known[pointer] = result;
    return result;
  }

  void memoryBytes(const Value *pointer, uint64_t bytes, bool bounded = false, int64_t displacement = 0) {
    SmallPtrSet<const Value *, 32> addressPath;
    if (erasedAddress(pointer, addressPath)) {
      unresolvedMemory(pointer, pointer, bytes);return;
    }
    if (!SharedState) return;
    DIType *flexibleView=nullptr;const Value *flexibleBase=nullptr;int64_t flexibleOffset=displacement;
    if (hasFlexibleIndex(pointer)) {
      const Value *candidate=pointer;int64_t relative=displacement;
      for (;;) {
        SmallPtrSet<const Value *,32> active;
        auto *view=sourceAddress(candidate,active);auto *storage=storageType(view);
        if (view && flexibleValues.count(candidate) && storage && relative>=0 &&
            uint64_t(relative)<=storage->getSizeInBits()/8 && bytes<=storage->getSizeInBits()/8-uint64_t(relative)) {
          flexibleView=view;flexibleBase=candidate;flexibleOffset=relative;break;
        }
        auto *part=dyn_cast<GEPOperator>(candidate);
        if (!part) break;
        APInt delta(module.getDataLayout().getIndexSizeInBits(part->getPointerAddressSpace()),0);
        if (!part->accumulateConstantOffset(module.getDataLayout(),delta) || !delta.isSignedIntN(64)) break;
        int64_t change=delta.getSExtValue();
        if ((change>0 && relative>INT64_MAX-change) || (change<0 && relative<INT64_MIN-change)) break;
        relative+=change;candidate=part->getPointerOperand();
      }
    }
    int64_t offset = 0;
    const Value *base = GetPointerBaseWithConstantOffset(pointer, offset, module.getDataLayout());
    if ((displacement > 0 && offset > INT64_MAX-displacement) ||
        (displacement < 0 && offset < INT64_MIN-displacement)) {
      unknown("unresolved_shared_byte_extent");return;
    }
    offset += displacement;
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
    } else if (auto *allocation = dyn_cast<AllocaInst>(base)) {
      type = localStorage(*allocation);
      // The source object and fixed allocation must cover every local access,
      // including scalar accesses. This supplies no shared-object permission.
      bounded = true;
    } else if (auto *load = dyn_cast<LoadInst>(base)) {
      SmallPtrSet<const LoadInst *, 16> active;
      type = loadedRecord(*load, active);
      bounded = true;
      SmallPtrSet<DIType *, 16> types;
      std::string function = load->getFunction()->getName() == Root ? "$entry" : load->getFunction()->getName().str();
      if (type) loadedStorage[function + ":" + value(load)] = sharedType(type, types);
    } else if (isa<PHINode>(base) || isa<SelectInst>(base)) {
      SmallPtrSet<const Value *, 32> active;
      DenseMap<const Value *, DIType *> known;
      type = recordChoice(base, active, known);
      bounded = true;
      SmallPtrSet<DIType *, 16> types;
      auto *choice = cast<Instruction>(base);
      std::string function = choice->getFunction()->getName() == Root ? "$entry" : choice->getFunction()->getName().str();
      if (type) chosenStorage[function + ":" + value(base)] = sharedType(type, types);
    }
    if (!type) {
      SmallPtrSet<const Value *, 32> active;
      type = sourceAddress(base, active);
      if (!type) {
        if (isa<Argument>(base) || isa<GlobalVariable>(base) || isa<AllocaInst>(base))
          unknown("memory_without_source_storage");
        else unresolvedMemory(pointer, base, bytes);
        return;
      }
      bounded = true;
      std::string function = memorySite->getFunction()->getName() == Root ? "$entry" : memorySite->getFunction()->getName().str();
      auto description = storageLayout(type);
      auto inserted = declaredStorage.emplace(function+":"+value(base), description);
      if (!inserted.second && inserted.first->second != description) unknown("ambiguous_source_pointer_layout");
    }
    // A constant index can fold all the way back to the fixed header. Use
    // a complete source view for its footprint, without inventing a tail
    // allocation length. An unknown extent still cannot cover a byte span.
    if (flexibleView && bounded) {
      auto *storage=storageType(type);
      if (storage && (offset<0 || uint64_t(offset)>storage->getSizeInBits()/8 ||
          bytes>storage->getSizeInBits()/8-uint64_t(offset))) {
        base=flexibleBase;offset=flexibleOffset;type=flexibleView;
      }
    }
    // Typedef/qualifier nodes often have no size of their own. Keep their
    // full identity in the contract layout, but use the represented storage
    // type for byte extents and overlapping-union checks.
    DIType *declared = type;
    std::string scope = memorySite->getFunction()->getName()==Root ? "$entry" : memorySite->getFunction()->getName().str();
    retainQualifiers(scope+":"+value(base)+":storage",declared);
    type = storageType(type);
    if (!type) { unknown("memory_without_source_storage");return; }
    // Byte operations require a complete, fixed source object and an exact
    // footprint within it. This is an effects check, not a pointer lifetime
    // or memory-safety proof and not permission to promote a field read.
    if (bounded && (offset < 0 || !bytes || bytes > uint64_t(INT64_MAX / 8) ||
        uint64_t(offset) > type->getSizeInBits() / 8 ||
        bytes > type->getSizeInBits() / 8 - uint64_t(offset) ||
        uint64_t(offset) > uint64_t(INT64_MAX / 8) ||
        bytes > uint64_t(INT64_MAX / 8) - uint64_t(offset))) {
      unknown("unresolved_shared_byte_extent");return;
    }
    SmallPtrSet<DIType *, 16> active;
    if (offset < 0 || uint64_t(offset) > uint64_t(INT64_MAX / 8) || touchesUnion(type, offset * 8, bytes * 8, active)) {
      bool described = offset >= 0 && bindOverlappingStorage(base,declared,offset,bytes);
      if (!described) unknown("union_or_negative_storage_access");
      if (!UnionDiagnostics.empty()) {
        std::string operation, address;
        raw_string_ostream instruction(operation), operand(address);
        if (memorySite) memorySite->print(instruction);
        pointer->printAsOperand(operand, true);
        unionSites.push_back(json::Object{{"function",memorySite ? memorySite->getFunction()->getName() : ""},
            {"instruction",operation},{"pointer",address},{"offset",offset},{"bytes",bytes},
            {"source_tag",unsigned(type->getTag())},{"source_name",type->getName()},
            {"source_bits",type->getSizeInBits()},{"negative",offset<0},{"described",described}});
      }
    }
    // Integer/byte casts can write a pointer's representation without a
    // union. Numeric containment cannot justify retargeting that reference.
    if (auto *store=dyn_cast<StoreInst>(memorySite); store && store->getValueOperand()->getType()->isIntegerTy() &&
        offset>=0 && uint64_t(offset)<=uint64_t(INT64_MAX/8) && bytes<=uint64_t(INT64_MAX/8)) {
      SmallPtrSet<DIType *,16> pointers;
      bool pointerBits=touchesPointerStorage(type,uint64_t(offset)*8,bytes*8,pointers);
      if (flexibleView && flexibleOffset>=0) {
        pointers.clear();pointerBits|=touchesPointerStorage(flexibleView,uint64_t(flexibleOffset)*8,bytes*8,pointers);
      }
      if (pointerBits) overlappingWrites.insert(store);
    }
  }

  void memory(const Value *pointer, Type *access) {
    memoryBytes(pointer, module.getDataLayout().getTypeStoreSize(access).getFixedValue());
  }

  bool mayObserveStoredValue(const Instruction &instruction) {
    // Inline assembly can name memory through a machine operand even when
    // its LLVM memory attributes omit a clobber. Do not relax a preceding
    // source store using that optimistic optimizer declaration.
    auto *call = dyn_cast<CallBase>(&instruction);
    return instruction.mayReadFromMemory() || (call && call->isInlineAsm());
  }

  bool definedInteger(const Value *value, SmallPtrSetImpl<const Value *> &active,
                      const Instruction *context, const DominatorTree &dominance) {
    if (!value->getType()->isIntegerTy()) return false;
    if (isa<ConstantInt>(value)) return true;
    if (auto *argument = dyn_cast<Argument>(value)) return argument->hasAttribute(Attribute::NoUndef);
    if (!active.insert(value).second) return true;
    auto *instruction = dyn_cast<Instruction>(value);
    bool result = instruction && (isa<BinaryOperator>(instruction) || isa<CastInst>(instruction) ||
        isa<ICmpInst>(instruction) || isa<PHINode>(instruction) || isa<SelectInst>(instruction));
    if (result && isa<BinaryOperator>(instruction)) {
      bool total = instruction->getOpcode() == Instruction::Add || instruction->getOpcode() == Instruction::Sub ||
          instruction->getOpcode() == Instruction::Mul || instruction->getOpcode() == Instruction::And ||
          instruction->getOpcode() == Instruction::Or || instruction->getOpcode() == Instruction::Xor;
      if (auto *overflow = dyn_cast<OverflowingBinaryOperator>(instruction))
        total &= !overflow->hasNoUnsignedWrap() && !overflow->hasNoSignedWrap();
      if (!total && !isGuaranteedNotToBeUndefOrPoison(value, nullptr, context, &dominance)) result = false;
    }
    if (result) for (auto &operand : instruction->operands())
      if (!definedInteger(operand.get(), active, context, dominance)) { result = false;break; }
    active.erase(value);
    return result;
  }

  json::Object byteOperation(MemIntrinsic &operation) {
    auto *length = dyn_cast<ConstantInt>(operation.getLength());
    if (!length || length->getValue().getActiveBits() > 63 || !length->getZExtValue()) {
      unknown("unresolved_shared_byte_extent");return json::Object{{"kind", "unresolved_byte_operation"}};
    }
    uint64_t bytes = length->getZExtValue();
    memoryBytes(operation.getRawDest(), bytes, true);
    json::Object event{{"kind", "byte_operation"},
        {"operation", operation.getCalledFunction()->getName()},
        {"destination", value(operation.getDest())}, {"bytes", std::to_string(bytes)},
        {"destination_alignment", operation.getDestAlign() ? operation.getDestAlign()->value() : 0},
        {"volatile", operation.isVolatile()},
        {"signature", irType(operation.getFunctionType())},
        {"calling_convention", unsigned(operation.getCallingConv())},
        {"attributes", attributes(operation.getAttributes())}};
    if (auto *copy = dyn_cast<MemTransferInst>(&operation)) {
      memoryBytes(copy->getRawSource(), bytes, true);
      event["source"] = value(copy->getSource());
      event["source_alignment"] = copy->getSourceAlign() ? copy->getSourceAlign()->value() : 0;
    } else if (auto *fill = dyn_cast<MemSetInst>(&operation)) {
      event["fill"] = value(fill->getValue());
    } else unknown("unsupported_shared_byte_operation");
    return event;
  }

  std::string unknown(const Twine &reason) {
    errors.insert(reason.str());
    return "unknown(" + reason.str() + ")";
  }

  std::string identity(const Instruction *instruction) {
    return "b" + std::to_string(blocks.lookup(instruction->getParent())) +
        ".i" + std::to_string(positions.lookup(instruction));
  }

  std::string readIdentity(const LoadInst *load) {
    auto found = reads.find(load);
    if (found == reads.end()) return unknown("unbound_source_read");
    return "r" + std::to_string(found->second);
  }

  std::string attributes(AttributeList list) {
    std::string text;
    raw_string_ostream out(text);
    list.print(out);
    return text;
  }

  // MC supplies the complete memory footprint. Retain the original machine
  // operation, constraints, inputs and ordering exactly: an equal footprint
  // alone cannot justify changing a locked operation, flag result or value.
  const ebpfos::AssemblyMemoryEffects *decodedAssembly(CallBase &call) {
    unsigned exits = 0;
    auto expanded = ebpfos::assemblyMemoryEffectsSource(call, &exits);
    if (!expanded) return nullptr;
    auto key = std::make_pair(*expanded, exits);
    auto found = assemblyCache.find(key);
    if (found == assemblyCache.end())
      found = assemblyCache.emplace(key, ebpfos::assemblyMemoryEffectsFromSource(*expanded, exits)).first;
    return found->second ? &*found->second : nullptr;
  }

  json::Object assemblyEffect(CallBase &call, std::string &classification) {
    auto *assembly = dyn_cast<InlineAsm>(call.getCalledOperand());
    if (!assembly) return {};
    classification = "unsupported_stream_or_constraints";
    auto *decoded = decodedAssembly(call);
    if (!decoded) return {};
    const auto &effects = *decoded;
    classification = "unresolved_memory_footprint";
    if (effects.unknownWrites) return {};
    asm_lifter::InlineBindings bindings;
    if (!bindings.bind(call, *assembly)) return {};
    if (effects.requiresNoRedZone) {
      if (!call.getFunction()->hasFnAttribute(Attribute::NoRedZone) ||
          call.getFunction()->hasFnAttribute(Attribute::Naked)) return {};
      for (const auto &operand : bindings.operands) if (operand.reg == "R4") return {};
    }
    json::Array accesses, arguments;
    auto access = [&](const Value *address, const ebpfos::AssemblyMemoryAccess &part) {
      if (!address || !address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace() ||
          part.bitIndexBank || !part.bytes) return false;
      if (part.perCpu) {
        int64_t offset = 0;
        auto *global = dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(address, offset, module.getDataLayout()));
        if (!global || !global->getSection().starts_with(".data..percpu")) return false;
      }
      memoryBytes(address, part.bytes, true, part.offset);
      accesses.push_back(json::Object{{"address", value(address)}, {"offset", part.offset},
          {"bytes", part.bytes}, {"read", part.reads}, {"write", part.writes}, {"per_cpu", part.perCpu}});
      return true;
    };
    if (effects.unknownReads) {
      // The shared decoder's single symbolic MOV proof binds the one ELF
      // relocation to the actual source operand, including a per-CPU VAR.
      if (!effects.pointerRead || effects.pointerRead->symbol.empty() || effects.writes || !effects.accesses.empty()) return {};
      auto *address = ebpfos::assemblyPointerReadAddress(call, effects);
      if (!access(address, effects.pointerRead->access)) return {};
    } else for (const auto &part : effects.accesses) {
      const Value *address = nullptr;
      for (const auto &operand : bindings.operands)
        if (operand.value && operand.reg == "R"+std::to_string(part.bank)) {
          if (address && address != operand.value) return {};
          address = operand.value;
        }
      if (!access(address, part)) return {};
    }
    for (const Value *argument : call.args()) arguments.push_back(value(argument));
    classification = effects.reads || effects.writes ? "decoded_memory" : "decoded_without_data_memory";
    return json::Object{{"kind", "assembly"}, {"template", assembly->getAsmString()},
        {"constraints", assembly->getConstraintString()}, {"signature", irType(assembly->getFunctionType())},
        {"arguments", std::move(arguments)}, {"accesses", std::move(accesses)},
        {"reads", effects.reads}, {"writes", effects.writes}, {"side_effects", assembly->hasSideEffects()},
        {"temporary_stack", effects.requiresNoRedZone},
        {"dialect", unsigned(assembly->getDialect())}, {"calling_convention", unsigned(call.getCallingConv())},
        {"attributes", attributes(call.getAttributes())}};
  }

  std::string value(const Value *v) {
    if (!resolving.insert(v).second) return unknown("cyclic_value");
    std::string result = resolve(v);
    resolving.erase(v);
    return result;
  }

  // Taking an address is not a call. Retain the actual target and its ABI,
  // then read available source bodies after the current graph is finished.
  // This permits cyclic address references without inventing indirect-call
  // targets or treating a callback's effects as empty. Declarations still
  // require the unavailable implementation before this contract is complete.
  std::string functionAddress(const Function &function) {
    auto name = function.getName().str();
    if (!functionAddresses.count(name)) {
      functionAddresses[name] = json::Object{{"signature", irType(function.getFunctionType())},
          {"attributes", attributes(function.getAttributes())},
          {"calling_convention", unsigned(function.getCallingConv())},
          {"address_space", function.getAddressSpace()}, {"linkage", unsigned(function.getLinkage())},
          {"visibility", unsigned(function.getVisibility())}, {"section", function.getSection()},
          {"alignment", function.getAlign().valueOrOne().value()},
          {"unnamed_address", unsigned(function.getUnnamedAddr())},
          {"dso_local", function.isDSOLocal()}};
      if (auto *debug = function.getSubprogram(); debug && debug->getRawAnnotations()) {
        SmallVector<const Metadata *, 8> active;
        functionAddresses[name]["source_annotations"] = primitiveMetadata(debug->getRawAnnotations(), active);
      }
      SmallVector<StringRef, 32> names;module.getContext().getMDKindNames(names);
      SmallVector<std::pair<unsigned, MDNode *>, 8> attachments;function.getAllMetadata(attachments);
      json::Object metadata;
      for (auto &attachment : attachments) if (attachment.first != LLVMContext::MD_dbg) {
        SmallVector<const Metadata *, 8> active;
        metadata[names[attachment.first]] = primitiveMetadata(attachment.second, active);
      }
      if (!metadata.empty()) functionAddresses[name]["metadata"] = std::move(metadata);
      if (function.hasPersonalityFn()) functionAddresses[name]["personality"] = value(function.getPersonalityFn());
      if (function.hasPrefixData()) functionAddresses[name]["prefix"] = value(function.getPrefixData());
      if (function.hasPrologueData()) functionAddresses[name]["prologue"] = value(function.getPrologueData());
      if (function.isDeclaration()) unknown("address_taken_external:" + name);
      else addressedFunctions.insert(const_cast<Function *>(&function));
    }
    return "function(" + name + ")";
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
    if (auto *function = dyn_cast<Function>(v)) return functionAddress(*function);
    if (auto *g = dyn_cast<GlobalVariable>(v)) {
      bindGlobal(*g);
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
    if (auto *a = dyn_cast<AllocaInst>(v)) {
      std::string result = "local(" + identity(a) + ":" + irType(a->getAllocatedType());
      if (SharedState) {
        SmallPtrSet<DIType *, 16> active;
        DIType *type = localStorage(*a);
        auto source = sharedType(type, active, false);
        if (StringRef(source).contains("unresolved")) unknown("incomplete_local_source_layout");
        result += ":source=" + source;
      }
      return result + ")";
    }
    if (auto *g = dyn_cast<GEPOperator>(v)) {
      APInt offset(module.getDataLayout().getIndexSizeInBits(g->getPointerAddressSpace()), 0);
      if (!g->accumulateConstantOffset(module.getDataLayout(), offset)) {
        // Record the address calculation, not an inferred byte extent or
        // index bound. memoryBytes() still refuses unresolved destinations.
        std::string text = "indexed-field(" + value(g->getPointerOperand()) + ":" +
            irType(g->getSourceElementType()) + ":" + irType(g->getType()) + ":";
        for (const auto &index : g->indices())
          text += irType(index->getType()) + "=" + value(index) + ";";
        if (auto index = g->getInRangeIndex()) text += "inrange=" + std::to_string(*index) + ";";
        return text + (g->isInBounds() ? ":inbounds)" : ")");
      }
      SmallString<32> number;
      offset.toString(number, 10, true);
      return "field(" + value(g->getPointerOperand()) + ":" +
          irType(g->getSourceElementType()) + ":" + number.str().str() +
          (g->isInBounds() ? ":inbounds" : "") + ")";
    }
    if (auto *op = dyn_cast<Operator>(v)) {
      if (op->getOpcode() == Instruction::BitCast)
        return value(op->getOperand(0));
      if (op->getOpcode() == Instruction::IntToPtr || op->getOpcode() == Instruction::PtrToInt) {
        Type *source = op->getOperand(0)->getType(), *destination = op->getType();
        Type *pointer = source->isPointerTy() ? source : destination;
        if (!pointer->isPointerTy() || pointer->getPointerAddressSpace() ||
            module.getDataLayout().isNonIntegralPointerType(pointer))
          return unknown("erased_pointer_address");
        // This is an exact value expression, not pointer provenance, a valid
        // memory extent, a lifetime, or a range. Width changes stay explicit.
        std::string text = std::string(Instruction::getOpcodeName(op->getOpcode())) + ":" +
            irType(source) + "->" + irType(destination) + "(" + value(op->getOperand(0)) + ")";
        if (!AddressDiagnostics.empty() && seenAddresses.emplace(memorySite ? memorySite->getFunction() : nullptr, v).second) {
          std::string instruction;
          raw_string_ostream out(instruction);v->print(out);
          const Value *input = op->getOperand(0);
          const auto *number = dyn_cast<ConstantInt>(input);
          std::string category = source->isPointerTy() ? "pointer_to_integer" :
              number ? (number->isNegative() ? "negative_integer_to_pointer" : "nonnegative_integer_to_pointer") :
              "integer_expression_to_pointer";
          addressSites.push_back(json::Object{{"function", memorySite ? memorySite->getFunction()->getName() : ""},
              {"class", category}, {"instruction", instruction}, {"expression", text},
              {"source_type", irType(source)}, {"destination_type", irType(destination)},
              {"previous_expression", op->getOpcode() == Instruction::IntToPtr ? "unknown(erased_pointer_address)" :
                  isa<ConstantExpr>(v) ? "unknown(unmodeled_constant_expression)" : ""}});
        }
        // Instruction ptrtoint was already represented by the ordinary
        // scalar expression below. Preserve that existing contract spelling.
        if (op->getOpcode() == Instruction::IntToPtr || isa<ConstantExpr>(v)) return text;
      }
      if (op->getOpcode() == Instruction::AddrSpaceCast)
        return unknown("erased_pointer_address");
    }
    if (isa<ConstantExpr>(v)) return unknown("unmodeled_constant_expression");
    if (isa<BlockAddress>(v)) return unknown("block_address");
    if (auto *load = dyn_cast<LoadInst>(v))
      return "load(" + readIdentity(load) + ":" + irType(load->getType()) + ":" + value(load->getPointerOperand()) + ")";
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
    // Merges are equations in the source CFG, not a range or a loop
    // bound. Their incoming values and predecessor edges are recorded by
    // read(). Referring to a node breaks cycles without dropping dependencies.
    if (auto *merge = dyn_cast<PHINode>(v)) {
      if (!merge->getType()->isIntegerTy() && !merge->getType()->isPointerTy())
        return unknown("unsupported_scalar_merge");
      return std::string(merge->getType()->isPointerTy() ? "pointer-merge(" : "scalar-merge(") +
          identity(merge) + ":" + irType(merge->getType()) + ")";
    }
    // A select retains its condition and both pointer alternatives below.
    // It confers no source storage on a subsequent memory access.
    if (v->getType()->isPointerTy() && !isa<SelectInst>(v)) return unknown("unresolved_pointer_alias");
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

  json::Value primitiveMetadata(const Metadata *metadata, SmallVectorImpl<const Metadata *> &active) {
    if (!metadata) return nullptr;
    if (isa<DINode>(metadata) || isa<DILocation>(metadata)) return "debug";
    if (auto *text = dyn_cast<MDString>(metadata)) return text->getString().str();
    if (auto *operand = dyn_cast<ValueAsMetadata>(metadata)) {
      std::string text;raw_string_ostream out(text);
      operand->getValue()->printAsOperand(out, true);return text;
    }
    for (unsigned i = 0; i < active.size(); ++i)
      if (active[i] == metadata) return "cycle:" + std::to_string(i);
    auto *node = dyn_cast<MDNode>(metadata);
    if (!node) return unknown("unmodeled_primitive_metadata");
    active.push_back(metadata);json::Array result;
    for (auto &operand : node->operands()) result.push_back(primitiveMetadata(operand.get(), active));
    active.pop_back();return result;
  }

  // A library summary must not hide a change inside an available inline
  // implementation. Compare its complete IR closure, including instructions
  // the ordinary source-effect reader cannot interpret (e.g. locked assembly).
  // This establishes body equality, not a proof of the primitive algorithm.
  json::Object primitiveBody(Function &root) {
    json::Object bodies, globals;
    SmallVector<Function *, 16> pending{&root};
    SmallPtrSet<Function *, 32> visited;
    SmallVector<StringRef, 32> metadata_names;
    module.getContext().getMDKindNames(metadata_names);
    while (!pending.empty()) {
      auto *function = pending.pop_back_val();
      if (!visited.insert(function).second) continue;
      json::Array code, signature;
      if (auto *debug = function->getSubprogram()) if (auto *type = debug->getType())
        for (auto *argument : type->getTypeArray()) {
          SmallPtrSet<DIType *, 16> active;signature.push_back(layout(argument, active));
        }
      for (auto &block : *function) {
        json::Array instructions;
        for (auto &instruction : block) {
          if (isa<DbgInfoIntrinsic>(instruction)) continue;
          if (auto *call = dyn_cast<CallBase>(&instruction)) {
            if (auto *target = call->getCalledFunction()) pending.push_back(target);
            else if (!call->isInlineAsm()) unknown("indirect_primitive_call");
          }
          SmallVector<const Value *, 16> operands;
          for (auto &operand : instruction.operands()) operands.push_back(operand.get());
          SmallPtrSet<const Value *, 32> seen;
          while (!operands.empty()) {
            const Value *operand = operands.pop_back_val();
            if (!seen.insert(operand).second) continue;
            if (isa<GlobalAlias>(operand) || isa<GlobalIFunc>(operand)) unknown("unresolved_primitive_global_alias");
            if (auto *global = dyn_cast<GlobalVariable>(operand)) {
              std::string initial;raw_string_ostream out(initial);
              if (global->hasInitializer()) global->getInitializer()->printAsOperand(out, true);
              globals[global->getName()] = json::Object{{"type", irType(global->getValueType())},
                  {"initializer", initial}, {"constant", global->isConstant()},
                  {"linkage", unsigned(global->getLinkage())}, {"thread_local", unsigned(global->getThreadLocalMode())},
                  {"address_space", global->getAddressSpace()},
                  {"alignment", global->getAlign().valueOrOne().value()}};
              if (global->hasInitializer()) operands.push_back(global->getInitializer());
            }
            if (auto *target = dyn_cast<Function>(operand)) pending.push_back(const_cast<Function *>(target));
            if (auto *constant = dyn_cast<Constant>(operand)) if (!isa<GlobalValue>(constant))
              for (auto &child : constant->operands()) operands.push_back(child.get());
          }
          SmallVector<std::pair<unsigned, MDNode *>, 8> annotations;
          instruction.getAllMetadataOtherThanDebugLoc(annotations);
          json::Object metadata;
          for (auto &annotation : annotations) {
            // Clang's inline-assembly diagnostic locations depend on source
            // buffer placement; they do not describe an instruction effect.
            if (metadata_names[annotation.first] == "srcloc") continue;
            SmallVector<const Metadata *, 8> active;
            metadata[metadata_names[annotation.first]] = primitiveMetadata(annotation.second, active);
          }
          auto *copy = instruction.clone();copy->setName(instruction.getName());
          copy->setDebugLoc({});for (auto &annotation : annotations) copy->setMetadata(annotation.first, nullptr);
          json::Object metadata_operands;
          for (unsigned i = 0; i < instruction.getNumOperands(); ++i)
            if (auto *operand = dyn_cast<MetadataAsValue>(instruction.getOperand(i))) {
              SmallVector<const Metadata *, 8> active;
              metadata_operands[std::to_string(i)] = primitiveMetadata(operand->getMetadata(), active);
              copy->setOperand(i, MetadataAsValue::get(module.getContext(),
                  MDString::get(module.getContext(), "$metadata" + std::to_string(i))));
            }
          std::string text;raw_string_ostream out(text);copy->print(out);copy->deleteValue();
          instructions.push_back(json::Object{{"instruction", text}, {"metadata", std::move(metadata)},
              {"metadata_operands", std::move(metadata_operands)}});
        }
        code.push_back(std::move(instructions));
      }
      bodies[function->getName()] = json::Object{{"signature", irType(function->getFunctionType())},
          {"source_signature", std::move(signature)}, {"attributes", attributes(function->getAttributes())},
          {"calling_convention", unsigned(function->getCallingConv())}, {"blocks", std::move(code)}};
    }
    return json::Object{{"definitions", std::move(bodies)}, {"globals", std::move(globals)}};
  }

  // These are library contracts, not proofs of the primitive implementations.
  // Callers opt in for IR built against the stock Linux headers/runtime. Keep
  // source calls before inlining: arbitrary assembly and unknown APIs still
  // refuse. In particular fput may destroy its object, not just decrement it.
  json::Object primitive(CallBase &call, Function &target) {
    if (!SharedState || !LinuxPrimitives) return {};
    StringRef name = target.getName(), family, operation, object;
    bool returned_object = false;
    if (name == "spin_lock" || name == "spin_unlock") {
      family = "lock";object = "spinlock";
      operation = name == "spin_lock" ? "acquire" : "release";
    } else if (name == "rcu_read_lock" || name == "rcu_read_unlock") {
      family = "rcu";
      operation = name == "rcu_read_lock" ? "read_enter" : "read_exit";
    } else if (name == "get_file" || name == "fput") {
      family = "reference";object = "file";returned_object = name == "get_file";
      operation = returned_object ? "get" : "put_may_destroy";
    } else return {};
    auto *debug = target.getSubprogram();
    auto types = debug && debug->getType() ? debug->getType()->getTypeArray() : DITypeRefArray();
    unsigned count = object.empty() ? 0 : 1;
    auto pointer_to = [&](DIType *type) {
      auto *pointer = dyn_cast_or_null<DIDerivedType>(storageType(type));
      if (!pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type) return false;
      auto *storage = dyn_cast_or_null<DICompositeType>(storageType(pointer->getBaseType()));
      return storage && storage->getTag() == dwarf::DW_TAG_structure_type && storage->getName() == object;
    };
    bool valid = !target.isVarArg() && call.arg_size() == count && target.arg_size() == count &&
        call.getCallingConv() == CallingConv::C && target.getCallingConv() == CallingConv::C &&
        types.size() == count + 1;
    if (valid) {
      valid = returned_object ? call.getType()->isPointerTy() && pointer_to(types[0]) :
          call.getType()->isVoidTy() && !types[0];
      if (count) valid &= call.getArgOperand(0)->getType()->isPointerTy() && pointer_to(types[1]);
    }
    if (!valid) { unknown("invalid_linux_primitive_signature:" + name);return {}; }
    // Use the kernel's source annotation and its formal parameter, rather
    // than accepting an acquisition/release on a different named argument.
    if (family == "lock") {
      bool annotated = false;
      std::string expected = "context_" + operation.str() + ":";
      auto *annotations = dyn_cast_or_null<MDNode>(debug->getRawAnnotations());
      for (auto *variable : debug->getRetainedNodes()) {
        auto *parameter = dyn_cast<DILocalVariable>(variable);
        if (!parameter || parameter->getArg() != 1 || !annotations) continue;
        for (const auto &annotation : annotations->operands()) {
          auto *pair = dyn_cast_or_null<MDNode>(annotation.get());
          if (!pair || pair->getNumOperands() != 2) continue;
          auto *key = dyn_cast_or_null<MDString>(pair->getOperand(0));
          auto *text = dyn_cast_or_null<MDString>(pair->getOperand(1));
          annotated |= key && text && key->getString() == "btf_decl_tag" &&
              text->getString() == expected + parameter->getName().str();
        }
      }
      if (!annotated) { unknown("missing_linux_lock_annotation:" + name);return {}; }
    }
    return json::Object{{"kind", "linux_primitive"}, {"family", family}, {"operation", operation},
        {"callee", name}, {"resource", count ? value(call.getArgOperand(0)) : "RCU"},
        {"signature", irType(target.getFunctionType())}, {"implementation", primitiveBody(target)}};
  }

  // An integer entry with no memory operation, call or other observable
  // instruction has an empty shared-state effect envelope. Its arithmetic
  // and control flow may change: safety and termination are separate stock
  // verifier obligations. Do not apply this to helpers (their result may
  // feed a caller's effects), pointer computations, or effectful loops.
  bool effectFreeIntegerEntry(Function &function) {
    if (!SharedState || function.getName() != Root ||
        !function.getReturnType()->isIntegerTy()) return false;
    for (auto &instruction : instructions(function)) {
      if (isa<DbgInfoIntrinsic>(instruction)) continue;
      if (isa<BranchInst>(instruction) || isa<SwitchInst>(instruction) ||
          isa<ReturnInst>(instruction)) {
        for (auto &operand : instruction.operands())
          if (!isa<BasicBlock>(operand) &&
              (!operand->getType()->isIntegerTy() || isa<UndefValue>(operand) ||
               isa<PoisonValue>(operand) || isa<ConstantExpr>(operand))) return false;
        continue;
      }
      if (!instruction.getType()->isIntegerTy() ||
          !(isa<BinaryOperator>(instruction) || isa<CastInst>(instruction) ||
            isa<ICmpInst>(instruction) || isa<SelectInst>(instruction) ||
            isa<PHINode>(instruction) || isa<FreezeInst>(instruction))) return false;
      for (auto &operand : instruction.operands())
        if (!operand->getType()->isIntegerTy() || isa<UndefValue>(operand) ||
            isa<PoisonValue>(operand) || isa<ConstantExpr>(operand)) return false;
    }
    return true;
  }

  json::Object read(Function &function) {
    DominatorTree dominance(function);
    TargetLibraryInfoImpl libraryInfo(Triple(module.getTargetTriple()));
    TargetLibraryInfo library(libraryInfo);
    AssumptionCache assumptions(function);
    BasicAAResult basic(module.getDataLayout(), function, library, assumptions, &dominance);
    AAResults aliases(library);aliases.addAAResult(basic);
    auto saved_blocks = std::move(blocks);
    auto saved_positions = std::move(positions);
    unsigned n = 0, nextRead = 0;
    for (auto &block : function) {
      blocks[&block] = n++;
      unsigned position = 0;
      for (auto &instruction : block) {
        positions[&instruction] = position++;
        if (auto *load = dyn_cast<LoadInst>(&instruction)) reads[load] = nextRead++;
      }
    }
    json::Array signature, graph;
    auto *debug = function.getSubprogram();
    if (!debug || !debug->getType()) unknown("function_without_source_type:" + function.getName());
    else for (DIType *type : debug->getType()->getTypeArray()) {
      std::string scope = function.getName()==Root ? "$entry" : function.getName().str();
      retainQualifiers(scope+":signature:"+std::to_string(signature.size()),type);
      SmallPtrSet<DIType *, 16> active;
      auto description = layout(type, active);
      if (StringRef(description).contains("unresolved")) unknown("incomplete_source_layout");
      signature.push_back(description);
    }
    if (!function.hasAddressTaken() && effectFreeIntegerEntry(function)) {
      blocks = std::move(saved_blocks);
      positions = std::move(saved_positions);
      return json::Object{{"signature", std::move(signature)}, {"ir_signature", irType(function.getFunctionType())},
          {"attributes", attributes(function.getAttributes())},
          {"calling_convention", unsigned(function.getCallingConv())},
          {"effect_free_integer_entry", true}, {"blocks", json::Array{}}};
    }
    for (auto &block : function) {
      json::Array events, successors;
      for (auto &instruction : block) {
        memorySite = &instruction;
        json::Object event;
        if (auto *merge = dyn_cast<PHINode>(&instruction)) {
          if (!merge->getType()->isIntegerTy() && !merge->getType()->isPointerTy()) {
            unknown("unsupported_scalar_merge");
            continue;
          }
          json::Array incoming;
          for (unsigned i = 0; i < merge->getNumIncomingValues(); ++i)
            incoming.push_back(json::Object{{"predecessor", blocks.lookup(merge->getIncomingBlock(i))},
                {"value", value(merge->getIncomingValue(i))}});
          event = json::Object{{"kind", merge->getType()->isPointerTy() ? "pointer_merge" : "scalar_merge"}, {"id", identity(merge)},
              {"type", irType(merge->getType())}, {"incoming", std::move(incoming)}};
        } else if (auto *load = dyn_cast<LoadInst>(&instruction)) {
          memory(load->getPointerOperand(), load->getType());
          event = json::Object{ {"kind", "read"}, {"id", readIdentity(load)}, {"address", value(load->getPointerOperand())},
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
          if(SharedState && !store->isAtomic() && store->getValueOperand()->getType()->isIntegerTy()) {
            unsigned bits=store->getValueOperand()->getType()->getIntegerBitWidth();
            if(auto bound=ebpfos::sourceStoredIntegerBound(store->getValueOperand(),bits,
                ebpfos::StoredIntegerOperation::Assign,*store,dominance)) {
              // A word's width alone is not an invariant that permits a
              // changed value expression. Require an actual source bound.
              uint64_t representation=bits==64 ? UINT64_MAX : (uint64_t(1)<<bits)-1;
              if(bound->exact || bound->maximum<representation)
                event["value_range"]=json::Object{{"bits",bits},{"minimum",bound->exact ? std::to_string(bound->maximum) : "0"},
                    {"maximum",std::to_string(bound->maximum)},{"interpretation","unsigned_new_word"}};
              if (event.get("value_range")) {
                SmallPtrSet<const Value *, 16> active;
                bool independent = definedInteger(store->getValueOperand(), active, store, dominance);
                bool repeats = isPotentiallyReachable(store->getNextNode(), store, nullptr, &dominance);
                if (independent) for (auto &later : instructions(function)) {
                  if (!mayObserveStoredValue(later) || isa<DbgInfoIntrinsic>(later) ||
                      !isPotentiallyReachable(store->getNextNode(), &later, nullptr, &dominance)) continue;
                  auto *assembly = dyn_cast<CallBase>(&later);
                  if (repeats || (assembly && assembly->isInlineAsm()) ||
                      isRefSet(aliases.getModRefInfo(&later, MemoryLocation::get(store)))) { independent = false;break; }
                }
                event["range_independent"] = independent && !overlappingWrites.count(store);
              }
            }
          }
          if (overlappingWrites.count(store)) event["overlapping"] = true;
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
          if (call->hasOperandBundles()) unknown("unmodeled_call_operand_bundle");
          if (SharedState && isa<MemIntrinsic>(call)) event = byteOperation(*cast<MemIntrinsic>(call));
          else if (target) event = primitive(*call, *target);
          if (!event.empty()) {
            // The library operation includes effects on its lock, RCU state
            // or reference counter, including any conditional final release.
          } else if (!target) {
            std::string classification;
            if (call->isInlineAsm()) event = assemblyEffect(*call, classification);
            if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand()); assembly && !AssemblyDiagnostics.empty()) {
              assemblySites.push_back(json::Object{{"function", function.getName()},
                  {"template", assembly->getAsmString()}, {"constraints", assembly->getConstraintString()},
                  {"signature", irType(assembly->getFunctionType())}, {"side_effects", assembly->hasSideEffects()},
                  {"dialect", unsigned(assembly->getDialect())}, {"align_stack", assembly->isAlignStack()},
                  {"can_throw", assembly->canThrow()}, {"classification", classification}});
            }
            if (event.empty()) {
              unknown(call->isInlineAsm() ? "opaque_inline_assembly" : "indirect_call");
              event = json::Object{{"kind", "unresolved_call"}};
            }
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
              // A bare llvm.assume has no source memory access. Its IR memory
              // marker prevents optimizer motion. Keep the complete call and
              // condition above; it grants no new store range or guard proof.
              // Operand bundles still require their own source model.
              if (target->getIntrinsicID() != Intrinsic::assume || call->hasOperandBundles())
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
          if (!SharedState || function.getName() != Root || function.hasAddressTaken() || !result->getType()->isIntegerTy() ||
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
    for (;;) {
      Function *pending = nullptr;
      for (auto *target : addressedFunctions) if (!finished.count(target)) { pending = target;break; }
      if (!pending) break;
      scan(*pending);
    }
    // A native operations table elsewhere in the translation unit does not
    // make the entry's scalar result an effect of this source graph. Keep
    // the result when this graph actually exposes its own address, including
    // through a callback discovered after the entry was read. Do this only
    // after completing that closure; hasAddressTaken() alone is module-wide.
    if (SharedState && !addressedFunctions.count(&function)) {
      auto *graph = definitions[function.getName().str()].getArray("blocks");
      if (graph && effectFreeIntegerEntry(function)) {
        graph->clear();
        definitions[function.getName().str()]["effect_free_integer_entry"] = true;
      }
      unsigned index = 0;
      for (auto &block : function) {
        auto *returned = dyn_cast<ReturnInst>(block.getTerminator());
        auto *result = returned ? returned->getReturnValue() : nullptr;
        if (graph && index < graph->size() && result && result->getType()->isIntegerTy() &&
            !isa<UndefValue>(result) && !isa<PoisonValue>(result))
          (*graph)[index].getAsObject()->erase("return");
        ++index;
      }
    }
    // A callee's store may feed a read in its caller after it returns. Keep
    // its value expression exact in that context, including through loops.
    std::set<Function *> dependent;
    // Escaped callbacks can run after other effects or have their results
    // observed by callers outside this graph. No local read-independence
    // proof establishes a numeric write envelope for that environment.
    if (!functionAddresses.empty()) dependent.insert(finished.begin(), finished.end());
    bool changed = true;
    while (changed) {
      changed = false;
      for (auto *caller : finished) {
        DominatorTree dominance(*caller);
        for (auto &instruction : instructions(*caller)) {
          auto *call = dyn_cast<CallBase>(&instruction);
          auto *target = call ? call->getCalledFunction() : nullptr;
          if (!target || !finished.count(target) || dependent.count(target)) continue;
          bool reads = dependent.count(caller) || !call->getNextNode();
          if (!reads) for (auto &later : instructions(*caller)) {
            if (mayObserveStoredValue(later) && !isa<DbgInfoIntrinsic>(later) &&
                isPotentiallyReachable(call->getNextNode(), &later, nullptr, &dominance)) { reads = true;break; }
          }
          if (reads) { dependent.insert(target);changed = true; }
        }
      }
    }
    for (auto *target : dependent)
      if (auto *graph = definitions[target->getName().str()].getArray("blocks"))
        for (auto &block : *graph) if (auto *events = block.getAsObject()->getArray("events"))
          for (auto &event : *events) if (auto *write = event.getAsObject(); write && write->get("value_range"))
            (*write)["range_independent"] = false;
    json::Object bodies;
    for (auto &entry : definitions)
      bodies[SharedState && entry.first == function.getName() ? "$entry" : entry.first] = std::move(entry.second);
    json::Array unresolved;
    for (const auto &error : errors) unresolved.push_back(error);
    json::Object result{{"format", 1}, {"function", SharedState ? StringRef("$entry") : function.getName()},
        {"comparison", SharedState ? "shared-state" : "complete-source"},
        {"primitive_contracts", LinuxPrimitives ? "stock-linux" : "none"},
        {"target", module.getTargetTriple()}, {"data_layout", module.getDataLayoutStr()},
        {"complete", errors.empty()}, {"unresolved", std::move(unresolved)},
        {"definitions", std::move(bodies)}};
    if (!loadedStorage.empty()) {
      json::Object layouts;
      for (auto &entry : loadedStorage) layouts[entry.first] = entry.second;
      result["loaded_record_storage"] = std::move(layouts);
    }
    if (!chosenStorage.empty()) {
      json::Object layouts;
      for (auto &entry : chosenStorage) layouts[entry.first] = entry.second;
      result["record_choice_storage"] = std::move(layouts);
    }
    if (!declaredStorage.empty()) {
      json::Object layouts;
      for (auto &entry : declaredStorage) layouts[entry.first] = std::move(entry.second);
      result["source_pointer_storage"] = std::move(layouts);
    }
    if (!overlappingStorage.empty()) {
      json::Object layouts;
      for (auto &entry : overlappingStorage) layouts[entry.first] = std::move(entry.second);
      result["overlapping_storage"] = std::move(layouts);
    }
    if (!globalStorage.empty()) {
      json::Object globals;
      for (auto &entry : globalStorage) globals[entry.first] = std::move(entry.second);
      result["global_storage"] = std::move(globals);
    }
    if (!functionAddresses.empty()) {
      json::Object targets;
      for (auto &entry : functionAddresses) targets[entry.first] = std::move(entry.second);
      result["function_addresses"] = std::move(targets);
    }
    if (!qualifiedStorage.empty()) {
      json::Object declarations;
      for (auto &entry : qualifiedStorage) declarations[entry.first] = std::move(entry.second);
      result["source_type_qualifiers"] = std::move(declarations);
    }
    if (!scalarByteViews.empty()) {
      json::Object views;
      for (auto &entry:scalarByteViews) views[entry.first]=std::move(entry.second);
      result["source_scalar_byte_views"]=std::move(views);
    }
    if (!flexibleDeclarations.empty()) {
      json::Object declarations;
      for (auto &entry:flexibleDeclarations) declarations[entry.first]=std::move(entry.second);
      result["source_flexible_arrays"]=std::move(declarations);
    }
    return result;
  }
};

#include "../effects/inventory.h"

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(Input, diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  if (CodeData) {
    json::Object globals,functions,aliases;
    for (auto &alias:module->aliases()) {
      aliases[alias.getName()]=json::Object{{"type",codeType(alias.getValueType())},
          {"linkage",unsigned(alias.getLinkage())},{"target",codeConstant(alias.getAliasee())}};
    }
    for (auto &resolver:module->ifuncs()) {
      aliases[resolver.getName()]=json::Object{{"type",codeType(resolver.getValueType())},
          {"linkage",unsigned(resolver.getLinkage())},{"resolver",codeConstant(resolver.getResolver())}};
    }
    for (auto &global:module->globals()) {
      globals[global.getName()]=json::Object{{"type",codeType(global.getValueType())},
          {"declaration",global.isDeclaration()},{"constant",global.isConstant()},
          {"address_space",global.getAddressSpace()},{"alignment",global.getAlign().valueOrOne().value()},
          {"section",global.getSection()},{"linkage",unsigned(global.getLinkage())},
          {"thread_local",unsigned(global.getThreadLocalMode())},
          {"initializer",global.hasInitializer() ? codeConstant(global.getInitializer()) : ""}};
    }
    for (auto &function:*module) if (!function.isDeclaration()) {
      json::Array parameters;
      for (unsigned index=0;index<function.arg_size();++index) parameters.push_back(codeAttributes(function.getAttributes().getParamAttrs(index)));
      functions[function.getName()]=json::Object{{"type",codeType(function.getFunctionType())},
          {"attributes",codeAttributes(function.getAttributes().getFnAttrs())},
          {"return_attributes",codeAttributes(function.getAttributes().getRetAttrs())},{"parameter_attributes",std::move(parameters)},
          {"calling_convention",unsigned(function.getCallingConv())},
          {"linkage",unsigned(function.getLinkage())}};
    }
    std::error_code error;raw_fd_ostream output(Output,error);
    if (error) { errs()<<error.message()<<'\n';return 2; }
    output<<json::Value(json::Object{{"target",module->getTargetTriple()},
        {"data_layout",module->getDataLayoutStr()},{"module_assembly",module->getModuleInlineAsm()},
        {"globals",std::move(globals)},{"functions",std::move(functions)},{"aliases",std::move(aliases)}})<<'\n';
    return 0;
  }
  if (RecordChoices || LoadedRecords) {
    if (RecordChoices && LoadedRecords) { errs() << "select one source layout query\n";return 2; }
    Reader reader(*module);
    json::Array choices;
    unsigned functions = 0;
    for (auto &function : *module) {
      if (function.isDeclaration()) continue;
      ++functions;
      unsigned site = 0;
      for (auto &instruction : instructions(function)) {
        ++site;
        if (!instruction.getType()->isPointerTy()) continue;
        DIType *type = nullptr;
        if (LoadedRecords) {
          auto *load = dyn_cast<LoadInst>(&instruction);
          if (!load) continue;
          SmallPtrSet<const LoadInst *, 16> active;
          type = reader.loadedRecord(*load, active);
        } else {
          if (!isa<PHINode>(instruction) && !isa<SelectInst>(instruction)) continue;
          SmallPtrSet<const Value *, 32> active;
          DenseMap<const Value *, DIType *> known;
          type = reader.recordChoice(&instruction, active, known);
        }
        if (!type) continue;
        auto *record = cast<DICompositeType>(storageType(type));
        choices.push_back(json::Object{{"function", function.getName()}, {"instruction", site},
            {"operation", instruction.getOpcodeName()}, {"source_record", record->getName()},
            {"source_bits", record->getSizeInBits()}});
      }
    }
    std::error_code error;raw_fd_ostream output(Output, error);
    if (error) { errs() << error.message() << '\n';return 2; }
    output << json::Value(json::Object{{"functions", functions}, {LoadedRecords ? "loads" : "choices", std::move(choices)}}) << '\n';
    return 0;
  }
  if(Inventory) {
    if(!Root.empty() || SharedState || LinuxPrimitives) {
      errs()<<"--inventory is separate from per-export compatibility contracts\n";return 2;
    }
    std::error_code error;raw_fd_ostream output(Output,error);
    if(error){errs()<<error.message()<<'\n';return 2;}
    inventory(*module,output);return 0;
  }
  if(Root.empty()){errs()<<"--function or --inventory is required\n";return 2;}
  auto *function = module->getFunction(Root);
  if(!function)function=ebpfos::native_set::materializeNativeAlias(*module,Root);
  if (!function || function->isDeclaration()) { errs() << "source definition unavailable\n"; return 2; }
  Reader reader(*module);
  std::error_code error;
  raw_fd_ostream output(Output, error);
  if (error) { errs() << error.message() << '\n'; return 2; }
  output << json::Value(reader.report(*function)) << '\n';
  if (!MemoryDiagnostics.empty()) {
    raw_fd_ostream diagnostics(MemoryDiagnostics, error);
    if (error) { errs() << error.message() << '\n';return 2; }
    diagnostics << json::Value(std::move(reader.missingMemory)) << '\n';
  }
  if (!AssemblyDiagnostics.empty()) {
    raw_fd_ostream diagnostics(AssemblyDiagnostics, error);
    if (error) { errs() << error.message() << '\n';return 2; }
    diagnostics << json::Value(std::move(reader.assemblySites)) << '\n';
  }
  if (!AddressDiagnostics.empty()) {
    raw_fd_ostream diagnostics(AddressDiagnostics, error);
    if (error) { errs() << error.message() << '\n';return 2; }
    diagnostics << json::Value(std::move(reader.addressSites)) << '\n';
  }
  if (!UnionDiagnostics.empty()) {
    raw_fd_ostream diagnostics(UnionDiagnostics, error);
    if (error) { errs() << error.message() << '\n';return 2; }
    diagnostics << json::Value(std::move(reader.unionSites)) << '\n';
  }
  return 0;
}
