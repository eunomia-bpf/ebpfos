// SPDX-License-Identifier: GPL-2.0-only
// Read the physical native entries after LTO. This is an inventory, not a
// registration decision: debug information alone does not prove an ABI.
#include "declarations.h"
#include "native_entry_convention.h"
#include "integer_record_result.h"
#include "../btf_image.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;
static std::string sourcePath(const DIFile *file) {
  if (!file) return {};
  SmallString<256> path;
  if (!sys::path::is_absolute(file->getFilename())) path = file->getDirectory();
  sys::path::append(path, file->getFilename()); sys::path::remove_dots(path, true);
  return path.str().str();
}
int main(int argc, char **argv) {
  if (argc != 3 && argc != 4) {
    errs() << "usage: native-abi-inventory POST_LTO_IR NATIVE_SET [IMAGE_BTF]\n";
    return 2;
  }
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  std::unique_ptr<ebpfos::BTF> image;
  if (argc == 4) {
    image = std::make_unique<ebpfos::BTF>(argv[3]);
    if (!image->data) { errs() << image->error << '\n'; return 1; }
  }
  json::Array entries;
  for (const auto &[name, declaration] : ebpfos::native_set::read(argv[2]).entries) {
    json::Object row{{"native_symbol", name}};
    auto *function = module->getFunction(name);
    if (image) {
      auto ids = image->find(BTF_KIND_FUNC, name);
      if (ids.size() == 1) {
        auto *prototype = image->type(image->type(ids.front())->type);
        if (prototype && btf_is_func_proto(prototype)) {
          row["BTF_arguments"] = int64_t(btf_vlen(prototype));
          row["integer_record_result_bits"] = int64_t(
              ebpfos::native_set::integerRecordResultBits(image->data, prototype->type));
          if (function)
            row["integer_record_result_matches_physical"] =
                ebpfos::native_set::integerRecordResult(image->data,
                    function->getReturnType(), prototype->type);
          if (function)
            row["BTF_arity_matches_physical"] = btf_vlen(prototype) == function->arg_size();
        }
      }
    }
    if (!function || function->isDeclaration()) {
      row["status"] = "no native IR body";
    } else {
      std::string prototype; raw_string_ostream text(prototype);
      function->getFunctionType()->print(text);
      row["physical_type"] = text.str();
      row["calling_convention"] = int64_t(function->getCallingConv());
      row["physical_arguments"] = int64_t(function->arg_size());
      auto *scope = function->getSubprogram();
      if (scope) {
        row["source_name"] = scope->getName().str();
        row["source_file"] = sourcePath(scope->getFile());
        row["source_line"] = int64_t(scope->getLine());
        row["source_unit"] = sourcePath(scope->getUnit() ? scope->getUnit()->getFile() : nullptr);
        if (scope->getType())
          row["source_arguments"] = int64_t(scope->getType()->getTypeArray().size()) - 1;
      }
      bool sourceRegisters = ebpfos::native_set::NativeEntryConvention::sourceSignature(*function);
      row["source_register_layout"] = sourceRegisters;
      row["status"] = function->getCallingConv() != CallingConv::C ?
          "non-C calling convention" : !sourceRegisters ?
          "source register layout not established" : "source C registers";
    }
    entries.push_back(std::move(row));
  }
  outs() << formatv("{0:2}\n", json::Value(std::move(entries)));
}
