// SPDX-License-Identifier: GPL-2.0-only
// Reserve native entry space and restore proven closed native call ABIs.
#include "native_entry_padding.h"
#include "native_entry_convention.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/FunctionComparator.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <fstream>
#include <set>
#include "native_alias.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc==5 && (StringRef(argv[1])=="--prepare-source" || StringRef(argv[1])=="--prepare-source-partial")) {
    bool partial=StringRef(argv[1])=="--prepare-source-partial";
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if(!module){error.print(argv[0],errs());return 3;}
    std::ifstream names(argv[3]);if(!names)return 2;
    std::set<std::string> unique;SmallPtrSet<Function *,32> pinned;SmallVector<GlobalValue *,32> addresses;json::Array rows;std::string name;
    while(names>>name){
      if(!unique.insert(name).second)return 2;
      auto *function=module->getFunction(name);
      if(!function)if(auto *alias=module->getNamedAlias(name)) {
        function=ebpfos::native_set::nativeAliasDefinition(*alias);
        // Retain both the named alias and its source body. Neither is renamed
        // or made strong: the ordinary Linux link still chooses any overriding
        // definition. This grants no callable binding or reservation.
        if(function)addresses.push_back(alias);
      }
      if(!function||function->isDeclaration()){
        if(partial){rows.push_back(json::Object{{"function",name},{"status","source_definition_absent"}});continue;}
        errs()<<"source entry needs its original definition: "<<name<<'\n';return 4;
      }
      if(pinned.insert(function).second)addresses.push_back(function);
      rows.push_back(json::Object{{"function",name},{"parameters",int64_t(function->arg_size())},
        {"private",function->hasLocalLinkage()}});
    }
    if(!names.eof()||(!partial&&addresses.empty()))return 2;
    // Like Linux's __used: retain the actual source function's address before
    // IPO can specialize private formals or change its calling convention.
    // Keep local linkage and allow inlining; unrelated same-named statics in
    // other translation units must not become duplicate external definitions.
    if(!addresses.empty())appendToCompilerUsed(*module,addresses);
    if(verifyModule(*module,&errs()))return 4;
    std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 5;WriteBitcodeToFile(*module,output);
    outs()<<json::Value(json::Object{{"source_entries",std::move(rows)},{"pinned",int64_t(addresses.size())}})<<'\n';return 0;
  }
  if(argc!=4 && !(argc==6 && StringRef(argv[3])=="--entry-report")) {
    errs()<<"usage: reserve-entry-slots NATIVE_IR FUNCTIONS_FILE [--entry-report REPORT.json] OUTPUT_IR\n"
             "       reserve-entry-slots --prepare-source SOURCE_IR FUNCTIONS_FILE OUTPUT_IR\n";return 2;
  }
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 3;}
  std::ifstream names(argv[2]);if(!names)return 2;
  std::set<std::string> unique;std::string name;json::Array rows;SmallVector<Function *,64> prepared;
  while(std::getline(names,name)) {
    if(name.empty() || !unique.insert(name).second)return 2;
  }
  if(!names.eof())return 2;
  if(argc==6) {
    auto bytes=MemoryBuffer::getFile(argv[4]);if(!bytes)return 2;
    auto parsed=json::parse((*bytes)->getBuffer());if(!parsed)return 2;
    auto *object=parsed->getAsObject();auto *refused=object?object->getArray("refused"):nullptr;
    if(!refused)return 2;
    // A site's absence is independent of its callable contract. Reserve only
    // space here; the existing ABI/context/verifier checks still own linking.
    // Keep previous reservations, even if they no longer appear as refusals.
    for(auto &item:*refused) {
      auto *row=item.getAsObject();if(!row)return 2;
      auto function=row->getString("function"),status=row->getString("status");
      if(!function || function->empty() || !status)return 2;
      bool missing=*status=="no_entry_trace_site";
      if(auto *obligations=row->getArray("obligations"))
        for(auto &obligation:*obligations) {
          auto reason=obligation.getAsString();if(!reason)return 2;
          missing|=*reason=="no_entry_trace_site";
        }
      if(missing)unique.insert(function->str());
    }
  }
  unsigned conventions=0,callSites=0;std::set<Function *> changedBodies;
  for(const auto &name:unique) {
    auto *function=module->getFunction(name);
    if(!function)function=ebpfos::native_set::materializeNativeAlias(*module,name);
    json::Object row{{"function",name}};
    if(!function){row["status"]="native_symbol_absent";rows.push_back(std::move(row));continue;}
    auto attributes=function->getAttributes();
    auto text=[](Attribute attribute){return attribute.isStringAttribute()?attribute.getValueAsString().str():std::string();};
    row["entry_padding_before"]=text(function->getFnAttribute("patchable-function-entry"));
    row["prefix_before"]=text(function->getFnAttribute("patchable-function-prefix"));
    row["fentry_before"]=text(function->getFnAttribute("fentry-call"));
    row["section"]=function->getSection();row["calling_convention"]=int(function->getCallingConv());
    ebpfos::native_set::NativeEntryConvention convention;
    bool closed=convention.plan(*function);
    ValueToValueMapTy mapping;auto *original=CloneFunction(function,mapping);
    // FunctionComparator identifies a function's own address specially.
    // Normalize every self-reference in this diagnostic clone, including
    // callback arguments and constant expressions, before comparing bodies.
    // The source and the emitted version keep their original references.
    ValueToValueMapTy self;self[function]=original;
    for(auto &instruction:instructions(original))
      RemapInstruction(&instruction,self,RF_NoModuleLevelChanges|RF_IgnoreMissingLocals);
    auto reason=ebpfos::native_set::reserveNativeEntryPadding(*function);
    bool normalized=false;
    if(reason=="native_calling_convention" && closed) {
      convention.apply();reason=ebpfos::native_set::reserveNativeEntryPadding(*function);
      if(reason.empty())normalized=true;else convention.undo();
    }
    auto reservedAttributes=function->getAttributes();function->setAttributes(attributes);
    // Compare the payload under its original calling convention. Report the
    // coupled definition/call-site ABI changes separately from instructions.
    if(normalized) {
      function->setCallingConv(CallingConv::Fast);
      for(auto *call:convention.calls)if(call->getFunction()==function)
        call->setCallingConv(CallingConv::Fast);
    }
    GlobalNumberState numbers;bool unchanged=FunctionComparator(function,original,&numbers).compare()==0;
    if(normalized)convention.apply();
    function->setAttributes(reservedAttributes);original->eraseFromParent();
    if(!unchanged){errs()<<"reservation changed native body "<<name<<'\n';return 4;}
    row["body_preserved"]=!normalized;
    row["body_instructions_preserved"]=true;
    row["calling_convention_after"]=int(function->getCallingConv());
    row["closed_calling_convention_restored"]=normalized;
    row["native_calls_retagged"]=normalized?convention.calls.size():0;
    if(normalized) {
      ++conventions;callSites+=convention.calls.size();
      for(auto *call:convention.calls)changedBodies.insert(call->getFunction());
    }
    row["status"]=reason.empty()?"reserved":reason;
    if(reason.empty()) {
      prepared.push_back(function);row["entry_padding_after"]="5";
      row["prefix_preserved"]=function->getFnAttribute("patchable-function-prefix")==attributes.getFnAttr("patchable-function-prefix");
      row["fentry_preserved"]=function->getFnAttribute("fentry-call")==attributes.getFnAttr("fentry-call");
    }
    rows.push_back(std::move(row));
  }
  if(prepared.empty() || !ebpfos::native_set::publishNativeEntryReservations(*module,prepared)) {
    outs()<<json::Value(json::Object{{"selected",unique.size()},{"reserved",0},
      {"functions",std::move(rows)},{"publication_permission",false}})<<'\n';
    errs()<<"no complete native entry reservation table\n";return 4;
  }
  if(verifyModule(*module,&errs()))return 4;
  std::error_code ec;raw_fd_ostream output(argv[argc-1],ec);if(ec)return 5;WriteBitcodeToFile(*module,output);
  outs()<<json::Value(json::Object{{"selected",unique.size()},{"reserved",prepared.size()},
    {"functions",std::move(rows)},{"bodies_changed",changedBodies.size()},
    {"native_calling_conventions_restored",conventions},{"native_calls_retagged",callSites},
    {"instructions_added",0},{"publication_permission",false}})<<'\n';
}
