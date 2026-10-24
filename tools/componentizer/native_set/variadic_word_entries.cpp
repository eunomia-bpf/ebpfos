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
#include <optional>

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
static void emitRegistration(std::ostream &out,const Row &row) {
  out<<row.macro<<'(';
  for (unsigned i=0;i<row.arguments.size();++i) {
    if(i)out<<", ";const auto &value=row.arguments[i];
    bool quoted=value.empty() || ((row.macro=="NATIVE_ARG" || row.macro=="NATIVE_POINTEE_TAG") && i==2);
    for(unsigned char c:value)quoted |= !(std::isalnum(c) || c=='_' || c=='|' || std::isspace(c));
    if(!quoted){out<<value;continue;}
    out<<'"';for(char c:value){if(c=='"' || c=='\\')out<<'\\';out<<c;}out<<'"';
  }
  out<<")\n";
}
static bool sizedPrefix(const List *registry,Function &original,unsigned index) {
  if(!registry)return false;
  std::optional<unsigned> count;
  for(const auto &contract:registry->contracts) {
    if(contract.macro!="NATIVE_ARG" || contract.arguments.size()!=3 ||
        contract.arguments[0]!=original.getName())continue;
    unsigned parameter;
    if(StringRef(contract.arguments[1]).getAsInteger(10,parameter) || parameter!=index)continue;
    StringRef tag(contract.arguments[2]);
    if(!tag.consume_front("arg:sz:"))continue;
    unsigned target;
    // The literal format is removed. Only unchanged fixed-prefix indices
    // can carry the count, and the existing kernel contract requires u64.
    if(count || tag.getAsInteger(10,target) || target==index ||
        target>=original.arg_size()-1 || !original.getArg(target)->getType()->isIntegerTy(64))return false;
    count=target;
  }
  return count.has_value();
}
static std::string exportRefusal(Module *module,StringRef sourceName,StringRef originalName,
                                 const List *registry=nullptr) {
  Function *original = module->getFunction(originalName);
  auto *scope = original ? original->getSubprogram() : nullptr;
  Triple target(module->getTargetTriple());
  if (target.getArch() != Triple::x86_64 || !target.isOSLinux() ||
      !module->getDataLayout().isLittleEndian() || module->getDataLayout().getPointerSizeInBits(0) != 64 ||
      sourceName != (Twine("__ebpfos_direct_varargs_") + originalName).str())
    return "missing original direct-varargs clone identity or native ABI";
  auto types = scope && scope->getType() ? scope->getType()->getTypeArray() : DITypeRefArray();
  if (!original || original->isDeclaration() || !original->isVarArg() ||
      original->getCallingConv() != CallingConv::C || original->hasFnAttribute(Attribute::Naked) ||
      original->arg_size() >= 5 || types.size() != original->arg_size() + 2 || types[types.size()-1])
    return "missing unchanged C variadic body/prototype";
  for (Argument &argument : original->args())
    if (!(argument.getType()->isIntegerTy() && argument.getType()->getIntegerBitWidth()<=64) &&
        !(argument.getType()->isPointerTy() && argument.getType()->getPointerAddressSpace()==0))
      return "unsupported fixed C argument";
  for (Argument &argument : original->args())
    for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated,
                   Attribute::StructRet,Attribute::InReg,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError})
      if(original->hasParamAttribute(argument.getArgNo(),kind))return "unsupported fixed C argument";
  if (!variadicStringType(types, original->arg_size()) ||
      (!(original->getReturnType()->isIntegerTy() && original->getReturnType()->getIntegerBitWidth()<=64) &&
       !original->getReturnType()->isVoidTy()) ||
      original->hasFnAttribute(Attribute::NoReturn))
    return "formatted entry requires a final char format and integer or void return";
  for (unsigned i=0;i+1<original->arg_size();++i)
    if (variadicStringType(types,i+1) && !sizedPrefix(registry,*original,i))
      return "char-pointer prefix requires its source buffer contract";
  return {};
}
static json::Array appendEntries(Module *module,StringRef sourceName,StringRef originalName,
    const json::Array &sourceProfiles,bool literal,std::ostream &fragment,const List *registry=nullptr) {
  auto &context=module->getContext();auto *original=module->getFunction(originalName);
  auto *scope=original->getSubprogram();auto types=scope->getType()->getTypeArray();
  std::set<std::pair<std::string,std::string>> profiles;
  for (auto &entry : sourceProfiles) {
    auto *row = entry.getAsObject();
    if (!row || (row->getString("callee") != sourceName &&
                 row->getString("callee") != originalName) ||
        !row->getString("reason") || !row->getString("reason")->empty() ||
        row->getInteger("fixed") != int64_t(original->arg_size())) continue;
    auto profile = row->getString("profile"), format = row->getString("format");
    if (profile && format && variadicFormatMatches(*format,*profile)) profiles.emplace(profile->str(),format->str());
  }
  DIBuilder debug(*module, true, scope->getUnit()); auto *word = debug.createBasicType("unsigned long long", 64, dwarf::DW_ATE_unsigned);
  auto *string = variadicStringType(types, original->arg_size());
  json::Array rows;
  unsigned formatIndex = original->arg_size() - 1;
  for (const auto &item : profiles) {
    const auto &profile=item.first; const auto &format=item.second;
    if (profile.find_first_not_of("ws") != std::string::npos ||
        profile.size() + original->arg_size() > (literal ? 6u : 5u) ||
        (profile.find('s') != std::string::npos && !string)) continue;
    MD5 hash; hash.update(format); MD5::MD5Result digest; hash.final(digest);
    SmallString<32> name; MD5::stringifyResult(digest,name);
    std::string suffix = std::to_string(original->arg_size()) + "_" + (profile.empty() ? "none" : profile) + "_" + name.str().str();
    std::string source = sourceName.str() + ".native_words_" + suffix + (literal ? ".literal-format" : "");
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
    if (auto *existing=module->getNamedValue(native)) {
      auto *function=dyn_cast<Function>(existing);
      auto selected=registry ? registry->sources.find(source) : std::map<std::string,std::string>::const_iterator();
      if (!registry || selected==registry->sources.end() || selected->second!=native ||
          !registry->entries.count(native) || !function || function->isDeclaration() ||
          function->getFunctionType()!=FunctionType::get(original->getReturnType(),parameters,false) ||
          function->getCallingConv()!=CallingConv::C)
        report_fatal_error("native word entry already exists without the same registered ABI");
      rows.push_back(json::Object{{"source",source},{"native",native},{"status","existing"},
          {"profile",profile},{"format",format},{"arguments",unsigned(parameters.size())}});
      continue;
    }
    auto *helper = Function::Create(FunctionType::get(original->getReturnType(), parameters, false),
        GlobalValue::ExternalLinkage, native, *module);
    helper->setCallingConv(CallingConv::C); helper->addFnAttr(Attribute::NoInline);
    helper->setAttributes(AttributeList::get(context, helper->getAttributes().getFnAttrs(),
        original->getAttributes().getRetAttrs(), attributes));
    auto *description = debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions));
    auto *named = debug.createFunction(scope->getScope(), native, native, scope->getFile(),
        scope->getLine(), description, scope->getScopeLine(), DINode::FlagPrototyped, DISubprogram::SPFlagDefinition);
    if(registry && !scope->getAnnotations().empty())
      named=DISubprogram::getDistinct(context,named->getScope(),named->getName(),named->getLinkageName(),
          named->getFile(),named->getLine(),named->getType(),named->getScopeLine(),named->getContainingType(),
          named->getVirtualIndex(),named->getThisAdjustment(),named->getFlags(),named->getSPFlags(),
          named->getUnit(),named->getTemplateParams(),named->getDeclaration(),named->getRetainedNodes(),
          named->getThrownTypes(),scope->getAnnotations(),named->getTargetFuncName());
    helper->setSubprogram(named); auto *block = BasicBlock::Create(context, "entry", helper);
    IRBuilder<> builder(block); builder.SetCurrentDebugLocation(DILocation::get(context, scope->getLine(), 0, named));
    SmallVector<Value *> arguments;
    for (Argument &argument : helper->args()) {
      unsigned slot=argument.getArgNo();
      unsigned index=slot + (literal && slot >= formatIndex);
      std::string name=index==formatIndex ? "format__str" : index<original->arg_size() ?
          "fixed"+std::to_string(index) :
          (profile[index-original->arg_size()]=='s' ? "text"+std::to_string(index)+"__str" : "word"+std::to_string(index));
      if(registry && index<formatIndex && original->getArg(index)->hasName())
        name=original->getArg(index)->getName().str();
      argument.setName(name);
      if (literal && slot == formatIndex) arguments.push_back(builder.CreateGlobalStringPtr(format, "ebpfos.literal.format"));
      arguments.push_back(&argument);
      DINodeArray annotations;
      if(registry && index<original->arg_size())for(DINode *node:scope->getRetainedNodes())
        if(auto *variable=dyn_cast<DILocalVariable>(node);variable && variable->getScope()==scope &&
            variable->getArg()==index+1) {
          annotations=variable->getAnnotations();
          if(index<formatIndex && !variable->getName().empty())argument.setName(variable->getName());
        }
      auto *variable=debug.createParameterVariable(named,name,slot+1,scope->getFile(),
          scope->getLine(),cast<DIType>(descriptions[slot+1]),true,DINode::FlagZero,annotations);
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
    const std::string flags=registry ? registry->entries.at(originalName.str()).arguments.back() : "0";
    emitRegistration(fragment, Row{"NATIVE_FUNCTION",{source,native,flags}});
    if (registry) for (auto contract:registry->contracts)
      if (contract.arguments[0]==originalName) {
        contract.arguments[0]=native;emitRegistration(fragment,contract);
      }
    rows.push_back(json::Object{{"source", source}, {"native", native}, {"status", "selected"}, {"flags", flags}, {"profile", profile}, {"format", format}, {"arguments", unsigned(arguments.size())}});
  }
  debug.finalize();return rows;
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
          auto append=[&](const VariadicWords &words,bool finite) {
          rows.push_back(json::Object{{"unit", path.filename().string()}, {"caller", function.getName().str()}, {"callee", callee->getName().str()},
              {"profile", words.profile}, {"fixed", words.fixed},
              {"dynamic_strings", words.dynamicStrings},
              {"arguments", unsigned(words.arguments.size())}, {"format", words.format}, {"reason", words.reason},
              {"source", words.reason.empty() ? variadicWordSource(words) : ""},
              {"finite_format_choice",finite}});
          };
          append(words,false);
          for(auto &arm:finiteVariadicWords(words))append(arm,true);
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
  if(argc==8 && (StringRef(argv[1])=="export-all" || StringRef(argv[1])=="export-all-literal")) {
    bool literal=StringRef(argv[1])=="export-all-literal";
    LLVMContext context;auto module=load(argv[2],context);auto registry=read(argv[4],false);
    // A registry can retain alternate source ABIs. Export against the actual
    // original native identity; do not choose an alternative by list order.
    auto input=MemoryBuffer::getFile(argv[3]);auto parsed=input ? json::parse((*input)->getBuffer()) : Expected<json::Value>(createStringError(inconvertibleErrorCode(),"missing profiles"));
    if(!parsed || !parsed->getAsArray())report_fatal_error("invalid bulk profile JSON");
    std::set<std::string> originals;
    for(auto &value:*parsed->getAsArray())if(auto *row=value.getAsObject())
      if(row->getString("reason")==StringRef(""))if(auto name=row->getString("callee")) {
        StringRef original=*name;original.consume_front("__ebpfos_direct_varargs_");originals.insert(original.str());
      }
    std::ofstream fragment(argv[6]);if(!fragment)report_fatal_error("cannot write fragment");
    // Source spellings of existing word exports remain unique even if the
    // complete registration includes alternative ABIs for other originals.
    List existing=registry;
    std::set<std::string> ambiguous;
    for(auto &row:registry.directives)if(row.macro=="NATIVE_FUNCTION" || row.macro=="NATIVE_INLINE_FUNCTION" || row.macro=="NATIVE_STATIC_CALL") {
      if(ambiguous.count(row.arguments[0]))continue;
      auto [at,added]=existing.sources.emplace(row.arguments[0],row.arguments[1]);
      if(!added && at->second!=row.arguments[1]){ambiguous.insert(row.arguments[0]);existing.sources.erase(at);}
    }
    json::Array rows,targets;
    for(auto &name:originals) {
      std::string source="__ebpfos_direct_varargs_"+name;
      auto why=exportRefusal(module.get(),source,name,&registry);
      auto entry=registry.entries.find(name);
      if(why.empty() && (entry==registry.entries.end() || entry->second.macro!="NATIVE_FUNCTION"))why="original has no registered native effect contract";
      if(why.empty())for(auto &contract:registry.contracts)if(contract.arguments[0]==name) {
        unsigned index=0;
        if(StringRef(contract.arguments[1]).getAsInteger(10,index) ||
            index>=module->getFunction(name)->arg_size() ||
            (literal && index+1==module->getFunction(name)->arg_size())) {
          why="original contract has no fixed formal mapping";break;
        }
      }
      if(!why.empty()){targets.push_back(json::Object{{"function",name},{"status","refused"},{"reason",why}});continue;}
      auto entries=appendEntries(module.get(),source,name,*parsed->getAsArray(),literal,fragment,&existing);
      unsigned selected=0,retained=0;
      for(auto &row:entries){selected+=row.getAsObject()->getString("status")=="selected";retained+=row.getAsObject()->getString("status")=="existing";rows.push_back(std::move(row));}
      targets.push_back(json::Object{{"function",name},{"status","processed"},{"selected",selected},{"existing",retained}});
    }
    fragment.flush();auto inlining=inlineVariadicEntries(*module,read(argv[6],false));save(*module,argv[5]);
    std::error_code error;raw_fd_ostream output(argv[7],error);if(error)report_fatal_error(Twine(error.message()));
    output<<formatv("{0:2}\n",json::Value(json::Object{{"targets",std::move(targets)},
        {"entries",std::move(rows)},{"inlining",std::move(inlining)}}));return 0;
  }
  bool literal = argc == 9 && StringRef(argv[1]) == "export-literal";
  if (argc != 9 || (!literal && StringRef(argv[1]) != "export")) {
    errs() << "usage: variadic-word-entries inventory|inventory-literal UNITS JSON\n"
              "  inventory-module INPUT JSON\n"
              "  prepare ORIGINAL OUTPUT\n"
              "  rewrite INPUT DEF OUTPUT\n"
              "  export-all|export-all-literal NATIVE_IR PROFILES_JSON REGISTRY OUTPUT FRAGMENT RESULTS\n"
              "  export MEMBER SOURCE ORIGINAL PROFILES_JSON OUTPUT FRAGMENT RESULTS\n"
              "  export-literal MEMBER SOURCE ORIGINAL PROFILES_JSON OUTPUT FRAGMENT RESULTS\n";
    return 2;
  }
  LLVMContext context; auto module = load(argv[2], context);
  auto input = MemoryBuffer::getFile(argv[5]);
  if (!input) report_fatal_error("missing profile JSON");
  auto parsed = json::parse((*input)->getBuffer());
  if (!parsed || !parsed->getAsArray()) report_fatal_error("invalid profile JSON");
  if(auto why=exportRefusal(module.get(),argv[3],argv[4]);!why.empty())report_fatal_error(StringRef(why));
  std::ofstream fragment(argv[7]);if(!fragment)report_fatal_error("cannot write fragment");
  auto rows=appendEntries(module.get(),argv[3],argv[4],*parsed->getAsArray(),literal,fragment);
  fragment.flush();
  inlineVariadicEntries(*module,read(argv[7],false));save(*module,argv[6]);
  std::error_code error;raw_fd_ostream output(argv[8],error);
  if(error)report_fatal_error(Twine(error.message()));output<<formatv("{0:2}\n",json::Value(std::move(rows)));
  return 0;
}
