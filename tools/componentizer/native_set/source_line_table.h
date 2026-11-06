// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/DebugInfo/DWARF/DWARFDataExtractor.h"
#include "llvm/DebugInfo/DWARF/DWARFDebugLine.h"
#include "llvm/DebugInfo/DWARF/DWARFDie.h"

namespace ebpfos::native_set {
// Declaration matching needs file identities, never the address/line matrix.
// Checksum matching needs only this prologue: old DW_LNE_define_file entries
// have no MD5. Path-based matching of older DWARF still uses the full parser.
inline const llvm::DWARFDebugLine::LineTable *sourceLinePrologue(
    llvm::DWARFContext &context,llvm::DWARFUnit &unit,
    llvm::DWARFDebugLine::LineTable &files) {
  using namespace llvm;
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
  return &files;
}
} // namespace ebpfos::native_set
