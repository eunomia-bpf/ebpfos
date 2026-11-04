// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_local_bits.h"
#include "writable_scalar_arguments.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
using namespace llvm;
int main() {
  unsigned checks = 0;
  for (unsigned bits : {8u, 16u, 32u, 64u}) for (unsigned form = 0; form < 4; ++form) {
    LLVMContext context;
    Module module("local-write-footprint", context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    DIBuilder debug(module);
    auto *file = debug.createFile("local-write-control.c", ".");
    debug.createCompileUnit(dwarf::DW_LANG_C, file, "test", false, "", 0);
    auto *scalar = debug.createBasicType("word", form == 1 ? bits / 2 : bits, dwarf::DW_ATE_unsigned);
    DIType *pointee = scalar;
    if (form == 2) pointee = debug.createQualifiedType(dwarf::DW_TAG_const_type, scalar);
    auto *pointer = debug.createPointerType(pointee, 64);
    auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr, pointer}));
    auto *scope = debug.createFunction(file, "update", "update", file, 1, signature,
        1, DINode::FlagZero, DISubprogram::SPFlagDefinition);
    auto *function = Function::Create(FunctionType::get(Type::getVoidTy(context),
        {PointerType::getUnqual(context)}, false), GlobalValue::ExternalLinkage, "update", module);
    function->setSubprogram(scope);
    MDTuple *annotations = nullptr;
    if (form == 3) annotations = debug.getOrCreateArray({MDNode::get(context, {
        MDString::get(context, "btf_decl_tag"), MDString::get(context, "owner")})}).get();
    debug.createParameterVariable(scope, "p", 1, file, 1, pointer, true, DINode::FlagZero, annotations);
    function->getArg(0)->addAttr(Attribute::getWithAlignment(context, Align(bits / 8)));
    auto *word = IntegerType::get(context, bits);
    module.getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(MDNode::get(context, {
        MDString::get(context, "local_or" + std::to_string(bits)),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context), 123))}));
    IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
    auto *type = FunctionType::get(builder.getVoidTy(), {builder.getPtrTy(), word, builder.getPtrTy()}, false);
    std::string suffix = bits == 8 ? "b" : bits == 16 ? "w" : bits == 32 ? "l" : "q";
    auto *assembly = InlineAsm::get(type, "or" + suffix + " $1,$0", "=*m,i,*m,~{memory},~{flags}", true);
    auto *call = builder.CreateCall(type, assembly,
        {function->getArg(0), ConstantInt::get(word, 1), function->getArg(0)});
    call->addParamAttr(0, Attribute::get(context, Attribute::ElementType, word));
    call->addParamAttr(2, Attribute::get(context, Attribute::ElementType, word));
    builder.CreateRetVoid();
    debug.finalize();
    if (!x86_effects::lowerLocalBits(*call)) return 1;
    auto *source = ebpfos::scalarArgumentSource(*function->getArg(0));
    if (ebpfos::writableScalarArgument(*function->getArg(0), source) != (form == 0)) return 2;
    ++checks;
    for (auto &instruction : function->getEntryBlock()) if (auto *operation = dyn_cast<CallInst>(&instruction)) {
      auto access = ebpfos::koperationMemoryAccess(*operation, operation->getArgOperandUse(0));
      if (!access || access->bytes != bits / 8 || !access->writes) return 3;
      ++checks;
    }
    if (verifyModule(module, &errs())) return 4;
  }
  outs() << "LOCAL_WRITE_FOOTPRINT_CHECKS " << checks << " exact widths, undersized/const/owned exclusions\n";
}
