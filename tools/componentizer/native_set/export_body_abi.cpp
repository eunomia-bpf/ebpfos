// SPDX-License-Identifier: GPL-2.0-only
// Export the actual optimized Linux body through an ordinary C entry. No
// missing argument values or function bodies are reconstructed.
#include "declarations.h"

#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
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

int main(int argc, char **argv) {
  if (argc != 6) {
    errs() << "usage: export-body-abi NATIVE_MEMBER BASE_DEF FUNCTIONS OUTPUT_BC DEFINITION_FRAGMENT\n";
    return 2;
  }
  LLVMContext context; SMDiagnostic error;
  auto native = parseIRFile(argv[1], error, context);
  if (!native) { error.print("export-body-abi", errs()); return 1; }
  auto list = ebpfos::native_set::read(argv[2]);
  std::ifstream names(argv[3]); std::ofstream definition(argv[5]);
  if (!names || !definition) return 1;
  DIBuilder debug(*native, true);
  std::string name; unsigned exported = 0; json::Array rows;
  while (std::getline(names, name)) {
    if (name.empty()) continue;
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
    auto *scope = body->getSubprogram();
    SmallVector<DILocalVariable *, 8> variables(body->arg_size(), nullptr);
    bool mapping = scope && scope->getType();
    if (mapping) for (Instruction &instruction : instructions(*body))
      if (auto *value = dyn_cast<DbgValueInst>(&instruction)) {
        auto *variable = value->getVariable();
        if (variable->getScope() != scope || !variable->getArg() ||
            !value->getExpression()->getElements().empty() || value->getNumVariableLocationOps() != 1) continue;
        auto *argument = dyn_cast<Argument>(value->getValue());
        if (!argument || argument->getParent() != body) continue;
        auto *&previous = variables[argument->getArgNo()];
        if (previous && previous->getArg() != variable->getArg()) mapping = false;
        previous = variable;
      }
    auto signature = mapping ? scope->getType()->getTypeArray() : DITypeRefArray();
    std::set<unsigned> live;
    SmallVector<Metadata *, 8> types;
    if (mapping && signature.size()) {
      types.push_back(signature[0]);
      for (auto *variable : variables) {
        if (!variable || variable->getArg() >= signature.size() ||
            !live.insert(variable->getArg() - 1).second) { mapping = false; break; }
        types.push_back(signature[variable->getArg()]);
      }
    } else mapping = false;
    bool droppedScalar = mapping && signature.size() > body->arg_size() + 1;
    if (droppedScalar) for (unsigned i = 1; i < signature.size(); ++i)
      if (!live.count(i - 1) && !scalar(dyn_cast_or_null<DIType>(signature[i]))) droppedScalar = false;
    bool abi = !body->isVarArg() && body->getCallingConv() == CallingConv::Fast &&
        body->arg_size() <= 5 && registers(body->getReturnType(), true);
    for (Argument &arg : body->args()) abi &= registers(arg.getType());
    if (mapping) {
      abi &= registerType(dyn_cast_or_null<DIType>(types[0]), body->getReturnType());
      for (Argument &arg : body->args())
        abi &= registerType(dyn_cast_or_null<DIType>(types[arg.getArgNo() + 1]), arg.getType());
    }
    bool contracts = true;
    for (const auto &contract : list.contracts) if (contract.arguments[0] == binding->second) {
      unsigned index;
      if (StringRef(contract.arguments[1]).getAsInteger(10, index) || !live.count(index)) contracts = false;
    }
    if (!mapping || !droppedScalar) refuse("no complete live-formal mapping with only erased scalar formals");
    else if (!abi || body->hasFnAttribute(Attribute::Naked)) refuse("unsupported physical C export ABI");
    else if (!contracts) refuse("erased or ambiguous contracted formal");
    else {
      std::string exportedName = "__ebpfos_native_abi_" + binding->second;
      if (native->getNamedValue(exportedName)) { errs() << "export symbol collision\n"; return 1; }
      auto *entry = Function::Create(body->getFunctionType(), GlobalValue::ExternalLinkage, exportedName, native.get());
      entry->setCallingConv(CallingConv::C); entry->setAttributes(body->getAttributes());
      entry->removeFnAttr(Attribute::AlwaysInline); entry->addFnAttr(Attribute::NoInline);
      auto *prototype = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
      auto *entryScope = debug.createFunction(scope->getScope(), exportedName, exportedName,
          scope->getFile(), scope->getLine(), prototype, scope->getScopeLine(), scope->getFlags(),
          DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized);
      entryScope->replaceUnit(scope->getUnit()); entry->setSubprogram(entryScope);
      IRBuilder<> builder(BasicBlock::Create(context, "entry", entry));
      auto *location = DILocation::get(context, scope->getLine(), 0, entryScope);
      builder.SetCurrentDebugLocation(location);
      SmallVector<Value *, 8> arguments; SmallVector<Metadata *, 8> parameters;
      for (Argument &arg : entry->args()) {
        auto *original = variables[arg.getArgNo()]; arg.setName(original->getName()); arguments.push_back(&arg);
        auto *variable = DILocalVariable::get(context, entryScope, original->getName(), scope->getFile(),
            scope->getLine(), cast<DIType>(types[arg.getArgNo() + 1]), arg.getArgNo() + 1,
            DINode::FlagArtificial, original->getAlignInBits(), original->getAnnotations());
        parameters.push_back(variable);
        debug.insertDbgValueIntrinsic(&arg, variable, debug.createExpression(), location, builder.GetInsertBlock());
      }
      entryScope->replaceRetainedNodes(debug.getOrCreateArray(parameters));
      auto *call = builder.CreateCall(body, arguments); call->setCallingConv(body->getCallingConv());
      call->setAttributes(body->getAttributes());
      if (entry->getReturnType()->isVoidTy()) builder.CreateRetVoid(); else builder.CreateRet(call);
      appendToCompilerUsed(*native, {entry});
      auto registered = list.entries.find(binding->second);
      std::string flags = registered->second.arguments.back();
      definition << "NATIVE_FUNCTION(" << name << ", " << exportedName << ", " << flags << ")\n";
      for (const auto &contract : list.contracts) if (contract.arguments[0] == binding->second) {
        unsigned originalIndex = std::stoul(contract.arguments[1]), newIndex = 0;
        while (variables[newIndex]->getArg() - 1 != originalIndex) ++newIndex;
        definition << contract.macro << '(' << exportedName << ", " << newIndex;
        for (unsigned i = 2; i < contract.arguments.size(); ++i)
          definition << ", " << (contract.macro == "NATIVE_ARG" || contract.macro == "NATIVE_POINTEE_TAG" ?
              formatv("{0}", json::Value(contract.arguments[i])).str() : contract.arguments[i]);
        definition << ")\n";
      }
      row["status"] = "exported"; row["native_symbol"] = exportedName;
      row["physical_arguments"] = body->arg_size(); row["source_arguments"] = signature.size() - 1; ++exported;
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
