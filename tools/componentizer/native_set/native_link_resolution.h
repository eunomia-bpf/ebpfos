// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/StringRef.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/LTO/LTO.h"
#include <fstream>
#include <map>
#include <set>
#include <string>
#include <vector>

namespace ebpfos::native_set {
// LLD's stock LTO resolution: p = prevailing, l = final definition within
// the linkage unit. A weak source body is usable only when both are true.
class NativeLinkResolution {
 std::map<std::string,std::string> symbols;
public:
 std::string input;
 bool load(llvm::StringRef path,llvm::StringRef module) {
  std::ifstream file(path.str());if(!file)return false;
  std::string line;std::set<std::string> inputs;
  std::map<std::string,std::vector<std::pair<std::string,std::string>>> rows;
  auto basename=llvm::sys::path::filename(module).str();
  while(std::getline(file,line)) {
   llvm::StringRef record(line);if(!record.consume_front("-r="))continue;
   auto flags=record.rsplit(',');auto symbol=flags.first.rsplit(',');
   if(symbol.second.empty()||flags.second.empty())continue;
   auto owner=symbol.first;
   bool matches=owner==module||owner==basename||
    (owner.contains("("+basename+" at ")&&owner.ends_with(")"));
   if(!matches)continue;
   inputs.insert(owner.str());
   rows[owner.str()].emplace_back(symbol.second.str(),flags.second.str());
  }
  if(!file.eof()||inputs.size()!=1)return false;
  input=*inputs.begin();auto &records=rows[input];
  auto bytes=llvm::MemoryBuffer::getFile(module);if(!bytes)return false;
  llvm::InitializeAllTargetInfos();llvm::InitializeAllTargetMCs();llvm::InitializeAllAsmParsers();
  auto object=llvm::lto::InputFile::create((*bytes)->getMemBufferRef());
  if(!object){llvm::consumeError(object.takeError());return false;}
  auto table=(*object)->symbols();if(table.size()!=records.size())return false;
  // LLD emits one resolution per stock input symbol, in that same order.
  // Inline assembly can add a second reference with the same linker name;
  // only the defined IR symbol identifies the source body being copied.
  for(unsigned i=0;i<table.size();++i) {
   const auto &symbol=table[i];if(symbol.getName()!=records[i].first)return false;
   if(symbol.getIRName().empty()||symbol.isUndefined()||!symbol.isExecutable())continue;
   if(!symbols.emplace(symbol.getIRName().str(),records[i].second).second)return false;
  }
  return true;
 }
 // Public strong version bodies must win this link. Unlike the weak source,
 // their default visibility need not produce LLD's final-definition flag in
 // a relocatable link; requiring it rejects the selected body unnecessarily.
 bool selectedDefinition(llvm::StringRef name)const {
  auto row=symbols.find(name.str());
  return row!=symbols.end()&&row->second.find('p')!=std::string::npos;
 }
 bool prevailing(llvm::StringRef name)const {
  auto row=symbols.find(name.str());
  return row!=symbols.end()&&row->second.find('p')!=std::string::npos&&
   row->second.find('l')!=std::string::npos;
 }
};
}
