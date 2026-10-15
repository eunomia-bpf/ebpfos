// SPDX-License-Identifier: GPL-2.0-only
// One ignored-result ABI family; host controls are separate from KVM evidence.
#include "scalar_result_calls.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
using namespace llvm;

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  SmallVector<StringRef, 20> labels = {"signed", "unsigned", "boolean", "saved_prototype", "fastcc",
      "missing_prototype", "original_void", "wrong_result_width", "pointer_result", "wrong_argument",
      "address_taken", "musttail", "operand_bundle", "wrong_call_convention", "byval", "metadata",
      "raw_pointer", "saved_pointer", "acquired_pointer", "wrong_pointer_width", "pointer_address_space",
      "annotated_pointer", "pointer_to_integer", "pointer_wrong_argument"};
  unsigned controls = 0;
  for (StringRef label : labels) {
    LLVMContext context;
    Module module("ignored-result", context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    module.setTargetTriple("x86_64-unknown-linux-gnu");
    module.addModuleFlag(Module::Warning, "Debug Info Version", DEBUG_METADATA_VERSION);
    auto *word = Type::getInt64Ty(context); auto *pointer = PointerType::getUnqual(context);
    auto *type = FunctionType::get(Type::getVoidTy(context), {word, pointer}, false);
    auto *source = Function::Create(type, GlobalValue::ExternalLinkage, "operation", module);
    if (label == "fastcc") source->setCallingConv(CallingConv::Fast);
    if (label == "byval") source->addParamAttr(1, Attribute::getWithByValType(context, word));
    DIBuilder debug(module); auto *file = debug.createFile("ignored-result.c", ".");
    auto *unit = debug.createCompileUnit(dwarf::DW_LANG_C, file, "control", true, "", 0);
    bool boolean = label == "boolean";
    bool pointerResult = label.contains("pointer") && label != "pointer_result";
    auto *result = debug.createBasicType(boolean ? "_Bool" : label == "unsigned" ? "unsigned int" : "int",
        boolean ? 8 : 32, boolean ? dwarf::DW_ATE_boolean : label == "unsigned" ? dwarf::DW_ATE_unsigned : dwarf::DW_ATE_signed);
    auto *integer = debug.createBasicType("unsigned long", 64, dwarf::DW_ATE_unsigned);
    DIType *logicalResult = result;
    if (pointerResult) {
      SmallVector<Metadata *, 1> annotations;
      if (label == "annotated_pointer") annotations.push_back(MDNode::get(context,
          {MDString::get(context, "btf_type_tag"), MDString::get(context, "result-contract")}));
      logicalResult = debug.createPointerType(integer, label == "wrong_pointer_width" ? 32 : 64,
          0, label == "pointer_address_space" ? std::optional<unsigned>(1) : std::nullopt, "",
          annotations.empty() ? DINodeArray() : debug.getOrCreateArray(annotations));
    }
    auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray({
        label == "original_void" ? nullptr : logicalResult, integer, debug.createPointerType(integer, 64)}));
    if (label != "missing_prototype") {
      if (label == "saved_prototype" || label == "saved_pointer")
        source->setMetadata("ebpfos.source.value-abi", MDNode::get(context, {signature}));
      else source->setSubprogram(debug.createFunction(unit, "operation", "operation", file, 1,
          signature, 1, DINode::FlagZero, DISubprogram::SPFlagZero));
    }
    source->setMetadata("test.source", MDNode::get(context, MDString::get(context, "kept")));
    source->addParamAttr(1, Attribute::NoCapture);
    auto *ownerType = label == "musttail" ? type : FunctionType::get(word, {word, pointer}, false);
    auto *owner = Function::Create(ownerType, GlobalValue::ExternalLinkage, "lowered", module);
    IRBuilder<> builder(BasicBlock::Create(context, "entry", owner));
    SmallVector<Value *, 2> values{owner->getArg(0), owner->getArg(1)};
    SmallVector<OperandBundleDef, 1> bundles;
    if (label == "operand_bundle") bundles.emplace_back("deopt", ArrayRef<Value *>({owner->getArg(0)}));
    auto *call = builder.CreateCall(source, values, bundles);
    call->setCallingConv(label == "wrong_call_convention" ? CallingConv::Fast : source->getCallingConv());
    call->setAttributes(source->getAttributes());
    call->setMetadata("test.call", MDNode::get(context, MDString::get(context, "kept")));
    if (label == "musttail") { call->setTailCallKind(CallInst::TCK_MustTail); builder.CreateRetVoid(); }
    else builder.CreateRet(builder.CreateLoad(word, owner->getArg(1)));
    if (label == "address_taken") new GlobalVariable(module, pointer, false,
        GlobalValue::ExternalLinkage, source, "stored");
    debug.finalize();
    if (label == "signed" || label == "raw_pointer") {
      std::error_code error; raw_fd_ostream input(std::string(argv[1]) + "/extraction-input.bc", error);
      if (error) return 1; WriteBitcodeToFile(module, input);
    }

    btf *image = btf__new_empty();
    int nativeWord = btf__add_int(image, "unsigned long", 8, 0);
    int nativePointer = btf__add_ptr(image, nativeWord);
    int nativeResult = btf__add_int(image, boolean ? "_Bool" : label == "unsigned" ? "unsigned int" : "int",
        label == "wrong_result_width" ? 8 : boolean ? 1 : 4,
        boolean ? BTF_INT_BOOL : label == "unsigned" ? 0 : BTF_INT_SIGNED);
    int prototype = btf__add_func_proto(image, label == "pointer_result" ||
        (pointerResult && label != "pointer_to_integer") ? nativePointer : nativeResult);
    btf__add_func_param(image, "x", label == "wrong_argument" || label == "pointer_wrong_argument" ? nativeResult : nativeWord);
    btf__add_func_param(image, "state", nativePointer);
    btf__add_func(image, "operation", BTF_FUNC_GLOBAL, prototype);
    unsigned bytes; const void *data = btf__raw_data(image, &bytes);
    std::string path = std::string(argv[1]) + "/" + label.str() + ".btf";
    std::ofstream out(path, std::ios::binary); out.write(static_cast<const char *>(data), bytes); out.close();
    btf__free(image);
    ebpfos::ImageTypes types(path.c_str(), module.getDataLayout());
    ebpfos::native_set::List list; list.sources["operation"] = "operation";
    list.entries["operation"] = {"NATIVE_FUNCTION", {"operation", "operation",
        label == "acquired_pointer" ? "KF_ACQUIRE" : "0"}};
    auto match = [](ebpfos::ImageTypes &types, Type *value, unsigned id) {
      auto *type = types.image.type(types.image.strip(id));
      return type && ((value->isPointerTy() && btf_is_ptr(type)) ||
          (value->isIntegerTy() && btf_is_int(type) &&
           value->getIntegerBitWidth() == (btf_int_encoding(type) & BTF_INT_BOOL ? 1 : type->size * 8)));
    };
    unsigned changed = ebpfos::native_set::bindScalarResultCalls(module, list, types, match, match);
    bool expected = label == "signed" || label == "unsigned" || label == "boolean" ||
        label == "saved_prototype" || label == "fastcc" || label == "metadata" ||
        label == "raw_pointer" || label == "saved_pointer";
    if (bool(changed) != expected || verifyModule(module, &errs())) {
      errs() << "failed " << label << " changed=" << changed << '\n'; return 1;
    }
    if (expected) {
      auto *entry = module.getFunction("operation");
      if (!entry || !(pointerResult ? entry->getReturnType()->isPointerTy() :
              entry->getReturnType()->isIntegerTy(boolean ? 1 : 32)) ||
          !entry->getMetadata("test.source") || !entry->hasParamAttribute(1, Attribute::NoCapture)) return 1;
      unsigned found = 0;
      for (auto &block : *owner) for (auto &instruction : block)
        if (auto *restored = dyn_cast<CallInst>(&instruction)) {
          if (restored->getCalledFunction() != entry || !restored->use_empty() ||
              !restored->getMetadata("test.call") ||
              restored->getCallingConv() != entry->getCallingConv()) return 1;
          ++found;
        }
      if (found != 1) return 1;
      if (label == "signed" || label == "raw_pointer") {
        std::error_code error; raw_fd_ostream bitcode(std::string(argv[1]) +
            (pointerResult ? "/pointer-lowered.bc" : "/lowered.bc"), error);
        if (error) return 1; WriteBitcodeToFile(module, bitcode);
      }
    }
    outs() << label << ',' << (expected ? "restored" : "refused") << '\n'; ++controls;
  }
  errs() << controls << " controls passed\n";
}
