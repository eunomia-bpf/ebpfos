// SPDX-License-Identifier: GPL-2.0-only
// Fixed C entries contain the original GP-variadic body. The image's ordinary
// BTF/linker tools provide their callable prototypes.
#include "variadic_word_calls.h"
#include "inline_variadic_bodies.h"
#include "../idioms/native_varargs.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/TargetParser/Triple.h"
#include <filesystem>
#include <fstream>

using namespace llvm;
using namespace ebpfos::native_set;
static std::unique_ptr<Module> load(StringRef path, LLVMContext &context) {
  SMDiagnostic error; auto module = parseIRFile(path, error, context);
  if (!module) { error.print("variadic-word-entries", errs()); exit(1); }
  return module;
}
static void save(Module &module, StringRef path) {
  if (verifyModule(module, &errs())) report_fatal_error("invalid variadic word module");
  std::error_code error; raw_fd_ostream output(path, error);
  if (error) report_fatal_error(Twine(error.message())); WriteBitcodeToFile(module, output);
}
int main(int argc, char **argv) {
  if (argc == 4 && StringRef(argv[1]) == "prepare") {
    LLVMContext context; auto module = load(argv[2], context);
    ebpfos::specializeDirectNativeVarargs(*module);
    ebpfos::lowerNativeVarargs(*module); save(*module, argv[3]); return 0;
  }
  if (argc == 4 && (StringRef(argv[1]) == "inventory" || StringRef(argv[1]) == "inventory-literal" ||
                    StringRef(argv[1]) == "inventory-module")) {
    json::Array rows;
    auto inspect = [&](const std::filesystem::path &path) {
      LLVMContext context; auto module = load(path.string(), context);
      for (Function &function : *module) for (BasicBlock &block : function)
        for (Instruction &instruction : block) if (auto *call = dyn_cast<CallInst>(&instruction)) {
          auto *callee = call->getCalledFunction();
          if (!callee || (!callee->hasFnAttribute("ebpfos.varargs") && !callee->isVarArg())) continue;
          auto words = recoverVariadicWords(*call, StringRef(argv[1]) == "inventory" ? 5 : 6);
          rows.push_back(json::Object{{"unit", path.filename().string()}, {"caller", function.getName().str()}, {"callee", callee->getName().str()},
              {"profile", words.profile}, {"fixed", words.fixed},
              {"arguments", unsigned(words.arguments.size())}, {"format", words.format}, {"reason", words.reason},
              {"source", words.reason.empty() ? variadicWordSource(words) : ""}});
        }
    };
    if (StringRef(argv[1]) == "inventory-module") inspect(argv[2]);
    else for (auto &entry : std::filesystem::directory_iterator(argv[2]))
      if (entry.path().extension() == ".bc") inspect(entry.path());
    std::error_code error; raw_fd_ostream output(argv[3], error);
    if (error) report_fatal_error(Twine(error.message())); output << formatv("{0:2}\n", json::Value(std::move(rows)));
    return 0;
  }
  if (argc == 5 && StringRef(argv[1]) == "rewrite") {
    LLVMContext context; auto module = load(argv[2], context); auto list = read(argv[3]);
    unsigned count = bindVariadicWordCalls(*module, list); save(*module, argv[4]);
    outs() << count << '\n'; return 0;
  }
  bool literal = argc == 9 && StringRef(argv[1]) == "export-literal";
  if (argc != 9 || (!literal && StringRef(argv[1]) != "export")) {
    errs() << "usage: variadic-word-entries inventory|inventory-literal UNITS JSON\n"
              "  inventory-module INPUT JSON\n"
              "  prepare ORIGINAL OUTPUT\n"
              "  rewrite INPUT DEF OUTPUT\n"
              "  export MEMBER SOURCE ORIGINAL PROFILES_JSON OUTPUT FRAGMENT RESULTS\n"
              "  export-literal MEMBER SOURCE ORIGINAL PROFILES_JSON OUTPUT FRAGMENT RESULTS\n";
    return 2;
  }
  LLVMContext context; auto module = load(argv[2], context);
  Function *original = module->getFunction(argv[4]);
  auto *scope = original ? original->getSubprogram() : nullptr;
  Triple target(module->getTargetTriple());
  if (target.getArch() != Triple::x86_64 || !target.isOSLinux() ||
      !module->getDataLayout().isLittleEndian() || module->getDataLayout().getPointerSizeInBits(0) != 64 ||
      StringRef(argv[3]) != (Twine("__ebpfos_direct_varargs_") + argv[4]).str())
    report_fatal_error("missing original direct-varargs clone identity or native ABI");
  auto types = scope && scope->getType() ? scope->getType()->getTypeArray() : DITypeRefArray();
  if (!original || original->isDeclaration() || !original->isVarArg() ||
      original->getCallingConv() != CallingConv::C || original->hasFnAttribute(Attribute::Naked) ||
      original->arg_size() >= 5 || types.size() != original->arg_size() + 2 || types[types.size()-1])
    report_fatal_error("missing unchanged C variadic body/prototype");
  for (Argument &argument : original->args())
    if ((!argument.getType()->isIntegerTy() && !(argument.getType()->isPointerTy() && argument.getType()->getPointerAddressSpace() == 0)) ||
        original->hasParamAttribute(argument.getArgNo(), Attribute::ByVal) ||
        original->hasParamAttribute(argument.getArgNo(), Attribute::StructRet))
      report_fatal_error("unsupported fixed C argument");
  auto input = MemoryBuffer::getFile(argv[5]);
  if (!input) report_fatal_error("missing profile JSON");
  auto parsed = json::parse((*input)->getBuffer());
  if (!parsed || !parsed->getAsArray()) report_fatal_error("invalid profile JSON");
  std::set<std::pair<std::string,std::string>> profiles;
  for (auto &entry : *parsed->getAsArray()) {
    auto *row = entry.getAsObject();
    if (!row || (row->getString("callee") != StringRef(argv[3]) &&
                 row->getString("callee") != StringRef(argv[4])) ||
        !row->getString("reason") || !row->getString("reason")->empty() ||
        row->getInteger("fixed") != int64_t(original->arg_size())) continue;
    auto profile = row->getString("profile"), format = row->getString("format");
    if (profile && format && variadicFormatMatches(*format,*profile)) profiles.emplace(profile->str(),format->str());
  }
  DIBuilder debug(*module, true, scope->getUnit()); auto *word = debug.createBasicType("unsigned long long", 64, dwarf::DW_ATE_unsigned);
  auto *string = variadicStringType(types, original->arg_size());
  std::ofstream fragment(argv[7]); if (!fragment) report_fatal_error("cannot write fragment");
  json::Array rows;
  if (!string || (!original->getReturnType()->isIntegerTy() &&
                  !original->getReturnType()->isVoidTy()) ||
      original->hasFnAttribute(Attribute::NoReturn))
    report_fatal_error("formatted entry requires a final char format and integer or void return");
  unsigned formatIndex = original->arg_size() - 1;
  for (unsigned i = 0; i < formatIndex; ++i)
    if (variadicStringType(types, i + 1))
      report_fatal_error("char-pointer prefix requires its source buffer contract");
  for (const auto &item : profiles) {
    const auto &profile=item.first; const auto &format=item.second;
    if (profile.find_first_not_of("ws") != std::string::npos ||
        profile.size() + original->arg_size() > (literal ? 6u : 5u) ||
        (profile.find('s') != std::string::npos && !string)) continue;
    MD5 hash; hash.update(format); MD5::MD5Result digest; hash.final(digest);
    SmallString<32> name; MD5::stringifyResult(digest,name);
    std::string suffix = std::to_string(original->arg_size()) + "_" + (profile.empty() ? "none" : profile) + "_" + name.str().str();
    std::string source = std::string(argv[3]) + ".native_words_" + suffix + (literal ? ".literal-format" : "");
    std::string native = literal ? literalVariadicName(original->getName(), original->arg_size(), profile, format) :
        "__ebpfos_native_words_" + original->getName().str() + "_" + suffix;
    // Linux resolves a native kfunc by its complete symbol name.
    if (literal && native.size() >= 512) continue; // KSYM_NAME_LEN.
    SmallVector<Type *> parameters; SmallVector<Metadata *> descriptions{types[0]};
    SmallVector<AttributeSet> attributes;
    for (Argument &argument : original->args()) {
      if (literal && argument.getArgNo() == formatIndex) continue;
      parameters.push_back(argument.getType()); descriptions.push_back(types[argument.getArgNo()+1]);
      attributes.push_back(original->getAttributes().getParamAttrs(argument.getArgNo()));
    }
    for (char kind : profile) {
      parameters.push_back(kind == 'w' ? Type::getInt64Ty(context) : static_cast<Type *>(PointerType::get(context, 0)));
      descriptions.push_back(kind == 'w' ? word : string); attributes.push_back(AttributeSet());
    }
    if (module->getNamedValue(native)) report_fatal_error("native word entry already exists");
    auto *helper = Function::Create(FunctionType::get(original->getReturnType(), parameters, false),
        GlobalValue::ExternalLinkage, native, *module);
    helper->setCallingConv(CallingConv::C); helper->addFnAttr(Attribute::NoInline);
    helper->setAttributes(AttributeList::get(context, helper->getAttributes().getFnAttrs(),
        original->getAttributes().getRetAttrs(), attributes));
    auto *description = debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions));
    auto *named = debug.createFunction(scope->getScope(), native, native, scope->getFile(),
        scope->getLine(), description, scope->getScopeLine(), DINode::FlagPrototyped, DISubprogram::SPFlagDefinition);
    helper->setSubprogram(named); auto *block = BasicBlock::Create(context, "entry", helper);
    IRBuilder<> builder(block); builder.SetCurrentDebugLocation(DILocation::get(context, scope->getLine(), 0, named));
    SmallVector<Value *> arguments;
    for (Argument &argument : helper->args()) {
      unsigned slot=argument.getArgNo();
      unsigned index=slot + (literal && slot >= formatIndex);
      std::string name=index==formatIndex ? "format__str" : index<original->arg_size() ?
          "fixed"+std::to_string(index) :
          (profile[index-original->arg_size()]=='s' ? "text"+std::to_string(index)+"__str" : "word"+std::to_string(index));
      argument.setName(name);
      if (literal && slot == formatIndex) arguments.push_back(builder.CreateGlobalStringPtr(format, "ebpfos.literal.format"));
      arguments.push_back(&argument);
      auto *variable=debug.createParameterVariable(named,name,slot+1,scope->getFile(),
          scope->getLine(),cast<DIType>(descriptions[slot+1]),true);
      debug.insertDbgValueIntrinsic(&argument,variable,debug.createExpression(),
          DILocation::get(context,scope->getLine(),0,named),block);
    }
    // A zero-vararg interface has no parameter after the removed format.
    if (literal && formatIndex == helper->arg_size())
      arguments.push_back(builder.CreateGlobalStringPtr(format, "ebpfos.literal.format"));
    auto *invalid=literal ? nullptr : BasicBlock::Create(context,"invalid-format",helper);
    for (unsigned i=0; !literal && i<=format.size(); ++i) {
      auto *value=builder.CreateLoad(builder.getInt8Ty(),builder.CreateConstGEP1_64(builder.getInt8Ty(),helper->getArg(formatIndex),i));
      auto *valid=BasicBlock::Create(context,"format-byte",helper);
      builder.CreateCondBr(builder.CreateICmpEQ(value,builder.getInt8(i<format.size() ? (unsigned char)format[i] : 0)),valid,invalid);
      builder.SetInsertPoint(valid);
    }
    auto *call = builder.CreateCall(original, arguments); call->setCallingConv(CallingConv::C);
    SmallVector<AttributeSet,8> callAttributes;
    for (unsigned i=0;i<arguments.size();++i)
      callAttributes.push_back(i < original->arg_size() ? original->getAttributes().getParamAttrs(i) : AttributeSet());
    call->setAttributes(AttributeList::get(context, original->getAttributes().getFnAttrs(),
        original->getAttributes().getRetAttrs(), callAttributes));
    if (original->hasFnAttribute(Attribute::NoReturn)) builder.CreateUnreachable();
    else if (original->getReturnType()->isVoidTy()) builder.CreateRetVoid(); else builder.CreateRet(call);
    if (invalid) {
      builder.SetInsertPoint(invalid);
      if (original->getReturnType()->isVoidTy()) builder.CreateRetVoid();
      else builder.CreateRet(ConstantInt::getSigned(original->getReturnType(),-22));
    }
    fragment << "NATIVE_FUNCTION(\"" << source << "\", " << native << ", 0)\n";
    rows.push_back(json::Object{{"source", source}, {"native", native}, {"profile", profile}, {"format", format}, {"arguments", unsigned(arguments.size())}});
  }
  debug.finalize(); fragment.flush();
  ebpfos::native_set::inlineVariadicEntries(*module, ebpfos::native_set::read(argv[7], false));
  save(*module, argv[6]);
  std::error_code error; raw_fd_ostream output(argv[8], error);
  if (error) report_fatal_error(Twine(error.message())); output << formatv("{0:2}\n", json::Value(std::move(rows)));
  return 0;
}
