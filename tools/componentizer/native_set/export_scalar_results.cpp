// SPDX-License-Identifier: GPL-2.0-only
// Retain a native C body's complete two-register scalar result in checked
// caller-owned storage. No pointer capability enters this representation.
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
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
using namespace llvm;

static DIType *unqualified(DIType *type) {
  std::set<DIType *> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !derived->getAnnotations().empty() ||
        (derived->getTag() != dwarf::DW_TAG_typedef &&
         derived->getTag() != dwarf::DW_TAG_const_type &&
         derived->getTag() != dwarf::DW_TAG_volatile_type)) return nullptr;
    type = derived->getBaseType();
  }
  return type;
}
static bool scalar(DIType *source, Type *physical) {
  auto *basic = dyn_cast_or_null<DIBasicType>(unqualified(source));
  return basic && physical->isIntegerTy(basic->getSizeInBits()) &&
      (basic->getEncoding() == dwarf::DW_ATE_signed ||
       basic->getEncoding() == dwarf::DW_ATE_unsigned);
}
static bool pointer(DIType *source, Type *physical, const DataLayout &layout) {
  std::set<DIType *> seen;
  while (auto *type = dyn_cast_or_null<DIDerivedType>(source)) {
    if (!seen.insert(source).second) return false;
    if (type->getTag() == dwarf::DW_TAG_pointer_type)
      return physical->isPointerTy() && !physical->getPointerAddressSpace() &&
          type->getSizeInBits() == layout.getPointerSizeInBits();
    if (!type->getAnnotations().empty() ||
        (type->getTag() != dwarf::DW_TAG_typedef && type->getTag() != dwarf::DW_TAG_const_type &&
         type->getTag() != dwarf::DW_TAG_volatile_type)) return false;
    source = type->getBaseType();
  }
  return false;
}
static DICompositeType *resultRecord(DIType *source, Type *physical,
                                     const DataLayout &layout) {
  auto *record = dyn_cast_or_null<DICompositeType>(unqualified(source));
  auto *storage = dyn_cast<StructType>(physical);
  if (!record || record->isForwardDecl() || !record->getAnnotations().empty() ||
      record->getTag() != dwarf::DW_TAG_structure_type || record->getSizeInBits() != 128 ||
      !storage || storage->isOpaque() || storage->isPacked() || storage->getNumElements() != 2 ||
      layout.getTypeAllocSize(storage) != 16 || record->getElements().size() != 2) return nullptr;
  for (unsigned i = 0; i < 2; ++i) {
    auto *member = dyn_cast<DIDerivedType>(record->getElements()[i]);
    if (!member || member->getTag() != dwarf::DW_TAG_member || member->isStaticMember() ||
        member->isBitField() || !member->getAnnotations().empty() ||
        member->getOffsetInBits() != i * 64 || member->getSizeInBits() != 64 ||
        !storage->getElementType(i)->isIntegerTy(64) ||
        !scalar(member->getBaseType(), storage->getElementType(i))) return nullptr;
  }
  return record;
}
int main(int argc, char **argv) {
  if (argc != 6) return 2;
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  auto list = ebpfos::native_set::read(argv[2]);
  std::ifstream requests(argv[3]); std::ofstream fragment(argv[5]);
  if (!requests || !fragment) return 1;
  DIBuilder debug(*module, true); json::Array rows; unsigned exported = 0; std::string name;
  while (std::getline(requests, name)) {
    if (name.empty()) continue;
    auto mapping = list.sources.find(name);
    auto *body = mapping == list.sources.end() ? nullptr : module->getFunction(mapping->second);
    auto *scope = body ? body->getSubprogram() : nullptr;
    auto signature = scope && scope->getType() ? scope->getType()->getTypeArray() : DITypeRefArray();
    unsigned count = body ? body->arg_size() : 0;
    std::string reason;
    if (!body || body->isDeclaration()) reason = "missing declared native body";
    else if (body->getCallingConv() != CallingConv::C || body->isVarArg() || count > 4 ||
        body->hasFnAttribute(Attribute::Naked) || signature.size() != count + 1 ||
        !scope->getAnnotations().empty()) reason = "requires complete ordinary C argument ABI";
    auto *record = reason.empty() ? resultRecord(signature[0], body->getReturnType(), module->getDataLayout()) : nullptr;
    if (reason.empty() && !record) reason = "requires complete two-word scalar result";
    SmallVector<DILocalVariable *, 4> variables(count, nullptr);
    if (reason.empty()) {
      for (Instruction &instruction : instructions(body))
        if (auto *value = dyn_cast<DbgValueInst>(&instruction)) {
          auto *variable = value->getVariable();
          auto *arg = value->getNumVariableLocationOps() == 1 ? dyn_cast<Argument>(value->getValue()) : nullptr;
          if (!arg || arg->getParent() != body || variable->getScope() != scope ||
              variable->getArg() != arg->getArgNo() + 1 || value->getExpression()->getNumElements()) continue;
          auto *&prior = variables[arg->getArgNo()];
          if (prior && (prior->getType() != variable->getType() || prior->getName() != variable->getName()))
            reason = "ambiguous source argument";
          prior = variable;
        }
      for (Argument &arg : body->args()) {
        auto *variable = variables[arg.getArgNo()];
        auto *type = signature[arg.getArgNo() + 1];
        if (!variable || variable->getType() != type ||
            (!pointer(type, arg.getType(), module->getDataLayout()) && !scalar(type, arg.getType())))
          reason = "incomplete source argument mapping";
        if (arg.hasByValAttr() || arg.hasStructRetAttr() || arg.hasInAllocaAttr() || arg.hasPreallocatedAttr() ||
            arg.hasAttribute(Attribute::ByRef) || arg.hasAttribute(Attribute::InReg) ||
            arg.hasAttribute(Attribute::Nest) || arg.hasAttribute(Attribute::SwiftSelf) ||
            arg.hasAttribute(Attribute::SwiftError)) reason = "unsupported parameter ABI attribute";
      }
    }
    for (const auto &contract : list.contracts)
      if (body && contract.arguments[0] == mapping->second) {
        unsigned index;
        if (StringRef(contract.arguments[1]).getAsInteger(10, index) || index >= count)
          reason = "non-parameter contract cannot be retained";
      }
    json::Object row{{"function", name}, {"status", reason.empty() ? "exported" : "refused"}};
    if (!reason.empty()) { row["reason"] = reason; rows.push_back(std::move(row)); continue; }
    std::string target = "__ebpfos_native_result_" + mapping->second;
    if (module->getNamedValue(target)) { errs() << "export symbol collision\n"; return 1; }
    SmallVector<Type *, 5> arguments;
    SmallVector<Metadata *, 6> descriptions{nullptr};
    for (Argument &arg : body->args()) {
      arguments.push_back(arg.getType()); descriptions.push_back(signature[arg.getArgNo() + 1]);
    }
    arguments.push_back(PointerType::get(context, 0));
    descriptions.push_back(debug.createPointerType(record, module->getDataLayout().getPointerSizeInBits()));
    auto *entry = Function::Create(FunctionType::get(Type::getVoidTy(context), arguments, false),
        GlobalValue::ExternalLinkage, target, module.get());
    entry->setCallingConv(CallingConv::C);
    AttrBuilder attributes(context, body->getAttributes().getFnAttrs());
    attributes.removeAttribute(Attribute::Memory).removeAttribute(Attribute::AllocSize)
        .removeAttribute(Attribute::AlwaysInline).removeAttribute(Attribute::Speculatable);
    entry->setAttributes(AttributeList::get(context, AttributeSet::get(context, attributes), {}, {}));
    entry->addFnAttr(Attribute::NoInline);
    for (unsigned i = 0; i < count; ++i)
      for (auto attribute : body->getAttributes().getParamAttrs(i)) entry->addParamAttr(i, attribute);
    auto *entryScope = debug.createFunction(scope->getScope(), target, target, scope->getFile(), scope->getLine(),
        debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions)), scope->getScopeLine(), scope->getFlags(),
        DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized);
    entryScope->replaceUnit(scope->getUnit()); entry->setSubprogram(entryScope);
    IRBuilder<> builder(BasicBlock::Create(context, "body", entry));
    auto *location = DILocation::get(context, scope->getLine(), 0, entryScope); builder.SetCurrentDebugLocation(location);
    SmallVector<Value *, 4> inputs; SmallVector<Metadata *, 5> retained;
    for (Argument &arg : entry->args()) {
      auto *original = arg.getArgNo() < count ? variables[arg.getArgNo()] : nullptr;
      arg.setName(original ? original->getName() : "__result");
      auto *variable = DILocalVariable::get(context, entryScope, arg.getName(), scope->getFile(), scope->getLine(),
          cast<DIType>(descriptions[arg.getArgNo() + 1]), arg.getArgNo() + 1, DINode::FlagArtificial, 0,
          original ? original->getAnnotations() : DINodeArray());
      retained.push_back(variable);
      debug.insertDbgValueIntrinsic(&arg, variable, debug.createExpression(), location, builder.GetInsertBlock());
      if (original) inputs.push_back(&arg);
    }
    entryScope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    auto *call = builder.CreateCall(body, inputs); call->setCallingConv(body->getCallingConv());
    call->setAttributes(body->getAttributes()); builder.CreateStore(call, entry->getArg(count)); builder.CreateRetVoid();
    appendToCompilerUsed(*module, {entry});
    fragment << "NATIVE_FUNCTION(" << name << ", " << target << ", " << list.entries.at(mapping->second).arguments.back() << ")\n";
    for (const auto &contract : list.contracts) if (contract.arguments[0] == mapping->second) {
      fragment << contract.macro << '(' << target;
      for (unsigned i = 1; i < contract.arguments.size(); ++i)
        fragment << ", " << ((contract.macro == "NATIVE_ARG" || contract.macro == "NATIVE_POINTEE_TAG") && i == 2 ?
            formatv("{0}", json::Value(contract.arguments[i])).str() : contract.arguments[i]);
      fragment << ")\n";
    }
    row["native_symbol"] = target; rows.push_back(std::move(row)); ++exported;
  }
  debug.finalize(); if (verifyModule(*module, &errs())) return 1;
  // Refused inputs need no duplicate of the original native IR.
  if (exported) {
    std::error_code errorCode; raw_fd_ostream output(argv[4], errorCode, sys::fs::OF_None);
    if (errorCode) return 1; WriteBitcodeToFile(*module, output);
  }
  outs() << formatv("{0:2}\n", json::Value(json::Object{{"exported", exported}, {"entries", std::move(rows)}}));
}
