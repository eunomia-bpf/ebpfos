// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/DebugInfo/DWARF/DWARFDataExtractor.h"
#include "llvm/DebugInfo/DWARF/DWARFDebugLine.h"
#include "llvm/DebugInfo/DWARF/DWARFDie.h"

namespace ebpfos::native_set {
// Declaration matching needs file identities, never the address/line matrix.
// DWARF 5 puts the complete file table in the prologue. Older line programs
// can append files with DW_LNE_define_file and still use LLVM's full parser.
inline const llvm::DWARFDebugLine::LineTable *sourceLineTable(
    llvm::DWARFContext &context,llvm::DWARFUnit &unit,
    llvm::DWARFDebugLine::LineTable &files) {
  using namespace llvm;
  if(unit.getVersion()<5)return context.getLineTableForUnit(&unit);
  auto offset=dwarf::toSectionOffset(unit.getUnitDIE().find(dwarf::DW_AT_stmt_list));
  if(!offset)return nullptr;
  uint64_t position=*offset+unit.getLineTableOffset();
  if(position>=unit.getLineSection().Data.size())return nullptr;
  DWARFDataExtractor data(context.getDWARFObj(),unit.getLineSection(),
      unit.isLittleEndian(),unit.getAddressByteSize());
  if(auto error=files.Prologue.parse(data,&position,context.getWarningHandler(),context,&unit)) {
    context.getWarningHandler()(std::move(error));
    return nullptr;
  }
  if(files.Prologue.getVersion()<5)return context.getLineTableForUnit(&unit);
  return &files;
}
} // namespace ebpfos::native_set
