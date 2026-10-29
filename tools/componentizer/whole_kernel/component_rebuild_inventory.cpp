// SPDX-License-Identifier: GPL-2.0-only
// Select a whole-image source class for rebuilding retained component outputs.
#include "private_parameter_abi.h"
#include "local_recursion.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=5){errs()<<"component-rebuild-inventory private-parameters|local-recursion SOURCE_IR CATALOG OUTPUT\n";return 2;}
  StringRef rule(argv[1]);if(rule!="private-parameters" && rule!="local-recursion")return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto source=parseIRFile(argv[2],diagnostic,context);
  if(!source){diagnostic.print(argv[0],errs());return 2;}
  auto bytes=MemoryBuffer::getFile(argv[3]);if(!bytes)return 2;
  auto value=json::parse((*bytes)->getBuffer());
  auto *catalog=value?value->getAsObject():nullptr;
  auto *components=catalog?catalog->getArray("components"):nullptr;if(!components)return 2;
  json::Array selected;
  for(auto &item:*components) {
    auto &component=*item.getAsObject();
    if(!component.getBoolean("replaceable").value_or(false))continue;
    std::set<std::string> entries,members;
    for(auto &name:*component.getArray("entry_points"))entries.insert(name.getAsString()->str());
    bool affected=false;
    for(auto &name:*component.getArray("members")) {
      auto text=*name.getAsString();if(entries.count(text.str()))continue;
      auto *function=source->getFunction(text);
      affected|=function&&!function->isDeclaration()&&wk::hasPrunedRegisterParameters(*function);
    }
    if(rule=="local-recursion") {
      for(auto &name:*component.getArray("members"))members.insert(name.getAsString()->str());
      affected=wk::hasLocalRecursion(*source,members);
    }
    if(affected)selected.push_back(item);
  }
  (*catalog)["components"]=std::move(selected);
  std::error_code error;raw_fd_ostream output(argv[4],error);if(error)return 2;
  output<<*value<<'\n';return 0;
}
