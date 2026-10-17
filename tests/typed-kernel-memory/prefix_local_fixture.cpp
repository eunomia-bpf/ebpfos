// SPDX-License-Identifier: GPL-2.0-only
// Adapt only the prototype's diagnostic transport to the product loop cut.
#define main unused_parser_fixture_main
#include "../../experiments/proto/archive/loops/integer-parser-verified-steps/shape.cpp"
#undef main

int main(int argc, char **argv) {
  if (argc != 4) return 2;
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) return 3;
  StringRef mode(argv[2]);
  auto *entry = module->getFunction("acpi_argument_entry");
  if (mode == "source") {
    entry->eraseFromParent();
    auto *source = module->getFunction("acpi_argument_step");
    source->setName("acpi_argument_source");
    for (StringRef name : {"probe_read", "probe_write"})
      module->getFunction(name)->deleteBody();
  } else if (mode == "entry" || mode == "step-entry") {
    if (entry) return 4;
    auto *selected = module->getFunction(mode == "entry" ?
        "acpi_argument_source.group" : "acpi_argument_source.step");
    auto *storage = module->getGlobalVariable("storage");
    if (!selected || !storage) return 5;
    auto *pointer = PointerType::getUnqual(context);
    entry = Function::Create(FunctionType::get(Type::getInt32Ty(context), {pointer}, false),
        GlobalValue::ExternalLinkage, "acpi_argument_entry", *module);
    entry->setSection("syscall");
    IRBuilder<> builder(BasicBlock::Create(context, "entry", entry));
    Value *record = builder.CreateConstGEP1_64(builder.getInt8Ty(), storage, 64);
    builder.CreateRet(builder.CreateTrunc(builder.CreateCall(selected, {storage, record}), builder.getInt32Ty()));
    scalarDebug(*module, *entry, true);
    auto *license = new GlobalVariable(*module, ArrayType::get(Type::getInt8Ty(context), 4),
        true, GlobalValue::ExternalLinkage, ConstantDataArray::getString(context, "GPL"),
        "acpi_argument_license");
    license->setSection("license");
  } else return 6;
  if (verifyModule(*module, &errs())) return 7;
  std::error_code error; raw_fd_ostream output(argv[3], error);
  if (error) return 8;
  WriteBitcodeToFile(*module, output); return 0;
}
