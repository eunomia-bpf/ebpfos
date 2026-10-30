// SPDX-License-Identifier: GPL-2.0-only
// Give retained original private C bodies unique linker/BTF names. No call,
// parameter, instruction or type is reconstructed; all owning-unit references
// follow the same LLVM Function value.
#include "../debug_linkage.h"
#include "../native_linkage_metadata.h"
#include "llvm/ADT/StringExtras.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/MC/MCAsmInfo.h"
#include "llvm/MC/MCRegisterInfo.h"
#include "llvm/MC/MCTargetOptions.h"
#include "llvm/MC/MCParser/AsmLexer.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Support/TargetSelect.h"
#include <map>
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
using namespace llvm;
static int replay(int argc,char **argv,LLVMContext &context,Module *sharedSource=nullptr,
                  json::Array *batch=nullptr) {
  SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  std::unique_ptr<Module> ownedSource;Module *source=sharedSource;
  std::map<std::string,std::vector<std::pair<std::string,std::string>>> origins;
  if(argc==6) {
    if(!source) {
      ownedSource=getLazyIRFileModule(argv[4],error,context);source=ownedSource.get();
    }
    if(!source){error.print(argv[0],errs());return 1;}
    auto file=MemoryBuffer::getFile(argv[5]);if(!file)return 1;
    auto parsed=json::parse((*file)->getBuffer());
    if(!parsed){errs()<<toString(parsed.takeError());return 1;}
    auto *rows=parsed->getAsArray();if(!rows)return 1;
    for(auto &value:*rows) {
      auto *row=value.getAsObject();if(!row)return 1;
      auto name=row->getString("native_symbol"),function=row->getString("function"),unit=row->getString("relative_unit");
      if(!name || !function || !unit || unit->empty() || unit->starts_with("/") ||
          unit->contains(".."))return 1;
      origins[name->str()].emplace_back(function->str(),unit->str());
    }
  }
  auto path=[](DIFile *file) {
    SmallString<256> name(file ? file->getFilename() : StringRef());
    if(file && !sys::path::is_absolute(name)) {
      name=file->getDirectory();sys::path::append(name,file->getFilename());
    }
    sys::path::remove_dots(name,true);return name.str().str();
  };
  // Numeric linker suffixes and a common header name do not establish a
  // private function's identity. Both its owning C unit and definition must
  // match across the two original compiler modules. Later BTF import still
  // checks the complete callable ABI and every call's argument contracts.
  auto originalOrigin=[&](StringRef name,DISubprogram *native) {
    auto found=origins.find(name.str());
    if(found==origins.end() || !native || !native->getUnit())return false;
    for(auto &[function,unit]:found->second) {
      auto *body=source->getFunction(function);if(!body)return false;
      if(auto error=body->materialize()){consumeError(std::move(error));return false;}
      auto *scope=body->getSubprogram();
      if(body->isDeclaration() || !scope || !scope->getUnit() || scope->getName()!=name ||
          scope->getLine()!=native->getLine())return false;
      std::string suffix="/"+unit;
      std::string sourceUnit=path(scope->getUnit()->getFile()),nativeUnit=path(native->getUnit()->getFile());
      if(!StringRef(sourceUnit).ends_with(suffix) || !StringRef(nativeUnit).ends_with(suffix))return false;
      std::string sourceRoot=sourceUnit.substr(0,sourceUnit.size()-unit.size());
      std::string nativeRoot=nativeUnit.substr(0,nativeUnit.size()-unit.size());
      std::string sourceFile=path(scope->getFile()),nativeFile=path(native->getFile());
      if(!StringRef(sourceFile).starts_with(sourceRoot) || !StringRef(nativeFile).starts_with(nativeRoot) ||
          sourceFile.substr(sourceRoot.size())!=nativeFile.substr(nativeRoot.size()))return false;
    }
    return true;
  };
  std::ifstream names(argv[2]);if(!names)return 1;std::string line;json::Array rows;
  while(std::getline(names,line)){
    if(line.empty())continue;auto split=StringRef(line).split('\t');
    if(split.second.empty() || split.second.contains('\t'))return 2;
    auto *body=module->getFunction(split.first);json::Object row{{"original",split.first.str()},{"native_symbol",split.second.str()}};
    auto *scope=body?body->getSubprogram():nullptr;
    // An original public C function must keep the name used by other units.
    // Retention can recover its missing BTF without making a private alias.
    bool publicName=source && body && body->hasExternalLinkage() && split.first==split.second;
    bool supported=body && !body->isDeclaration() && (body->hasLocalLinkage() || publicName) && !body->isVarArg() &&
      body->getCallingConv()==CallingConv::C && (source || body->arg_size()<=5) && scope && scope->getType() &&
      scope->getName()==split.first && scope->getType()->getTypeArray().size()==body->arg_size()+1 &&
      !body->hasFnAttribute(Attribute::Naked);
    auto word=[](Type*t){return t->isPointerTy()||(t->isIntegerTy()&&t->getIntegerBitWidth()<=64);};
    if(body){supported &= body->getReturnType()->isVoidTy()||word(body->getReturnType());for(Argument&a:body->args())supported &= word(a.getType());}
    bool origin=!source || originalOrigin(split.first,scope);
    if(!supported || !origin){row["status"]="refused";row["reason"]=origin ?
      "no private original C body with a complete register prototype" : "owning C unit or definition differs from original source";}
    else{
      if(module->getNamedValue(split.second) && module->getNamedValue(split.second)!=body){errs()<<"native export collision\n";return 1;}
      if(!publicName) {
      body->setName(split.second);body->setLinkage(GlobalValue::ExternalLinkage);body->setVisibility(GlobalValue::DefaultVisibility);
      auto *renamed=DISubprogram::getDistinct(context,scope->getScope(),split.second,split.second,
        scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),scope->getContainingType(),
        scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags(),
        scope->getSPFlags()&~DISubprogram::SPFlagLocalToUnit,scope->getUnit(),scope->getTemplateParams(),
        scope->getDeclaration(),nullptr,scope->getThrownTypes(),scope->getAnnotations(),scope->getTargetFuncName());
      ebpfos::rebaseDebugSubprogram(*body,renamed);
      } else row["original_external_name"]=true;
      if(source)appendToCompilerUsed(*module,{body});
      row["status"]="exported";row["arguments"]=body->arg_size();row["returns_pointer"]=body->getReturnType()->isPointerTy();
    }
    rows.push_back(std::move(row));
  }
  if(verifyModule(*module,&errs()))return 1;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 1;
  WriteBitcodeToFile(*module,out);
  if(batch)batch->push_back(json::Object{{"member",std::string(argv[1])},
    {"output",std::string(argv[3])},{"entries",std::move(rows)}});
  else outs()<<formatv("{0:2}\n",json::Value(std::move(rows)));
  return 0;
}
namespace {
// LLVM placeholders are not assembly symbols. Lex a same-length masked copy
// so modifiers and operand numbers cannot be mistaken for source names.
std::string renameAssembly(StringRef source, const std::map<std::string, std::string> &names,
                           const MCAsmInfo &info) {
  std::string masked = source.str();
  for (size_t i = 0; i + 1 < masked.size(); ++i) {
    if (masked[i] != '$') continue;
    size_t end = i + 1;
    if (masked[end] == '$') { masked[i] = masked[end] = ' '; ++i; continue; }
    if (masked[end] == '{' && end + 1 < masked.size() && isDigit(masked[end + 1])) {
      end = masked.find('}', end);
      if (end == std::string::npos) continue;
      ++end;
    } else {
      while (end < masked.size() && isDigit(masked[end])) ++end;
      if (end == i + 1) continue;
    }
    std::fill(masked.begin() + i, masked.begin() + end, ' ');
    i = end - 1;
  }
  struct Edit { size_t begin, size; std::string text; };
  SmallVector<Edit, 8> edits;
  AsmLexer lexer(info);
  lexer.setBuffer(masked);
  bool first = true;
  AsmToken::TokenKind previous = AsmToken::EndOfStatement;
  for (auto token = lexer.Lex(); !token.is(AsmToken::Eof); token = lexer.Lex()) {
    if (token.is(AsmToken::EndOfStatement)) { first = true; previous = token.getKind(); continue; }
    if (token.is(AsmToken::Identifier)) {
      auto found = names.find(token.getString().str());
      bool label = lexer.peekTok().is(AsmToken::Colon);
      if (found != names.end() && (!first || label) &&
          previous != AsmToken::Percent && previous != AsmToken::At)
        edits.push_back({size_t(token.getLoc().getPointer() - masked.data()),
                         token.getString().size(), found->second});
    }
    first = token.is(AsmToken::Colon);
    previous = token.getKind();
  }
  std::string result = source.str();
  for (auto &edit : llvm::reverse(edits)) result.replace(edit.begin, edit.size, edit.text);
  return result;
}
}

static int prefixModule(const char *input, const char *prefix, const char *output, LLVMContext &context) {
  SMDiagnostic diagnostic;
  auto module = parseIRFile(input, diagnostic, context);
  if (!module) { diagnostic.print("namespace-private-bodies", errs()); return 1; }
  std::map<std::string, std::string> names;
  SmallVector<std::pair<GlobalValue *, std::string>, 32> globals;
  for (GlobalValue &global : module->global_values())
    if (global.hasName() && !global.getName().starts_with("llvm.")) {
      std::string original = global.getName().str();
      names.emplace(original, std::string(prefix) + original);
      globals.emplace_back(&global, std::move(original));
    }
  // Clear the old namespace first: a prefixed name may itself be an original
  // name. Sequential renaming would otherwise invent LLVM numeric suffixes.
  for (auto &[global, original] : globals) global->setName("__aot_namespace_temporary");
  for (auto &[global, original] : globals) global->setName(names.at(original));
  InitializeAllTargetInfos();
  InitializeAllTargetMCs();
  std::string error;
  auto *target = TargetRegistry::lookupTarget(module->getTargetTriple(), error);
  if (!target) { errs() << error << '\n'; return 1; }
  std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo(module->getTargetTriple()));
  MCTargetOptions options;
  std::unique_ptr<MCAsmInfo> info(target->createMCAsmInfo(*registers, module->getTargetTriple(), options));
  module->setModuleInlineAsm(renameAssembly(module->getModuleInlineAsm(), names, *info));
  for (Function &function : *module)
    for (Instruction &instruction : instructions(function))
      if (auto *call = dyn_cast<CallBase>(&instruction))
        if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand())) {
          std::string text = renameAssembly(assembly->getAsmString(), names, *info);
          if (text != assembly->getAsmString())
            call->setCalledOperand(InlineAsm::get(assembly->getFunctionType(), text,
                assembly->getConstraintString(), assembly->hasSideEffects(),
                assembly->isAlignStack(), assembly->getDialect(), assembly->canThrow()));
        }
  ebpfos::retainNativeLinkageNames(*module);
  if (verifyModule(*module, &errs())) return 1;
  std::error_code code;
  raw_fd_ostream stream(output, code);
  if (code) { errs() << code.message() << '\n'; return 1; }
  WriteBitcodeToFile(*module, stream);
  return 0;
}

int main(int argc,char **argv) {
  LLVMContext context;
  if(argc==5 && StringRef(argv[1])=="--prefix")
    return prefixModule(argv[2],argv[3],argv[4],context);
  if(argc==4 && StringRef(argv[1])=="--batch") {
    SMDiagnostic error;auto source=getLazyIRFileModule(argv[3],error,context);
    if(!source){error.print(argv[0],errs());return 1;}
    auto file=MemoryBuffer::getFile(argv[2]);if(!file)return 1;
    auto parsed=json::parse((*file)->getBuffer());
    if(!parsed){errs()<<toString(parsed.takeError());return 1;}
    auto *jobs=parsed->getAsArray();if(!jobs || jobs->empty())return 2;
    // Each unit retains its own origin map. Equal private C spellings in
    // different units must never share a first-match origin or allocation.
    json::Array batch;
    for(auto &job:*jobs) {
      auto *row=job.getAsObject();if(!row)return 2;
      auto member=row->getString("member"),names=row->getString("names"),
           output=row->getString("output"),origins=row->getString("origins");
      if(!member || !names || !output || !origins)return 2;
      std::string values[]{member->str(),names->str(),output->str(),origins->str()};
      char *args[]{argv[0],values[0].data(),values[1].data(),values[2].data(),argv[3],values[3].data()};
      // Source metadata is read only. Native units get separate contexts so
      // their identified type names and allocations remain unit-local too.
      LLVMContext unitContext;
      if(int result=replay(6,args,unitContext,source.get(),&batch))return result;
    }
    outs()<<formatv("{0:2}\n",json::Value(std::move(batch)));return 0;
  }
  if(argc!=4 && argc!=6) {
    errs()<<"usage: namespace-private-bodies MEMBER NAME_MAP_TSV OUTPUT_BC [SOURCE_IR ORIGINS_JSON]\n"
             "       namespace-private-bodies --batch JOBS_JSON SOURCE_IR\n"
             "       namespace-private-bodies --prefix INPUT_BC PREFIX OUTPUT_BC\n";
    return 2;
  }
  return replay(argc,argv,context);
}
