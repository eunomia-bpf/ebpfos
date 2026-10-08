// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"

namespace ebpfos {
// A byte-memory argument contract is sufficient only for closed scalar views.
// The caller must supply the entire original BTF extent. The contract grants
// no kernel identity, reference, pointer-field access or additional lifetime.
inline bool scalarRecordSpan(const BTF &image, unsigned id, uint64_t offset,
                             uint64_t bytes, std::set<unsigned> active = {}) {
  id = image.strip(id);
  auto *type = image.type(id);
  int64_t size = type ? btf__resolve_size(image.data, id) : -1;
  if (!bytes || size <= 0 || offset >= uint64_t(size) ||
      bytes > uint64_t(size) - offset || !active.insert(id).second) return false;
  if (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type)) return true;
  if (btf_is_array(type)) {
    auto *array = btf_array(type);
    int64_t width = btf__resolve_size(image.data, array->type);
    return width > 0 && offset / width < array->nelems &&
        scalarRecordSpan(image, array->type, offset % width, bytes, active);
  }
  if (!btf_is_struct(type)) return false; // No union or pointer representation.
  for (unsigned i = 0; i < btf_vlen(type); ++i) {
    unsigned bits = btf_member_bit_offset(type, i);
    if (bits % 8 || btf_member_bitfield_size(type, i)) continue;
    uint64_t start = bits / 8;
    if (offset >= start && scalarRecordSpan(image, btf_members(type)[i].type,
                                           offset - start, bytes, active)) return true;
  }
  return false;
}

inline bool boundedRecordWriter(llvm::Argument &argument, const BTF &image,
                                unsigned record) {
  using namespace llvm;
  if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace()) return false;
  const auto &layout = argument.getParent()->getParent()->getDataLayout();
  SmallVector<std::pair<Value *, int64_t>, 16> pending{{&argument, 0}};
  DenseMap<Value *, int64_t> seen;
  bool writes = false;
  while (!pending.empty()) {
    auto [value, offset] = pending.pop_back_val();
    auto [found, inserted] = seen.try_emplace(value, offset);
    if (!inserted) { if (found->second != offset) return false; continue; }
    for (User *user : value->users()) {
      if (isa<DbgVariableIntrinsic>(user)) continue;
      // Keep NULL-sensitive interfaces and address comparisons unchanged.
      if (isa<ICmpInst>(user)) return false;
      if (auto *gep = dyn_cast<GetElementPtrInst>(user)) {
        if (gep->getPointerOperand() != value || gep->getPointerAddressSpace()) return false;
        APInt next(layout.getIndexSizeInBits(0), offset, true);
        if (!gep->accumulateConstantOffset(layout, next) || !next.isSignedIntN(64)) return false;
        pending.push_back({gep, next.getSExtValue()}); continue;
      }
      if (auto *cast = dyn_cast<BitCastInst>(user)) {
        if (!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace()) return false;
        pending.push_back({cast, offset}); continue;
      }
      Value *pointer = nullptr; Type *scalar = nullptr; bool write = false;
      if (auto *load = dyn_cast<LoadInst>(user)) {
        pointer = load->getPointerOperand(); scalar = load->getType();
      } else if (auto *store = dyn_cast<StoreInst>(user)) {
        pointer = store->getPointerOperand(); scalar = store->getValueOperand()->getType(); write = true;
      } else if (auto *rmw = dyn_cast<AtomicRMWInst>(user)) {
        pointer = rmw->getPointerOperand(); scalar = rmw->getValOperand()->getType(); write = true;
      } else if (auto *cmp = dyn_cast<AtomicCmpXchgInst>(user)) {
        pointer = cmp->getPointerOperand(); scalar = cmp->getNewValOperand()->getType(); write = true;
      }
      if (pointer != value || !scalar || !scalar->isIntegerTy() || offset < 0) return false;
      TypeSize bytes = layout.getTypeStoreSize(scalar);
      if (bytes.isScalable() || !scalarRecordSpan(image, record, offset, bytes.getFixedValue())) return false;
      writes |= write;
    }
  }
  return writes;
}
} // namespace ebpfos
