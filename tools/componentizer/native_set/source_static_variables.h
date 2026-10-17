// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "static_data_identity.h"
#include "../program_storage.h"
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/DebugInfo/DWARF/DWARFDebugLine.h"
#include "llvm/DebugInfo/DWARF/DWARFDie.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Support/DataExtractor.h"
#include <functional>
#include <set>
#include <tuple>

namespace ebpfos::native_set {
// Compiler-local symbol suffixes are not C declaration identities. Match only
// read-only uses of a file-static declaration with an exact source checksum,
// C name and line, then require one real native allocation. Ordinary storage
// binding still checks its complete BTF/source type, section and extent.
class SourceStaticVariables {
public:
  using Key=std::tuple<std::string,unsigned,std::string>;
private:
  const char *path;
  const StaticDataIdentities &allocations;
  std::map<Key,std::set<uint64_t>> addresses;
  bool loaded=false;
public:
  static std::optional<Key> sourceKey(llvm::GlobalVariable &global,bool valueExpression=false) {
    llvm::SmallVector<llvm::DIGlobalVariableExpression *,2> descriptions;
    ebpfos::sourceGlobalDebug(global,descriptions);
    return sourceKey(descriptions,valueExpression);
  }
  static std::optional<Key> sourceKey(llvm::ArrayRef<llvm::DIGlobalVariableExpression *> descriptions,
      bool valueExpression=false,llvm::StringRef externalSymbol={}) {
    using namespace llvm;
    std::optional<Key> result;
    for(auto *description:descriptions) {
      auto *variable=description->getVariable();auto *file=variable->getFile();
      auto checksum=file ? file->getChecksum():std::nullopt;
      // Representation matching may also identify an original external C
      // declaration which whole-image optimization has compressed. Unlike
      // static-symbol recovery, that use must retain its exact linkage name;
      // the caller separately checks the native allocation and value encoding.
      auto linkage=variable->getLinkageName().empty() ? variable->getName() : variable->getLinkageName();
      if((!variable->isLocalToUnit() &&
          (externalSymbol.empty() || linkage!=externalSymbol)) || variable->getName().empty() ||
          !variable->getLine() || !checksum || checksum->Kind!=DIFile::CSK_MD5 ||
          (!isa_and_nonnull<DICompileUnit>(variable->getScope()) && !isa_and_nonnull<DIFile>(variable->getScope())) ||
          (!valueExpression && description->getExpression()->getNumElements()))return {};
      Key key{checksum->Value.str(),variable->getLine(),variable->getName().str()};
      if(result && *result!=key)return {};
      result=key;
    }
    return result;
  }
  static std::optional<Key> nativeKey(llvm::DWARFDie die,
      const llvm::DWARFDebugLine::LineTable *line) {
    using namespace llvm;
    if(!line || !line->Prologue.ContentTypes.HasMD5 ||
        die.getTag()!=dwarf::DW_TAG_variable || !die.getParent() ||
        die.getParent().getTag()!=dwarf::DW_TAG_compile_unit)return {};
    auto file=dwarf::toUnsigned(die.find(dwarf::DW_AT_decl_file));
    auto number=dwarf::toUnsigned(die.find(dwarf::DW_AT_decl_line));
    auto *name=die.getName(DINameKind::ShortName);
    if(!file || !number || !*number || *number>UINT32_MAX || !name ||
        !line->Prologue.hasFileAtIndex(*file))return {};
    auto &entry=line->Prologue.getFileNameEntry(*file);
    return Key{entry.Checksum.digest().str().str(),unsigned(*number),name};
  }
private:
  static bool readUses(llvm::GlobalVariable &global) {
    using namespace llvm;
    SmallVector<Value *,16> work{&global};SmallPtrSet<Value *,16> seen;
    for(unsigned n=0;n<work.size();++n) {
      auto *value=work[n];if(!seen.insert(value).second)continue;
      for(auto *user:value->users()) {
        if(auto *load=dyn_cast<LoadInst>(user)) {
          if(load->getPointerOperand()==value)continue;
        } else if(auto *gep=dyn_cast<GEPOperator>(user)) {
          if(gep->getPointerOperand()==value) {work.push_back(cast<Value>(user));continue;}
        } else if(auto *cast=dyn_cast<BitCastOperator>(user)) {
          if(cast->getOperand(0)==value) {work.push_back(llvm::cast<Value>(user));continue;}
        }
        return false;
      }
    }
    return true;
  }
  void load() {
    using namespace llvm;
    loaded=true;if(!path || !*path)return;
    auto object=object::ObjectFile::createObjectFile(path);
    if(!object){consumeError(object.takeError());return;}
    auto context=DWARFContext::create(*object->getBinary());
    for(auto &unit:context->compile_units()) {
      auto *line=context->getLineTableForUnit(unit.get());
      if(!line || !line->Prologue.ContentTypes.HasMD5)continue;
      std::function<void(DWARFDie,unsigned)> visit=[&](DWARFDie die,unsigned depth) {
        if(depth>128)return;
        if(auto key=nativeKey(die,line)) {
            auto locations=die.getLocations(dwarf::DW_AT_location);
            if(!locations)consumeError(locations.takeError());
            else if(locations->size()==1 && !locations->front().Range) {
              auto bytes=locations->front().Expr;DataExtractor::Cursor cursor(0);
              DataExtractor data(bytes,object->getBinary()->isLittleEndian(),unit->getAddressByteSize());
              auto op=data.getU8(cursor);std::optional<uint64_t> address;
              if(op==dwarf::DW_OP_addr)address=data.getAddress(cursor);
              else if(op==dwarf::DW_OP_addrx) {
                uint64_t index=data.getULEB128(cursor);
                if(index<=UINT32_MAX)if(auto value=unit->getAddrOffsetSectionItem(index))address=value->Address;
              }
              auto failure=cursor.takeError();
              if(failure)consumeError(std::move(failure));
              else if(address && cursor.tell()==bytes.size()) {
                addresses[*key].insert(*address);
              }
            }
        }
        for(auto child:die.children())visit(child,depth+1);
      };
      visit(unit->getUnitDIE(false),0);
    }
  }
public:
  SourceStaticVariables(const char *image,const StaticDataIdentities &objects):path(image),allocations(objects) {}
  std::optional<std::string> find(llvm::GlobalVariable &global) {
    if(global.getAddressSpace() || global.isThreadLocal() ||
        !global.getValueType()->isSized() || !readUses(global))return {};
    auto key=sourceKey(global);if(!key)return {};
    for(auto &other:global.getParent()->globals())
      if(&other!=&global && sourceKey(other)==key)return {};
    if(!loaded)load();
    auto found=addresses.find(*key);
    if(found==addresses.end() || found->second.size()!=1)return {};
    auto &layout=global.getParent()->getDataLayout();
    auto bytes=layout.getTypeAllocSize(global.getValueType());
    if(bytes.isScalable())return {};
    auto object=allocations.allocationAt(*found->second.begin(),bytes.getFixedValue());
    return object ? std::optional<std::string>(object->name):std::nullopt;
  }
};
} // namespace ebpfos::native_set
