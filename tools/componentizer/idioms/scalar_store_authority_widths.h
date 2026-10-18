// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scalar_write_region.h"
#include <map>
#include <set>
#include <tuple>

namespace ebpfos {
// Code generation can split a scalar store or join stores within one scalar
// field. Describe those widths only inside this function's existing source
// write coverage. Never cross an ordinary BTF field boundary, padding, a pointer slot
// or an unsupported union/bitfield. This grants no additional written byte,
// stored-value fact, field read fact or permission to another function.
inline unsigned scalarStoreAuthorityWidths(const BTF &image,
    std::set<std::tuple<unsigned,uint64_t,unsigned>> &declarations) {
  std::map<unsigned,std::set<uint64_t>> covered;
  for(auto [root,offset,bytes]:declarations) {
    if(!bytes || bytes>8 || offset>UINT64_MAX-bytes)continue;
    for(unsigned byte=0;byte<bytes;++byte)covered[root].insert(offset+byte);
  }
  unsigned added=0;
  for(const auto &[root,bytes]:covered)for(uint64_t offset:bytes)
    for(unsigned width:{1u,2u,4u,8u}) {
      if(offset>UINT64_MAX-width || declarations.count({root,offset,width}))continue;
      bool complete=true;
      for(unsigned byte=0;byte<width && complete;++byte)
        complete=bytes.count(offset+byte);
      std::set<unsigned> active;
      if(complete && scalarWriteRegion(image,root,offset,width,active,true,true))
        added+=declarations.emplace(root,offset,width).second;
    }
  return added;
}
} // namespace ebpfos
