// SPDX-License-Identifier: GPL-2.0-only
#include "image_nonnull_assembly.h"
#include "image_nonnull_arguments.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/DIBuilder.h"
#include <cstdio>
#include <cstdlib>
using namespace llvm;
static unsigned cases;
static void test(StringRef name, StringRef text, bool moduleAsm, bool local,
                 bool infer, bool target, bool unresolved = false,
                 InlineAsm::AsmDialect dialect = InlineAsm::AD_ATT,
                 StringRef constraints = "", StringRef sourceName = "", bool llvmAlias = false) {
  LLVMContext context;Module module("source asm callers",context);
  module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *pointer = PointerType::get(context,0);
  auto *sink = Function::Create(FunctionType::get(Type::getVoidTy(context),{pointer},false),
      local ? GlobalValue::InternalLinkage : GlobalValue::ExternalLinkage,"sink",module);
  IRBuilder<> body(BasicBlock::Create(context,"entry",sink));body.CreateRetVoid();
  if (llvmAlias) GlobalAlias::create(sink->getValueType(),0,GlobalValue::InternalLinkage,"alias",sink,&module);
  if (!sourceName.empty()) {
    module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    DIBuilder debug(module);
    auto *file = debug.createFile("source.c",".");
    debug.createCompileUnit(dwarf::DW_LANG_C,file,"control",false,"",0);
    auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray({}));
    auto *scope = debug.createFunction(file,sourceName,"",file,1,type,1,DINode::FlagZero,DISubprogram::SPFlagDefinition);
    sink->setSubprogram(scope);debug.finalize();
  }
  auto *object = new GlobalVariable(module,Type::getInt64Ty(context),false,
      GlobalValue::ExternalLinkage,body.getInt64(0),"g");
  auto *root = Function::Create(FunctionType::get(Type::getVoidTy(context),false),
      GlobalValue::ExternalLinkage,"root",module);
  IRBuilder<> caller(BasicBlock::Create(context,"entry",root));caller.CreateCall(sink,{object});
  if (moduleAsm) module.setModuleInlineAsm(text);
  else caller.CreateCall(InlineAsm::get(FunctionType::get(Type::getVoidTy(context),false),
      text,constraints,true,false,dialect));
  caller.CreateRetVoid();
  auto assembly = ebpfos::collectImageNonnullAssembly(module);
  ebpfos::ImageNonnullOptions options;options.completeImage = true;
  options.openCallers = [&](const Function &fn) {return assembly.opens(fn);};
  auto result = ebpfos::inferImageNonnullArguments(module,options);
  bool observed = sink->getAttributes().hasParamAttr(0,ebpfos::InferredNonnullAttribute);
  if (observed != infer || bool(assembly.targets.count("sink")) != target ||
      assembly.openExportedScope != unresolved || verifyModule(module,&errs())) {
    errs() << "mismatch " << name << " inferred=" << observed << " target=" << assembly.targets.count("sink")
           << " scope=" << assembly.openExportedScope << '\n';std::exit(1);
  }
  if (!infer && result.arguments[0].reason != "open-physical-callers") std::exit(2);
  ++cases;
}
int main() {
  test("empty barrier","",false,true,true,false);
  test("ordinary instruction","nop",false,true,true,false);
  test("literal call","call sink",false,true,false,true);
  test("literal tail jump","jmp sink",false,true,false,true);
  test("conditional transfer","je sink",false,true,false,true);
  test("PLT relocation","call sink@PLT",false,true,false,true);
  test("intel call","call sink",false,true,false,true,false,InlineAsm::AD_Intel);
  test("materialized address","leaq sink(%rip), %rax",false,true,false,true);
  test("inline pointer data",".quad sink",false,true,false,true,true);
  test("module pointer data",".data\n.quad sink",true,true,false,true);
  test("module symbol difference",".data\n.long sink - .",true,true,false,true);
  test("module symbol unary",".data\n.quad -sink",true,true,false,true);
  test("module alias",".data\n.set alias, sink\n.quad alias",true,true,false,true);
  test("inline alias",".set alias, sink\ncall alias",false,true,false,true);
  test("weak alias",".data\n.weakref alias, sink\n.quad alias",true,true,false,true);
  test("symbol version",".data\n.symver sink, alias@VERSION\n.quad alias",true,true,false,true);
  test("module export directive",".globl sink",true,true,false,true);
  test("module source name definition","sink:\nretq",true,true,false,true);
  test("quoted text not a reference",".data\n.asciz \"sink\"",true,true,true,false);
  test("comment not a reference","# call sink\nnop",false,true,true,false);
  test("local label call","1: nop\ncall 1b",false,true,true,false);
  test("raw instruction bytes",".byte 0xff, 0xd0",false,false,false,false,true);
  test("raw instruction values",".short 0xd0ff",false,false,false,false,true);
  test("data bytes are not instructions",".data\n.byte 0xff, 0xd0",true,false,true,false);
  test("unresolved indirect inline","call *%rax",false,false,false,false,true);
  test("unresolved indirect module","call *%rax",true,false,false,false,true);
  test("failed inline parser","this_is_not_an_opcode",false,false,false,false,true);
  test("failed module parser",".this_is_not_a_directive",true,false,false,false,true);
  test("failed operand binding","nop",false,false,false,false,true,InlineAsm::AD_ATT,"~{not_a_register}");
  test("source symbol after LTO rename","call source_sink",false,true,false,false,false,InlineAsm::AD_ATT,"","source_sink");
  test("LLVM alias literal use","call alias",false,true,false,true,false,InlineAsm::AD_ATT,"","",true);
  std::printf("IMAGE_NONNULL_ASSEMBLY cases=%u literal_call_and_address_uses_closed=1\n",cases);
}
