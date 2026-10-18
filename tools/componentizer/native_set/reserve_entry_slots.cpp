// SPDX-License-Identifier: GPL-2.0-only
// Prepare native entry space for a measured class; no source body is rewritten.
#include "native_entry_padding.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/FunctionComparator.h"
#include <fstream>
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4 && !(argc==6 && StringRef(argv[3])=="--entry-report")) {
    errs()<<"usage: reserve-entry-slots NATIVE_IR FUNCTIONS_FILE [--entry-report REPORT.json] OUTPUT_IR\n";return 2;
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
  for(const auto &name:unique) {
    auto *function=module->getFunction(name);json::Object row{{"function",name}};
    if(!function){row["status"]="native_symbol_absent";rows.push_back(std::move(row));continue;}
    auto attributes=function->getAttributes();
    auto text=[](Attribute attribute){return attribute.isStringAttribute()?attribute.getValueAsString().str():std::string();};
    row["entry_padding_before"]=text(function->getFnAttribute("patchable-function-entry"));
    row["prefix_before"]=text(function->getFnAttribute("patchable-function-prefix"));
    row["fentry_before"]=text(function->getFnAttribute("fentry-call"));
    row["section"]=function->getSection();row["calling_convention"]=int(function->getCallingConv());
    ValueToValueMapTy mapping;auto *original=CloneFunction(function,mapping);
    auto reason=ebpfos::native_set::reserveNativeEntryPadding(*function);
    auto reservedAttributes=function->getAttributes();function->setAttributes(attributes);
    GlobalNumberState numbers;bool unchanged=FunctionComparator(function,original,&numbers).compare()==0;
    function->setAttributes(reservedAttributes);original->eraseFromParent();
    if(!unchanged){errs()<<"reservation changed native body "<<name<<'\n';return 4;}
    row["body_preserved"]=true;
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
    {"functions",std::move(rows)},{"bodies_changed",0},{"publication_permission",false}})<<'\n';
}
