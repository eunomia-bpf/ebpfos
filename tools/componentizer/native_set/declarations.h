// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
// Parse the shared X-macro list as data; do not generate source/prototypes.
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/StringRef.h"
#include "llvm/Support/MemoryBuffer.h"
#include <cctype>
#include <map>
#include <set>
#include <vector>
namespace ebpfos::native_set {
struct Row { std::string macro; std::vector<std::string> arguments; };
// The one kfunc flag spelling rule. Stock values are the kernel's
// (include/linux/btf.h); a registration row carries the flag name or a
// numeric flag word.
constexpr unsigned KfuncAcquire = 1u, KfuncRelease = 1u << 1, KfuncRetNull = 1u << 2,
  KfuncSleepable = 1u << 5, KfuncRcuProtected = 1u << 11;
inline llvm::StringRef kfuncFlagName(unsigned bit) {
  if (bit==KfuncAcquire) return "KF_ACQUIRE";
  if (bit==KfuncRelease) return "KF_RELEASE";
  if (bit==KfuncRetNull) return "KF_RET_NULL";
  if (bit==KfuncSleepable) return "KF_SLEEPABLE";
  if (bit==KfuncRcuProtected) return "KF_RCU_PROTECTED";
  return {};
}
inline bool kfuncFlagSet(const Row &row,unsigned bit) {
  if (row.arguments.empty()) return false;
  auto name=kfuncFlagName(bit);llvm::SmallVector<llvm::StringRef,8> flags;
  llvm::StringRef(row.arguments.back()).split(flags,'|');
  for(auto flag:flags) {uint64_t value=0;flag=flag.trim();
    if((!name.empty() && flag==name) || (!flag.getAsInteger(0,value) && (value&bit)))return true;}
  return false;
}
struct List {
  std::map<std::string,std::string> sources;
  std::map<std::string,Row> entries;
  std::set<std::string> inlineSources;
  std::vector<Row> contracts;
  // Keep registration-only directives too. Compiler lookup may ignore a
  // retained prototype, but emitting a new image must not discard it.
  std::vector<Row> directives;
};
inline List read(const char *path,bool bindSources=true) {
  auto input=llvm::MemoryBuffer::getFile(path);
  if (!input)llvm::report_fatal_error(llvm::Twine("cannot read native set: ")+path);
  llvm::StringRef text=(*input)->getBuffer();size_t at=0;
  auto fail=[&]() {llvm::report_fatal_error(llvm::Twine("invalid native set at byte ")+
      llvm::Twine(at)+" in "+path);};
  auto space=[&]() {
    for (;;) {
      while (at<text.size() && std::isspace(static_cast<unsigned char>(text[at])))++at;
      if (text.substr(at).starts_with("/*")) {
        size_t end=text.find("*/",at+2);if (end==llvm::StringRef::npos)fail();at=end+2;
      } else if (text.substr(at).starts_with("//")) {
        size_t end=text.find('\n',at+2);at=end==llvm::StringRef::npos ? text.size() : end+1;
      } else break;
    }
  };
  auto identifier=[&]() {
    size_t start=at;
    if (at==text.size() || !(std::isalpha(static_cast<unsigned char>(text[at])) || text[at]=='_'))fail();
    ++at;while (at<text.size() && (std::isalnum(static_cast<unsigned char>(text[at])) || text[at]=='_'))++at;
    return text.slice(start,at).str();
  };
  List list;
  while (true) {
    space();if (at==text.size())break;
    Row row;row.macro=identifier();space();if (at==text.size() || text[at++]!='(')fail();
    while (true) {
      space();std::string value;
      if (at<text.size() && text[at]=='"') {
        ++at;bool closed=false;
        while (at<text.size()) {
          char c=text[at++];if(c=='"') {closed=true;break;}
          if(c=='\\') {if(at==text.size())fail();c=text[at++];if(c!='"' && c!='\\')fail();}
          if(c=='\n' || c=='\r')fail();value.push_back(c);
        }
        if(!closed)fail();
      } else {
        size_t start=at;
        while(at<text.size() && text[at]!=',' && text[at]!=')') {
          char c=text[at];if(!(std::isalnum(static_cast<unsigned char>(c)) || c=='_' || c=='|' || std::isspace(static_cast<unsigned char>(c))))fail();++at;
        }
        value=text.slice(start,at).trim().str();if(value.empty())fail();
      }
      row.arguments.push_back(value);space();if(at==text.size())fail();
      char separator=text[at++];if(separator==')')break;if(separator!=',')fail();
    }
    unsigned count=row.arguments.size();
    list.directives.push_back(row);
    bool entry=row.macro=="NATIVE_FUNCTION" || row.macro=="NATIVE_INLINE_FUNCTION";
    if(entry) {
      if(count!=3u)fail();
      if(!list.entries.emplace(row.arguments[1],row).second)fail();
      if(row.macro=="NATIVE_INLINE_FUNCTION") {
        if(row.arguments[0]!=row.arguments[1])fail();
        list.inlineSources.insert(row.arguments[0]);
      }
    } else if(row.macro=="NATIVE_PROTOTYPE") {
      if(count!=1)fail();
      continue; // Retained original C prototype; the matching image checks it.
    } else if(row.macro=="NATIVE_ALIAS") {if(count!=2)fail();}
    else if(row.macro=="NATIVE_ARG" || row.macro=="NATIVE_POINTEE_TAG" || row.macro=="NATIVE_ENUM_MAX" ||
            row.macro=="NATIVE_COUNT_MAX") {
      if(count!=(row.macro=="NATIVE_ENUM_MAX" ? 4u : 3u))fail();list.contracts.push_back(row);continue;
    } else fail();
    // Registration may retain both an original entry and its ABI export.
    // Only compiler source lookup requires one binding per source spelling.
    if(bindSources) {
      auto inserted=list.sources.emplace(row.arguments[0],row.arguments[1]);
      if(!inserted.second && inserted.first->second!=row.arguments[1])fail();
    }
  }
  for(auto &source:list.sources)if(!list.entries.count(source.second))fail();
  for(auto &contract:list.contracts)if(!list.entries.count(contract.arguments[0]))fail();
  return list;
}
} // namespace ebpfos::native_set
