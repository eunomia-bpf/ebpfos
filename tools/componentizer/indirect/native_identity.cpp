// SPDX-License-Identifier: GPL-2.0-only
// Match source-local LLVM identities to callable entries in the live ELF.
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/DebugInfo/DWARF/DWARFDie.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/ADT/SmallString.h"
#include <fstream>
#include <map>
#include <set>
#include <tuple>
using namespace llvm;
using Origin = std::tuple<std::string,std::string,unsigned,std::string>;
static std::string normalized(StringRef path) {
  SmallString<256> result(path);sys::path::remove_dots(result,true);return result.str().str();
}
static bool sameFile(StringRef native,StringRef source) {
  // Relative frontend paths may be beneath different snapshot directories.
  // Match the entire relative path, not just a source-file basename.
  if (sys::path::is_absolute(source)) return native==source;
  return native==source || (native.ends_with(source) && native.size()>source.size() &&
      sys::path::is_separator(native[native.size()-source.size()-1]));
}
static std::string unitFile(const DISubprogram &source) {
  auto path=normalized(source.getUnit()->getFilename());
  auto directory=normalized(source.getDirectory());
  StringRef name(path),base(directory);
  if (sys::path::is_absolute(name) && !base.empty() && name.starts_with(base) &&
      name.size()>base.size() && sys::path::is_separator(name[base.size()]))
    return name.drop_front(base.size()+1).str();
  return path;
}

int main(int argc,char **argv) {
  if (argc!=5) {
    errs()<<"usage: native-identity LIVE-ELF SOURCE-IR ADDRESSES.tsv OUTPUT.tsv\n";
    return 2;
  }
  LLVMContext context; SMDiagnostic diagnostic;
  auto source=parseIRFile(argv[2],diagnostic,context);
  if (!source) {diagnostic.print(argv[0],errs());return 1;}
  auto binary=object::ObjectFile::createObjectFile(argv[1]);
  if (!binary) {logAllUnhandledErrors(binary.takeError(),errs());return 1;}
  auto &object=*binary->getBinary();
  std::set<uint64_t> entries;
  for (auto symbol:object.symbols()) {
    auto type=symbol.getType();auto address=symbol.getAddress();
    if (!type || !address) {
      if (!type) logAllUnhandledErrors(type.takeError(),errs());
      if (!address) logAllUnhandledErrors(address.takeError(),errs());
      return 1;
    }
    if (*type==object::SymbolRef::ST_Function && *address) entries.insert(*address);
  }
  std::map<Origin,std::set<std::tuple<std::string,std::string,uint64_t>>> native;
  auto debug=DWARFContext::create(object);
  // Inlined instances and cold ranges are not native callable entries.
  auto visit=[&](auto &self,DWARFDie die,StringRef unitFile)->void {
    if (die.getTag()==dwarf::DW_TAG_subprogram) {
      auto *name=die.getName(DINameKind::ShortName);
      auto line=die.findRecursively({dwarf::DW_AT_decl_line});
      uint64_t low=0,high=0,section=0;
      if (name && line && die.getLowAndHighPC(low,high,section) && entries.count(low)) {
        auto file=die.getDeclFile(DILineInfoSpecifier::FileLineInfoKind::AbsoluteFilePath);
        if (!file.empty()) native[{name,sys::path::filename(file).str(),
          unsigned(line->getAsUnsignedConstant().value_or(0)),sys::path::filename(unitFile).str()}]
          .insert({normalized(file),normalized(unitFile),low});
      }
    }
    for (auto child:die.children()) self(self,child,unitFile);
  };
  for (auto &unit:debug->compile_units()) {
    auto die=unit->getUnitDIE(false);
    auto *name=die.getName(DINameKind::ShortName);
    visit(visit,die,name ? name : "");
  }
  std::ifstream input(argv[3]);
  if (!input) return 1;
  std::map<std::string,uint64_t> addresses;
  std::string name,hex;
  while (input>>name>>hex) addresses[name]=std::stoull(hex,nullptr,16);
  if (!input.eof()) return 1;
  unsigned resolved=0,unavailable=0,changed=0;
  for (auto &function:*source) {
    if (function.isDeclaration() || !function.hasLocalLinkage() || !function.hasAddressTaken()) continue;
    auto *sp=function.getSubprogram();
    if (!sp || !sp->getFile() || !sp->getUnit()) continue;
    Origin identity{sp->getName().str(),sys::path::filename(sp->getFilename()).str(),sp->getLine(),
      sys::path::filename(sp->getUnit()->getFilename()).str()};
    auto found=native.find(identity);auto old=addresses.find(function.getName().str());
    std::set<uint64_t> matches;
    if (found!=native.end()) for (auto &[file,unit,address]:found->second)
      if (sameFile(file,normalized(sp->getFilename())) &&
          sameFile(unit,unitFile(*sp))) matches.insert(address);
    if (matches.size()!=1) {
      // Even an equal LTO suffix can refer to another source-local symbol.
      // Keep a missing identity missing rather than invent an address.
      if (old!=addresses.end()) addresses.erase(old);
      ++unavailable;continue;
    }
    auto address=*matches.begin();++resolved;
    if (old==addresses.end() || old->second!=address) {
      ++changed;
      errs()<<"native_identity\t"<<function.getName()<<'\t'<<sp->getName()
            <<'\t'<<sp->getFilename()<<':'<<sp->getLine()<<'\t'<<utohexstr(address)<<'\n';
    }
    addresses[function.getName().str()]=address;
  }
  std::ofstream output(argv[4]);
  if (!output) return 1;
  for (auto &[symbol,address]:addresses) output<<symbol<<'\t'<<utohexstr(address)<<'\n';
  errs()<<"native_identity_summary resolved="<<resolved<<" changed="<<changed
        <<" unavailable="<<unavailable<<'\n';
  return output ? 0 : 1;
}
