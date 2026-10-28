// SPDX-License-Identifier: GPL-2.0-only
// Export the actual optimized Linux body through an ordinary C entry. No
// missing argument values or function bodies are reconstructed.
#include "declarations.h"
#include "debug_scalar_arguments.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/TargetParser/Triple.h"

#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <fstream>

using namespace llvm;

static bool registers(Type *type, bool result = false) {
  return (result && type->isVoidTy()) || type->isPointerTy() ||
         (type->isIntegerTy() && type->getIntegerBitWidth() <= 64);
}

static bool scalar(DIType *type) {
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second ||
        (derived->getTag() != dwarf::DW_TAG_typedef &&
         derived->getTag() != dwarf::DW_TAG_const_type)) return false;
    type = derived->getBaseType();
  }
  auto *basic = dyn_cast_or_null<DIBasicType>(type);
  return (basic && (basic->getEncoding() == dwarf::DW_ATE_signed ||
      basic->getEncoding() == dwarf::DW_ATE_unsigned || basic->getEncoding() == dwarf::DW_ATE_boolean ||
      basic->getEncoding() == dwarf::DW_ATE_signed_char || basic->getEncoding() == dwarf::DW_ATE_unsigned_char)) ||
      (isa_and_nonnull<DICompositeType>(type) && type->getTag() == dwarf::DW_TAG_enumeration_type);
}

// A missing logical pointer is not a physical pointer argument. Accept it
// only when the entry debug binding explicitly marks the whole value erased,
// with no source contract to discard. Every physical input is mapped below.
static bool erasedPointer(Function &body, unsigned index, DIType *type) {
  DIType *description = type;
  std::set<DIType *> seen;
  for (DIType *node = type; node && seen.insert(node).second;) {
    if (auto *derived = dyn_cast<DIDerivedType>(node)) {
      if (!derived->getAnnotations().empty()) return false;
      node = derived->getBaseType();
    } else {
      auto *record = dyn_cast<DICompositeType>(node);
      if (record && !record->getAnnotations().empty()) return false;
      break;
    }
  }
  seen.clear();
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !derived->getAnnotations().empty()) return false;
    if (derived->getTag() == dwarf::DW_TAG_pointer_type) {
      auto *record = dyn_cast_or_null<DICompositeType>(derived->getBaseType());
      if (derived->getSizeInBits() != 64 || (record && !record->getAnnotations().empty())) return false;
      bool found = false;
      for (Instruction &instruction : body.getEntryBlock()) {
        auto *value = isa<DbgAssignIntrinsic>(instruction) ? nullptr : dyn_cast<DbgValueInst>(&instruction);
        if (!value) {
          if (!isa<DbgInfoIntrinsic>(instruction) && !isa<AllocaInst>(instruction)) break;
          continue;
        }
        auto *variable = value->getVariable();
        if (variable->getScope() != body.getSubprogram() || variable->getArg() != index + 1) continue;
        if (variable->getType() != description || !variable->getAnnotations().empty() ||
            value->getNumVariableLocationOps() != 1 || value->getExpression()->getNumElements()) return false;
        auto *erased = dyn_cast_or_null<PoisonValue>(value->getValue());
        if (!erased || !erased->getType()->isPointerTy() || erased->getType()->getPointerAddressSpace()) return false;
        found = true;
      }
      return found;
    }
    if (derived->getTag() != dwarf::DW_TAG_typedef && derived->getTag() != dwarf::DW_TAG_const_type &&
        derived->getTag() != dwarf::DW_TAG_volatile_type) return false;
    type = derived->getBaseType();
  }
  return false;
}

static bool registerType(DIType *source, Type *physical) {
  if (!source) return physical->isVoidTy();
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast<DIDerivedType>(source)) {
    if (derived->getTag() == dwarf::DW_TAG_pointer_type)
      return physical->isPointerTy();
    if (!seen.insert(source).second ||
        (derived->getTag() != dwarf::DW_TAG_typedef &&
         derived->getTag() != dwarf::DW_TAG_const_type &&
         derived->getTag() != dwarf::DW_TAG_volatile_type)) return false;
    source = derived->getBaseType();
    if (!source) return false;
  }
  if (source->getTag() == dwarf::DW_TAG_enumeration_type) {
    auto *enumeration = dyn_cast<DICompositeType>(source);
    return enumeration && enumeration->getBaseType() && registerType(enumeration->getBaseType(), physical);
  }
  auto *basic = dyn_cast<DIBasicType>(source);
  return basic && physical->isIntegerTy() && scalar(basic) &&
      (physical->getIntegerBitWidth() == basic->getSizeInBits() ||
       (physical->isIntegerTy(1) && basic->getEncoding() == dwarf::DW_ATE_boolean));
}

// Recover only ordinary C register types for formals that IPO removed. The
// live-formal mapping and erased-pointer witnesses below remain mandatory.
static Type *sourceRegister(DIType *source, LLVMContext &context) {
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(source)) {
    if (!seen.insert(source).second || !derived->getAnnotations().empty()) return nullptr;
    if (derived->getTag() == dwarf::DW_TAG_pointer_type)
      return derived->getSizeInBits() == 64 ? PointerType::get(context, 0) : nullptr;
    if (derived->getTag() != dwarf::DW_TAG_typedef &&
        derived->getTag() != dwarf::DW_TAG_const_type &&
        derived->getTag() != dwarf::DW_TAG_volatile_type) return nullptr;
    source = derived->getBaseType();
  }
  if (auto *enumeration = dyn_cast_or_null<DICompositeType>(source))
    return enumeration->getTag() == dwarf::DW_TAG_enumeration_type ?
        sourceRegister(enumeration->getBaseType(), context) : nullptr;
  auto *basic = dyn_cast_or_null<DIBasicType>(source);
  if (!basic || !scalar(basic)) return nullptr;
  unsigned bits = basic->getEncoding() == dwarf::DW_ATE_boolean ? 1 : basic->getSizeInBits();
  return bits && bits <= 64 ? IntegerType::get(context, bits) : nullptr;
}

// Debug fragments must cover a complete source value in the same register
// bit positions. A fragment is not a license to recover an omitted field.
static Argument *registerSlice(Value *value, unsigned &offset, unsigned &width, unsigned depth = 0) {
  if (depth > 16 || !value->getType()->isIntegerTy()) return nullptr;
  width = value->getType()->getIntegerBitWidth();
  if (auto *arg = dyn_cast<Argument>(value)) { offset = 0; return arg; }
  if (auto *shift = dyn_cast<BinaryOperator>(value); shift && shift->getOpcode() == Instruction::LShr) {
    auto *count = dyn_cast<ConstantInt>(shift->getOperand(1)); unsigned prior;
    auto *arg = count ? registerSlice(shift->getOperand(0), offset, prior, depth + 1) : nullptr;
    if (!arg || count->getValue().uge(prior)) return nullptr;
    offset += count->getZExtValue(); width = prior - count->getZExtValue(); return arg;
  }
  if (auto *cast = dyn_cast<CastInst>(value); cast && cast->getOpcode() == Instruction::Trunc) {
    unsigned prior; auto *arg = registerSlice(cast->getOperand(0), offset, prior, depth + 1);
    if (!arg || width > prior) return nullptr;
    return arg;
  }
  return nullptr;
}

static bool registerFragment(DbgValueInst &value, Argument *&argument, uint64_t &mask) {
  auto *expression = value.getExpression();
  auto fragment = expression->getFragmentInfo();
  if (!fragment || !fragment->SizeInBits || fragment->OffsetInBits >= 64 ||
      fragment->SizeInBits > 64 - fragment->OffsetInBits) return false;
  auto operations = expression->getElements();
  // LLVM emits unsigned truncation conversions for scalar record fields.
  // Accept only that exact value-preserving low-bit extraction plus fragment.
  unsigned offset = 0, width = 0;
  argument = registerSlice(value.getValue(), offset, width);
  if (!argument || offset != fragment->OffsetInBits || width < fragment->SizeInBits) return false;
  if (operations.size() == 10) {
    if (operations[0] != dwarf::DW_OP_LLVM_convert || operations[1] != value.getValue()->getType()->getIntegerBitWidth() ||
        operations[2] != dwarf::DW_ATE_unsigned || operations[3] != dwarf::DW_OP_LLVM_convert ||
        operations[4] != fragment->SizeInBits || operations[5] != dwarf::DW_ATE_unsigned ||
        operations[6] != dwarf::DW_OP_stack_value) return false;
  } else if (operations.size() != 3) return false;
  unsigned end = operations.size() - 3;
  if (operations[end] != dwarf::DW_OP_LLVM_fragment || operations[end + 1] != fragment->OffsetInBits ||
      operations[end + 2] != fragment->SizeInBits) return false;
  mask = fragment->SizeInBits == 64 ? ~uint64_t(0) :
      ((uint64_t(1) << fragment->SizeInBits) - 1) << fragment->OffsetInBits;
  return true;
}

int main(int argc, char **argv) {
  if (argc != 6) {
    errs() << "usage: export-body-abi NATIVE_MEMBER BASE_DEF --source-interfaces=FILE OUTPUT_BC DEFINITION_FRAGMENT\n";
    return 2;
  }
  LLVMContext context; SMDiagnostic error;
  auto native = parseIRFile(argv[1], error, context);
  if (!native) { error.print("export-body-abi", errs()); return 1; }
  auto list = ebpfos::native_set::read(argv[2]);
  SmallVector<std::string, 32> requests;
  StringRef selection(argv[3]);
  if (!selection.consume_front("--source-interfaces=")) return 2;
  std::ifstream names(selection.str());
  if (!names) return 1;
  std::string name;
  while (std::getline(names, name)) if (!name.empty()) requests.push_back(name);
  std::ofstream definition(argv[5]);
  if (!definition) return 1;
  DIBuilder debug(*native, true);
  unsigned exported = 0; json::Array rows;
  for (auto &name : requests) {
    auto binding = list.sources.find(name);
    if (binding == list.sources.end()) {
      rows.push_back(json::Object{{"function", name}, {"status", "refused"}, {"reason", "no declared native binding"}}); continue;
    }
    auto *body = native->getFunction(binding->second);
    if (!body || body->isDeclaration()) {
      rows.push_back(json::Object{{"function", name}, {"status", "refused"}, {"reason", "no native body in member"}}); continue;
    }
    json::Object row{{"function", name}, {"native_body", binding->second}};
    auto refuse = [&](StringRef reason) { row["status"] = "refused"; row["reason"] = reason.str(); };
    if (body->getSection().starts_with(".init") ||
        body->getSection().starts_with(".exit") || body->getSection().starts_with(".meminit") ||
        body->getSection().starts_with(".memexit") || body->getSection().starts_with(".discard")) {
      refuse("source body has an expiring lifetime"); rows.push_back(std::move(row)); continue;
    }
    auto *scope = body->getSubprogram();
    SmallVector<DILocalVariable *, 8> variables(body->arg_size(), nullptr);
    SmallVector<uint64_t, 8> fragments(body->arg_size(), 0);
    bool mapping = scope && scope->getType();
    if (mapping) for (Instruction &instruction : instructions(*body))
      if (auto *value = dyn_cast<DbgValueInst>(&instruction)) {
        auto *variable = value->getVariable();
        if (variable->getScope() != scope || !variable->getArg() ||
            value->getNumVariableLocationOps() != 1 || !value->getValue()) continue;
        auto *argument = dyn_cast<Argument>(value->getValue()); uint64_t mask = ~uint64_t(0);
        if (!value->getExpression()->getElements().empty()) {
          if (!(argument && ebpfos::native_set::booleanDescription(*value, *argument)) &&
              (!native->getDataLayout().isLittleEndian() || !registerFragment(*value, argument, mask))) continue;
        }
        if (!argument || argument->getParent() != body) continue;
        auto *&previous = variables[argument->getArgNo()];
        if (previous && previous->getArg() != variable->getArg()) mapping = false;
        previous = variable;
        fragments[argument->getArgNo()] |= mask;
      }
    auto signature = mapping ? scope->getType()->getTypeArray() : DITypeRefArray();
    std::set<unsigned> live;
    SmallVector<Metadata *, 8> types;
    if (mapping && signature.size()) {
      types.push_back(signature[0]);
      for (unsigned i = 0; i < variables.size(); ++i) {
        auto *variable = variables[i];
        if (!variable || variable->getArg() >= signature.size()) { mapping = false; break; }
        unsigned index = variable->getArg() - 1;
        bool unique = live.insert(index).second;
        if (!unique || variable->getType() != signature[index + 1]) mapping = false;
        types.push_back(signature[index + 1]);
      }
      for (Argument &argument : body->args()) if (argument.getType()->isIntegerTy()) {
        unsigned bits = argument.getType()->getIntegerBitWidth();
        uint64_t mask = bits >= 64 ? ~uint64_t(0) : (uint64_t(1) << bits) - 1;
        mapping &= (fragments[argument.getArgNo()] & mask) == mask;
      }
    } else mapping = false;
    bool dropped = mapping;
    bool droppedPointer = false;
    if (dropped) for (unsigned i = 1; i < signature.size(); ++i) if (!live.count(i - 1)) {
      auto *type = dyn_cast_or_null<DIType>(signature[i]);
      if (scalar(type)) continue;
      if (!erasedPointer(*body, i - 1, type)) dropped = false;
      else droppedPointer = true;
    }
    bool abi = !body->isVarArg() && (body->getCallingConv() == CallingConv::Fast ||
        body->getCallingConv() == CallingConv::C) &&
        body->arg_size() <= 5 && registers(body->getReturnType(), true);
    for (Argument &arg : body->args()) abi &= registers(arg.getType());
    if (mapping) {
      abi &= registerType(dyn_cast_or_null<DIType>(types[0]), body->getReturnType());
      for (Argument &arg : body->args())
        abi &= registerType(dyn_cast_or_null<DIType>(types[arg.getArgNo() + 1]), arg.getType());
    }
    if (body->getCallingConv() == CallingConv::C && signature.size() == body->arg_size() + 1) {
      abi &= !body->getAddressSpace() && !body->hasPrefixData() &&
          !body->hasPrologueData() && !body->hasPersonalityFn();
      for (unsigned index = 0; index < variables.size(); ++index)
        mapping &= variables[index] && variables[index]->getArg() == index + 1;
    }
    bool contracts = true;
    if (droppedPointer && (StringRef(list.entries.at(binding->second).arguments.back()).contains("KF_ACQUIRE") ||
        StringRef(list.entries.at(binding->second).arguments.back()).contains("KF_RELEASE"))) contracts = false;
    if (!mapping || !dropped)
      refuse("no complete live-formal mapping with supported erased inputs");
    else if (!abi || body->hasFnAttribute(Attribute::Naked)) refuse("unsupported physical C export ABI");
    else if (!contracts) refuse("erased or ambiguous contracted formal");
    else {
      // Keep every source slot, including unused inputs. Clone the original
      // instructions and map their live SSA inputs to those slots; no erased
      // input is filled with a constant or a manufactured pointer.
      Triple target(native->getTargetTriple());
      SmallVector<Type *, 8> parameters(signature.size() - 1, nullptr);
      SmallVector<Metadata *, 8> descriptions(signature.begin(), signature.end());
      SmallVector<AttributeSet, 8> attributes(parameters.size());
      bool valid = target.getArch() == Triple::x86_64 && target.isOSLinux() &&
          native->getDataLayout().isLittleEndian() &&
          native->getDataLayout().getPointerSizeInBits() == 64 &&
          !native->getDataLayout().isNonIntegralAddressSpace(0) &&
          parameters.size() <= 5 &&
          !body->hasFnAttribute(Attribute::AllocSize) && scope->getAnnotations().empty();
      for (DINode *node : scope->getRetainedNodes())
        if (auto *variable = dyn_cast<DILocalVariable>(node))
          valid &= variable->getAnnotations().empty();
      // Kfuncs also encode argument contracts in formal-name suffixes, such
      // as __sz and __ign. This flag-only mode does not translate those
      // contracts into its new source slots or manufacture ignored inputs.
      auto plainFormal = [&](DILocalVariable *variable) {
        if (variable->getScope() == scope && variable->isParameter())
          valid &= variable->getAnnotations().empty() && !variable->getName().contains("__");
      };
      for (DINode *node : scope->getRetainedNodes())
        if (auto *variable = dyn_cast<DILocalVariable>(node)) plainFormal(variable);
      for (Instruction &instruction : instructions(*body))
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) plainFormal(value->getVariable());
      for (Argument &argument : body->args()) {
        unsigned slot = variables[argument.getArgNo()]->getArg() - 1;
        parameters[slot] = argument.getType();
        descriptions[slot + 1] = types[argument.getArgNo() + 1];
        attributes[slot] = body->getAttributes().getParamAttrs(argument.getArgNo());
      }
      descriptions[0] = types[0];
      for (unsigned slot = 0; slot < parameters.size(); ++slot)
        if (!parameters[slot]) parameters[slot] = sourceRegister(
            dyn_cast_or_null<DIType>(signature[slot + 1]), context);
      for (Type *parameter : parameters) valid &= parameter && registers(parameter);
      for (const auto &contract : list.contracts)
        if (contract.arguments[0] == binding->second) valid = false;
      // This export keeps source slots and does not translate argument contracts.
      for (unsigned index = 0; index <= body->arg_size(); ++index)
        for (Attribute attribute : body->getAttributes().getAttributes(index))
          if (attribute.hasAttribute(Attribute::ByVal) || attribute.hasAttribute(Attribute::ByRef) ||
              attribute.hasAttribute(Attribute::StructRet) || attribute.hasAttribute(Attribute::InReg) ||
              attribute.hasAttribute(Attribute::InAlloca) || attribute.hasAttribute(Attribute::Preallocated) ||
              attribute.hasAttribute(Attribute::Nest) || attribute.hasAttribute(Attribute::SwiftSelf) ||
              attribute.hasAttribute(Attribute::SwiftError) || attribute.hasAttribute(Attribute::SwiftAsync)) valid = false;
      if (!valid) { refuse("unsupported complete source register interface"); rows.push_back(std::move(row)); continue; }
      std::string exportedName = "__ebpfos_native_source_abi_" + name;
      if (native->getNamedValue(exportedName)) { errs() << "export symbol collision\n"; return 1; }
      auto *entry = Function::Create(FunctionType::get(body->getReturnType(), parameters, false),
          GlobalValue::ExternalLinkage, exportedName, native.get());
      ValueToValueMapTy values;
      for (Argument &argument : body->args())
        values[&argument] = entry->getArg(variables[argument.getArgNo()]->getArg() - 1);
      SmallVector<ReturnInst *, 8> returns;
      CloneFunctionInto(entry, body, values, CloneFunctionChangeType::LocalChangesOnly, returns);
      stripDebugInfo(*entry);
      entry->setCallingConv(CallingConv::C);
      entry->setAttributes(AttributeList::get(context, body->getAttributes().getFnAttrs(),
          body->getAttributes().getRetAttrs(), attributes));
      entry->removeFnAttr(Attribute::AlwaysInline); entry->addFnAttr(Attribute::NoInline);
      auto *prototype = debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions));
      auto *entryScope = debug.createFunction(scope->getScope(), exportedName, exportedName,
          scope->getFile(), scope->getLine(), prototype, scope->getScopeLine(), scope->getFlags(),
          DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized,
          nullptr, nullptr, nullptr, scope->getAnnotations());
      entryScope->replaceUnit(scope->getUnit()); entry->setSubprogram(entryScope);
      auto *location = DILocation::get(context, scope->getLine(), 0, entryScope);
      for (Instruction &instruction : instructions(*entry)) instruction.setDebugLoc(location);
      SmallVector<Metadata *, 8> formals;
      for (Argument &argument : entry->args()) {
        auto *variable = debug.createParameterVariable(entryScope,
            "arg" + std::to_string(argument.getArgNo()), argument.getArgNo() + 1,
            scope->getFile(), scope->getLine(), cast<DIType>(descriptions[argument.getArgNo() + 1]), true);
        formals.push_back(variable);
        debug.insertDbgValueIntrinsic(&argument, variable, debug.createExpression(), location,
            &*entry->getEntryBlock().getFirstInsertionPt());
      }
      entryScope->replaceRetainedNodes(debug.getOrCreateArray(formals));
      appendToCompilerUsed(*native, {entry});
      definition << "NATIVE_FUNCTION(" << exportedName << ", " << exportedName << ", "
          << list.entries.at(binding->second).arguments.back() << ")\n";
      row["status"] = "exported"; row["native_symbol"] = exportedName;
      row["physical_arguments"] = entry->arg_size(); row["source_arguments"] = parameters.size();
      ++exported;
    }
    rows.push_back(std::move(row));
  }
  debug.finalize();
  if (verifyModule(*native, &errs())) return 1;
  std::error_code ec; raw_fd_ostream output(argv[4], ec, sys::fs::OF_None);
  if (ec) return 1;
  WriteBitcodeToFile(*native, output);
  outs() << formatv("{0:2}\n", json::Value(json::Object{{"exported", exported}, {"entries", std::move(rows)}}));
}
