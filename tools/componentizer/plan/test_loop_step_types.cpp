// SPDX-License-Identifier: GPL-2.0-only
// Inspect the actual resumable implementation's LLVM and emitted BTF ABI.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <cstring>

using namespace llvm;

int main(int argc, char **argv) {
  if (argc == 4 && std::strcmp(argv[1], "--scope-pointer-types") == 0) {
    // Native BTF recovery can describe a parameter type in its source
    // subprogram's scope. Model that observed graph with LLVM metadata APIs.
    LLVMContext context;
    SMDiagnostic error;
    auto module = parseIRFile(argv[2], error, context);
    if (!module) return 2;
    for (Function &function : *module) {
      auto *scope = function.getSubprogram();
      if (function.isDeclaration() || !scope || !scope->getType()) continue;
      ValueToValueMapTy mapping;
      mapping.MD()[scope] = TrackingMDRef(scope);
      if (auto *units = module->getNamedMetadata("llvm.dbg.cu"))
        for (auto *unit : units->operands()) mapping.MD()[unit] = TrackingMDRef(unit);
      for (DIType *type : scope->getType()->getTypeArray())
        if (auto *pointer = dyn_cast_or_null<DIDerivedType>(type);
            pointer && pointer->getTag() == dwarf::DW_TAG_pointer_type) {
          auto *local = DIDerivedType::get(context, pointer->getTag(), pointer->getName(),
              pointer->getFile(), pointer->getLine(), scope, pointer->getBaseType(),
              pointer->getSizeInBits(), pointer->getAlignInBits(), pointer->getOffsetInBits(),
              pointer->getDWARFAddressSpace(), pointer->getFlags(), pointer->getExtraData(),
              pointer->getAnnotations());
          mapping.MD()[pointer] = TrackingMDRef(local);
        }
      scope->replaceType(cast<DISubroutineType>(MapMetadata(scope->getType(), mapping)));
      SmallVector<Metadata *> retained;
      for (DINode *node : scope->getRetainedNodes()) retained.push_back(MapMetadata(node, mapping));
      scope->replaceRetainedNodes(MDTuple::get(context, retained));
      for (auto &argument : function.args()) mapping[&argument] = &argument;
      for (auto &block : function) {
        mapping[&block] = &block;
        for (auto &instruction : block) mapping[&instruction] = &instruction;
      }
      for (auto &instruction : instructions(function))
        RemapInstruction(&instruction, mapping, RF_IgnoreMissingLocals);
    }
    std::error_code status;
    raw_fd_ostream output(argv[3], status);
    if (status) return 2;
    WriteBitcodeToFile(*module, output);
    return 0;
  }
  if (argc != 3) return 2;
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  auto *btf = btf__parse(argv[2], nullptr);
  if (!module || libbpf_get_error(btf)) return 2;
  unsigned checked = 0;
  for (Function &function : *module) {
    if (!function.getMetadata("ebpfos.component.implementation")) continue;
    auto fail = [&](StringRef message) {
      errs() << function.getName() << ": " << message << '\n';
      btf__free(btf);
      return 1;
    };
    auto *scope = function.getSubprogram();
    if (!function.hasLocalLinkage() || !scope || !scope->isLocalToUnit())
      return fail("private implementation has global debug linkage");
    if (scope->getName() != function.getName() || !scope->getType() ||
        scope->getType()->getTypeArray().size() != function.arg_size() + 1)
      return fail("debug signature differs from implementation ABI");
    auto types = scope->getType()->getTypeArray();
    SmallVector<bool> described(function.arg_size(), false);
    for (DINode *node : scope->getRetainedNodes()) {
      auto *variable = dyn_cast<DILocalVariable>(node);
      if (!variable || !variable->getArg()) continue;
      unsigned index = variable->getArg();
      if (variable->getScope() != scope || index > function.arg_size() ||
          variable->getType() != types[index]) {
        errs() << "parameter " << variable->getName() << " index " << index
               << " owner " << variable->getScope()->getSubprogram()->getName()
               << " scope=" << (variable->getScope() == scope)
               << " type=" << (index <= function.arg_size() && variable->getType() == types[index])
               << '\n';
        return fail("retained parameter lost its owning scope or type");
      }
      described[index - 1] = true;
    }
    if (!llvm::all_of(described, [](bool value) { return value; }))
      return fail("implementation parameter is undescribed");
    bool pendingValue = false;
    for (Instruction &instruction : instructions(function))
      if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) {
        auto *variable = value->getVariable();
        if (variable->getArg() != function.arg_size()) continue;
        pendingValue |= variable->getScope() == scope &&
            value->getExpression()->getNumElements() == 0 &&
            value->getNumVariableLocationOps() == 1 &&
            value->getVariableLocationOp(0) == function.getArg(function.arg_size() - 1);
      }
    if (!pendingValue) return fail("continuation pointer has no whole-value description");
    int id = btf__find_by_name_kind(btf, function.getName().str().c_str(), BTF_KIND_FUNC);
    if (id <= 0) return fail("implementation absent from emitted BTF");
    auto *nativeFunction = btf__type_by_id(btf, id);
    auto *prototype = btf__type_by_id(btf, nativeFunction->type);
    if (btf_vlen(nativeFunction) != BTF_FUNC_STATIC || !btf_is_func_proto(prototype) ||
        btf_vlen(prototype) != function.arg_size())
      return fail("BTF linkage or parameter count differs from implementation ABI");
    for (unsigned i = 0; i < function.arg_size(); ++i) {
      const char *name = btf__name_by_offset(btf, btf_params(prototype)[i].name_off);
      if (!name || !*name) return fail("BTF parameter is unnamed");
      for (const char *next = name; *next; ++next)
        if (!((*next >= 'a' && *next <= 'z') || (*next >= 'A' && *next <= 'Z') ||
              *next == '_' || (next != name && *next >= '0' && *next <= '9')))
          return fail("BTF parameter name is not a C identifier");
      auto *type = btf__type_by_id(btf, btf_params(prototype)[i].type);
      if (function.getArg(i)->getType()->isPointerTy() && !btf_is_ptr(type))
        return fail("pointer parameter emitted as a non-pointer");
    }
    ++checked;
  }
  btf__free(btf);
  if (!checked) return 2;
  outs() << "loop-step LLVM/BTF signatures checked: " << checked << '\n';
  return 0;
}
