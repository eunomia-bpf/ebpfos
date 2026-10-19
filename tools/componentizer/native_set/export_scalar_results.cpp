// SPDX-License-Identifier: GPL-2.0-only
// Retain a native C body's complete two-register scalar result in checked
// caller-owned storage. No pointer capability enters this representation.
#include "declarations.h"
#include "scalar_result_layout.h"
#include "scalar_boundary.h"
#include "llvm/Analysis/ValueTracking.h"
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
using ebpfos::native_set::scalarResultInteger;
using ebpfos::native_set::scalarResultRecord;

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
// Clang can materialize a by-value record from separate integer formals.
// Debug scope identifies the source parameter; actual entry stores establish
// its complete representation. No omitted word or pointer is reconstructed.
static bool argumentDescriptions(Function &body, DITypeRefArray signature,
    SmallVectorImpl<DILocalVariable *> &variables,
    SmallVectorImpl<DIType *> &descriptions, SmallVectorImpl<unsigned> &origins,
    std::set<unsigned> &split) {
  auto *scope = body.getSubprogram();
  auto &layout = body.getParent()->getDataLayout();
  SmallVector<bool, 8> logical(signature.size(), false);
  auto assign = [&](Argument *argument, DILocalVariable *variable, DIType *type) {
    unsigned index = argument->getArgNo();
    if (variables[index] && (origins[index] != variable->getArg() - 1 ||
        descriptions[index] != type || variables[index]->getName() != variable->getName() ||
        variables[index]->getAnnotations().get() != variable->getAnnotations().get())) return false;
    variables[index] = variable; descriptions[index] = type;
    origins[index] = variable->getArg() - 1;
    logical[variable->getArg()] = true;
    return true;
  };
  for (Instruction &instruction : instructions(body)) {
    if (auto *value = dyn_cast<DbgValueInst>(&instruction); value && !isa<DbgAssignIntrinsic>(value)) {
      auto *variable = value->getVariable();
      auto *argument = value->getNumVariableLocationOps() == 1 ?
          dyn_cast<Argument>(value->getValue()) : nullptr;
      if (!argument || argument->getParent() != &body || variable->getScope() != scope ||
          !variable->getArg() || variable->getArg() >= signature.size() ||
          value->getExpression()->getNumElements()) continue;
      auto *type = dyn_cast_or_null<DIType>(signature[variable->getArg()]);
      if (variable->getType() != type ||
          (!pointer(type, argument->getType(), layout) && !scalarResultInteger(type, argument->getType()))) continue;
      if (!assign(argument, variable, type)) return false;
    }
    DILocalVariable *variable = nullptr; Value *address = nullptr;
    if (auto *declare = dyn_cast<DbgDeclareInst>(&instruction)) {
      if (declare->getExpression()->getNumElements()) continue;
      variable = declare->getVariable(); address = declare->getAddress();
    } else if (auto *assignment = dyn_cast<DbgAssignIntrinsic>(&instruction)) {
      if (assignment->getExpression()->getNumElements() ||
          assignment->getAddressExpression()->getNumElements()) continue;
      variable = assignment->getVariable(); address = assignment->getAddress();
    } else continue;
    auto *allocation = dyn_cast<AllocaInst>(address);
    if (!allocation || allocation->getParent() != &body.getEntryBlock() ||
        variable->getScope() != scope || !variable->getArg() ||
        variable->getArg() >= signature.size() ||
        !variable->getAnnotations().empty() || variable->getName().ends_with("__sz") ||
        variable->getName().ends_with("__szk") || allocation->isArrayAllocation()) continue;
    auto *type = dyn_cast_or_null<DIType>(signature[variable->getArg()]);
    auto *record = variable->getType() == type ?
        scalarResultRecord(type, allocation->getAllocatedType(), layout) : nullptr;
    if (!record) continue;
    if (split.count(variable->getArg() - 1)) return false;
    StoreInst *stores[2] = {}; Argument *words[2] = {};
    for (Instruction &entry : body.getEntryBlock()) {
      auto *store = dyn_cast<StoreInst>(&entry);
      if (!store || store->isVolatile() || store->isAtomic()) continue;
      int64_t offset = 0;
      if (GetPointerBaseWithConstantOffset(store->getPointerOperand(), offset, layout) != allocation ||
          (offset != 0 && offset != 8)) continue;
      unsigned field = offset / 8;
      if (stores[field]) continue;
      auto *argument = dyn_cast<Argument>(store->getValueOperand());
      if (!argument || argument->getParent() != &body || !argument->getType()->isIntegerTy(64)) return false;
      stores[field] = store; words[field] = argument;
    }
    if (!stores[0] || !stores[1] || words[0]->getArgNo() + 1 != words[1]->getArgNo()) return false;
    // Entry initialization must precede every observation of the record.
    SmallVector<Value *, 8> pending{allocation}; SmallPtrSet<Value *, 16> seen;
    while (!pending.empty()) {
      auto *value = pending.pop_back_val(); if (!seen.insert(value).second) continue;
      for (User *user : value->users()) {
        if (isa<GetElementPtrInst>(user) || isa<BitCastInst>(user)) {
          pending.push_back(cast<Value>(user)); continue;
        }
        auto *use = dyn_cast<Instruction>(user); if (!use) return false;
        if (isa<DbgInfoIntrinsic>(use) || use == stores[0] || use == stores[1]) continue;
        if (auto *intrinsic = dyn_cast<IntrinsicInst>(use); intrinsic && intrinsic->isLifetimeStartOrEnd()) continue;
        if (use->getParent() == &body.getEntryBlock() &&
            (!stores[0]->comesBefore(use) || !stores[1]->comesBefore(use))) return false;
      }
    }
    for (unsigned field = 0; field < 2; ++field) {
      auto *member = cast<DIDerivedType>(record->getElements()[field]);
      if (!assign(words[field], variable, member->getBaseType())) return false;
    }
    split.insert(variable->getArg() - 1);
  }
  for (unsigned i = 1; i < logical.size(); ++i) if (!logical[i]) return false;
  for (auto *variable : variables) if (!variable) return false;
  for (unsigned i = 1; i < origins.size(); ++i) if (origins[i] < origins[i - 1]) return false;
  return true;
}
int main(int argc, char **argv) {
  if (argc != 6) return 2;
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  auto list = ebpfos::native_set::read(argv[2]);
  StringRef selection(argv[3]);
  bool inferred=selection.consume_front("--scalar-interfaces=");
  std::ifstream requests(selection.str()); std::ofstream fragment(argv[5]);
  if (!requests || !fragment) return 1;
  DIBuilder debug(*module, true); json::Array rows; unsigned exported = 0; std::string name;
  while (std::getline(requests, name)) {
    if (name.empty()) continue;
    if(inferred) {
      auto *candidate=module->getFunction(name);
      std::string reason=list.sources.count(name)?"already declared; retain its existing contracts":
          !candidate?"no native source body":ebpfos::native_set::scalarBoundaryRefusal(*candidate,true);
      if(!reason.empty()) {
        rows.push_back(json::Object{{"function",name},{"status","refused"},{"reason",reason}});continue;
      }
      list.sources[name]=name;
      list.entries.emplace(name,ebpfos::native_set::Row{"NATIVE_FUNCTION",{name,name,"KF_DESTRUCTIVE"}});
    }
    auto mapping = list.sources.find(name);
    auto *body = mapping == list.sources.end() ? nullptr : module->getFunction(mapping->second);
    auto *scope = body ? body->getSubprogram() : nullptr;
    auto signature = scope && scope->getType() ? scope->getType()->getTypeArray() : DITypeRefArray();
    unsigned count = body ? body->arg_size() : 0;
    std::string reason;
    if (!body || body->isDeclaration()) reason = "missing declared native body";
    else if (body->getCallingConv() != CallingConv::C || body->isVarArg() || count > 4 ||
        body->hasFnAttribute(Attribute::Naked) || !signature.size() ||
        !scope->getAnnotations().empty()) reason = "requires complete ordinary C argument ABI";
    auto *record = reason.empty() ? scalarResultRecord(signature[0], body->getReturnType(), module->getDataLayout()) : nullptr;
    if (reason.empty() && !record) reason = "requires complete two-word scalar result";
    SmallVector<DILocalVariable *, 4> variables(count, nullptr);
    SmallVector<DIType *, 4> parameterDescriptions(count, nullptr);
    SmallVector<unsigned, 4> origins(count, 0);
    std::set<unsigned> split;
    if (reason.empty()) {
      if (!argumentDescriptions(*body, signature, variables, parameterDescriptions, origins, split))
        reason = "incomplete source argument mapping";
      for (Argument &arg : body->args()) {
        if (arg.hasByValAttr() || arg.hasStructRetAttr() || arg.hasInAllocaAttr() || arg.hasPreallocatedAttr() ||
            arg.hasAttribute(Attribute::ByRef) || arg.hasAttribute(Attribute::InReg) ||
            arg.hasAttribute(Attribute::Nest) || arg.hasAttribute(Attribute::SwiftSelf) ||
            arg.hasAttribute(Attribute::SwiftError)) reason = "unsupported parameter ABI attribute";
      }
    }
    for (const auto &contract : list.contracts)
      if (body && contract.arguments[0] == mapping->second) {
        unsigned index;
        if (StringRef(contract.arguments[1]).getAsInteger(10, index) ||
            index + 1 >= signature.size() || split.count(index))
          reason = "non-parameter contract cannot be retained";
      }
    json::Object row{{"function", name}, {"status", reason.empty() ? "exported" : "refused"}};
    if (!reason.empty()) { row["reason"] = reason; rows.push_back(std::move(row)); continue; }
    std::string target = "__ebpfos_native_result_" + mapping->second;
    if (module->getNamedValue(target)) { errs() << "export symbol collision\n"; return 1; }
    SmallVector<Type *, 5> arguments;
    SmallVector<Metadata *, 6> descriptions{nullptr};
    for (Argument &arg : body->args()) {
      arguments.push_back(arg.getType()); descriptions.push_back(parameterDescriptions[arg.getArgNo()]);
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
      arg.setName(original ? original->getName().str() +
          (split.count(origins[arg.getArgNo()]) ? "_word" + std::to_string(arg.getArgNo()) : "") : "__result");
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
        fragment << ", " << (i == 1 ? std::to_string(std::find(origins.begin(), origins.end(),
            std::stoul(contract.arguments[i])) - origins.begin()) :
          ((contract.macro == "NATIVE_ARG" || contract.macro == "NATIVE_POINTEE_TAG") && i == 2 ?
            formatv("{0}", json::Value(contract.arguments[i])).str() : contract.arguments[i]));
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
