// SPDX-License-Identifier: GPL-2.0-only
// Project optimized-away formals from retained private Linux bodies. The
// original body stays intact; the C entry copies its executable instructions.
#include "declarations.h"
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
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
using namespace llvm;
static bool registerType(DIType *type, Type *physical) {
  if (!type) return physical->isVoidTy();
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast<DIDerivedType>(type)) {
    if (derived->getTag() == dwarf::DW_TAG_pointer_type) return physical->isPointerTy();
    unsigned tag = derived->getTag();
    if (!seen.insert(type).second || (tag != dwarf::DW_TAG_typedef &&
        tag != dwarf::DW_TAG_const_type && tag != dwarf::DW_TAG_volatile_type)) return false;
    type = derived->getBaseType(); if (!type) return false;
  }
  if (auto *record = dyn_cast<DICompositeType>(type))
    return record->getTag() == dwarf::DW_TAG_enumeration_type &&
        record->getBaseType() && registerType(record->getBaseType(), physical);
  auto *basic = dyn_cast<DIBasicType>(type);
  if (!basic || !physical->isIntegerTy() || physical->getIntegerBitWidth() > 64) return false;
  unsigned encoding = basic->getEncoding();
  return (encoding == dwarf::DW_ATE_signed || encoding == dwarf::DW_ATE_unsigned ||
      encoding == dwarf::DW_ATE_signed_char || encoding == dwarf::DW_ATE_unsigned_char ||
      encoding == dwarf::DW_ATE_boolean) &&
      (basic->getSizeInBits() == physical->getIntegerBitWidth() ||
       (physical->isIntegerTy(1) && encoding == dwarf::DW_ATE_boolean));
}
// Clang describes a C _Bool register through an unsigned i1-to-byte debug
// conversion. It changes no executable bits: the native register is still i1.
static bool booleanDescription(DbgValueInst &value, Argument &argument) {
  if (!argument.getType()->isIntegerTy(1)) return false;
  auto operations = value.getExpression()->getElements();
  if (operations.size() != 7 || operations[0] != dwarf::DW_OP_LLVM_convert ||
      operations[1] != 1 || operations[2] != dwarf::DW_ATE_unsigned ||
      operations[3] != dwarf::DW_OP_LLVM_convert || operations[4] != 8 ||
      operations[5] != dwarf::DW_ATE_unsigned || operations[6] != dwarf::DW_OP_stack_value) return false;
  DIType *type = value.getVariable()->getType(); std::set<DIType *> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || (derived->getTag() != dwarf::DW_TAG_typedef &&
        derived->getTag() != dwarf::DW_TAG_const_type)) return false;
    type = derived->getBaseType();
  }
  auto *basic = dyn_cast_or_null<DIBasicType>(type);
  return basic && basic->getEncoding() == dwarf::DW_ATE_boolean && basic->getSizeInBits() == 8;
}
int main(int argc, char **argv) {
  if (argc != 6) { errs() << "usage: export-unused-formals MEMBER BASE_DEF FUNCTIONS OUTPUT_BC FRAGMENT\n"; return 2; }
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  auto list = ebpfos::native_set::read(argv[2]);
  std::ifstream names(argv[3]); std::ofstream definition(argv[5]);
  if (!names || !definition) return 1;
  DIBuilder debug(*module, true); json::Array rows; unsigned count = 0; std::string name;
  while (std::getline(names, name)) {
    if (name.empty()) continue;
    json::Object row{{"function", name}};
    auto refuse = [&](StringRef reason) { row["status"] = "refused"; row["reason"] = reason.str(); rows.push_back(std::move(row)); };
    auto binding = list.sources.find(name);
    auto *body = binding == list.sources.end() ? nullptr : module->getFunction(binding->second);
    if (!body || body->isDeclaration()) { refuse("no declared native body in member"); continue; }
    auto *scope = body->getSubprogram();
    if (!scope || !scope->getType() || body->isVarArg() || body->hasFnAttribute(Attribute::Naked) ||
        (body->getCallingConv() != CallingConv::C && body->getCallingConv() != CallingConv::Fast)) {
      refuse("unsupported native body or source prototype"); continue;
    }
    auto signature = scope->getType()->getTypeArray();
    SmallVector<Argument *, 8> live; SmallVector<DILocalVariable *, 8> variables(body->arg_size(), nullptr);
    bool valid = signature.size() && registerType(dyn_cast_or_null<DIType>(signature[0]), body->getReturnType());
    for (Argument &argument : body->args()) {
      bool used = false;
      for (User *user : argument.users()) if (!isa<DbgInfoIntrinsic>(user)) used = true;
      if (used) live.push_back(&argument);
      else for (Attribute attribute : body->getAttributes().getParamAttrs(argument.getArgNo()))
        if (attribute.isStringAttribute() || (attribute.getKindAsEnum() != Attribute::NoUndef && attribute.getKindAsEnum() != Attribute::NoCapture &&
            attribute.getKindAsEnum() != Attribute::ReadNone && attribute.getKindAsEnum() != Attribute::ReadOnly)) valid = false;
    }
    if (live.size() == body->arg_size() || live.size() > 5) { refuse("no unused formals or more than five live registers"); continue; }
    for (Instruction &instruction : instructions(*body)) if (auto *value = dyn_cast<DbgValueInst>(&instruction)) {
      auto *variable = value->getVariable();
      if (variable->getScope() != scope || !variable->getArg() || value->getNumVariableLocationOps() != 1) continue;
      auto *argument = dyn_cast<Argument>(value->getValue());
      if (!argument || argument->getParent() != body ||
          (!value->getExpression()->getElements().empty() && !booleanDescription(*value, *argument))) continue;
      auto *&previous = variables[argument->getArgNo()];
      if (previous && previous->getArg() != variable->getArg()) valid = false;
      previous = variable;
    }
    SmallVector<Type *, 8> parameterTypes; SmallVector<Metadata *, 8> sourceTypes{signature.size() ? signature[0] : nullptr};
    SmallVector<AttributeSet, 8> attributes; std::map<unsigned, unsigned> sourceToEntry;
    for (Argument *argument : live) {
      auto *variable = variables[argument->getArgNo()];
      if (!variable || variable->getArg() >= signature.size() ||
          !sourceToEntry.emplace(variable->getArg() - 1, parameterTypes.size()).second ||
          !registerType(dyn_cast_or_null<DIType>(signature[variable->getArg()]), argument->getType())) { valid = false; break; }
      parameterTypes.push_back(argument->getType()); sourceTypes.push_back(signature[variable->getArg()]);
      attributes.push_back(body->getAttributes().getParamAttrs(argument->getArgNo()));
    }
    // A source annotation is a contract even when optimization erased its
    // debug value. Never project an annotated missing formal out of the ABI.
    for (unsigned i = 1; i < signature.size(); ++i) if (!sourceToEntry.count(i - 1)) {
      auto *type = dyn_cast_or_null<DIType>(signature[i]); std::set<DIType *> seen;
      while (type && seen.insert(type).second) {
        if (auto *derived = dyn_cast<DIDerivedType>(type)) {
          if (!derived->getAnnotations().empty()) valid = false;
          type = derived->getBaseType();
        } else {
          if (auto *record = dyn_cast<DICompositeType>(type); record && !record->getAnnotations().empty()) valid = false;
          break;
        }
      }
    }
    for (Instruction &instruction : instructions(*body)) if (auto *value = dyn_cast<DbgValueInst>(&instruction)) {
      auto *variable = value->getVariable();
      if (variable->getScope() == scope && variable->getArg() &&
          !sourceToEntry.count(variable->getArg() - 1) && !variable->getAnnotations().empty()) valid = false;
    }
    for (const auto &contract : list.contracts) if (contract.arguments[0] == binding->second) {
      unsigned index;
      if (StringRef(contract.arguments[1]).getAsInteger(10, index) || !sourceToEntry.count(index)) valid = false;
    }
    if (!valid) { refuse("live source mapping, register type or removed-argument contract is unsupported"); continue; }
    std::string symbol = "__ebpfos_native_live_" + binding->second;
    if (module->getNamedValue(symbol)) { errs() << "export symbol collision\n"; return 1; }
    auto *entry = Function::Create(FunctionType::get(body->getReturnType(), parameterTypes, false),
        GlobalValue::ExternalLinkage, symbol, module.get());
    ValueToValueMapTy map;
    for (Argument &argument : body->args()) map[&argument] = PoisonValue::get(argument.getType());
    for (unsigned i = 0; i < live.size(); ++i) map[live[i]] = entry->getArg(i);
    SmallVector<ReturnInst *, 8> returns;
    CloneFunctionInto(entry, body, map, CloneFunctionChangeType::LocalChangesOnly, returns);
    stripDebugInfo(*entry);
    entry->setCallingConv(CallingConv::C);
    entry->setAttributes(AttributeList::get(context, body->getAttributes().getFnAttrs(),
        body->getAttributes().getRetAttrs(), attributes));
    entry->removeFnAttr(Attribute::AlwaysInline); entry->addFnAttr(Attribute::NoInline);
    auto *entryScope = debug.createFunction(scope->getScope(), symbol, symbol, scope->getFile(),
        scope->getLine(), debug.createSubroutineType(debug.getOrCreateTypeArray(sourceTypes)),
        scope->getScopeLine(), scope->getFlags(), DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized);
    entryScope->replaceUnit(scope->getUnit()); entry->setSubprogram(entryScope);
    auto *location = DILocation::get(context, scope->getLine(), 0, entryScope);
    for (Instruction &instruction : instructions(*entry)) instruction.setDebugLoc(location);
    SmallVector<Metadata *, 8> retained;
    for (unsigned i = 0; i < live.size(); ++i) {
      auto *original = variables[live[i]->getArgNo()]; entry->getArg(i)->setName(original->getName());
      auto *variable = DILocalVariable::get(context, entryScope, original->getName(), scope->getFile(), scope->getLine(),
          cast<DIType>(sourceTypes[i + 1]), i + 1, DINode::FlagArtificial, original->getAlignInBits(), original->getAnnotations());
      retained.push_back(variable);
      debug.insertDbgValueIntrinsic(entry->getArg(i), variable, debug.createExpression(), location, &*entry->getEntryBlock().getFirstInsertionPt());
    }
    entryScope->replaceRetainedNodes(debug.getOrCreateArray(retained)); appendToCompilerUsed(*module, {entry});
    auto registered = list.entries.find(binding->second);
    definition << "NATIVE_FUNCTION(" << name << ", " << symbol << ", " << registered->second.arguments.back() << ")\n";
    for (const auto &contract : list.contracts) if (contract.arguments[0] == binding->second) {
      unsigned index = std::stoul(contract.arguments[1]);
      definition << contract.macro << '(' << symbol << ", " << sourceToEntry.at(index);
      for (unsigned i = 2; i < contract.arguments.size(); ++i) definition << ", " <<
          (contract.macro == "NATIVE_ARG" || contract.macro == "NATIVE_POINTEE_TAG" ?
           formatv("{0}", json::Value(contract.arguments[i])).str() : contract.arguments[i]);
      definition << ")\n";
    }
    row["status"] = "exported"; row["native_symbol"] = symbol;
    row["original_arguments"] = body->arg_size(); row["live_arguments"] = live.size();
    rows.push_back(std::move(row)); ++count;
  }
  debug.finalize();
  if (verifyModule(*module, &errs())) return 1;
  std::error_code ec; raw_fd_ostream output(argv[4], ec); if (ec) return 1;
  WriteBitcodeToFile(*module, output);
  outs() << formatv("{0:2}\n", json::Value(json::Object{{"exported", count}, {"entries", std::move(rows)}}));
}
