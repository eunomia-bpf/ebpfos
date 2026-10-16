// SPDX-License-Identifier: GPL-2.0-only
// Rebind allocation coordinates after the final kallsyms link, without changing
// nominal IDs, adding storage, or moving the allocated native BTF section.
#include "../btf_image.h"
#include "static_data_identity.h"
#include "flexible_storage_extent.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
using namespace ebpfos;
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  BTF old(argv[2]);if(!old.data)return 3;
  native_set::StaticDataIdentities identities(argv[1]);
  unsigned originalBytes;btf__raw_data(old.data,&originalBytes);
  btf *out=btf__new_empty();if(libbpf_get_error(out))return 3;
  unsigned matched=0,moved=0,retired=0,percpu=0,sections=0;
  for(unsigned id=1;id<btf__type_cnt(old.data);++id) {
    auto *type=old.type(id);int added;
    if(!btf_is_datasec(type))added=btf__add_type(out,old.data,type);
    else {
      auto name=old.name(id);uint64_t extent=type->size;
      std::vector<btf_var_secinfo> cells;
      if(btf_vlen(type) && !identities.sectionExtent(name,extent)) {
        fprintf(stderr,"unresolved linked section %s\n",name.c_str());return 7;
      }
      if(extent>UINT32_MAX)return 7;
      for(unsigned i=0;i<btf_vlen(type);++i) {
        auto cell=btf_var_secinfos(type)[i];auto *var=old.type(cell.type);uint64_t offset;
        if(!var || !btf_is_var(var) || !cell.size ||
            !native_set::allocatedStorageExtent(old,var->type,cell.size))return 7;
        // The configured per-CPU producer owns this virtual whole-area VAR.
        // Kallsyms must not alter its layout; do not reinterpret it as a symbol.
        if(name==".data..percpu") {
          auto *layout=old.type(old.strip(var->type));
          if(extent!=type->size || cell.offset || cell.size!=extent ||
              !layout || !btf_is_struct(layout))return 7;
          for(unsigned field=0;field<btf_vlen(layout);++field) {
            auto member=btf_members(layout)[field];
            uint64_t at=btf_member_bit_offset(layout,field);
            auto bytes=btf__resolve_size(old.data,member.type);
            if(at%8 || btf_member_bitfield_size(layout,field) || bytes<=0 ||
                !identities.location(btf__name_by_offset(old.data,member.name_off),name,bytes,offset) ||
                offset!=at/8 || offset>extent || uint64_t(bytes)>extent-offset)return 7;
          }
          cells.push_back(cell);++percpu;continue;
        }
        if(identities.absent(old.name(cell.type))) {++retired;continue;}
        if(!identities.location(old.name(cell.type),name,cell.size,offset) ||
            offset>=extent || cell.size>extent-offset) {
          fprintf(stderr,"unresolved linked allocation %s in %s\n",old.name(cell.type).c_str(),name.c_str());return 7;
        }
        ++matched;moved+=offset!=cell.offset;cell.offset=offset;cells.push_back(cell);
      }
      std::sort(cells.begin(),cells.end(),[](auto a,auto b){return a.offset<b.offset;});
      for(unsigned i=1;i<cells.size();++i)
        if(uint64_t(cells[i-1].offset)+cells[i-1].size>cells[i].offset)return 7;
      added=btf__add_datasec(out,name.c_str(),extent);
      for(auto cell:cells)if(btf__add_datasec_var_info(out,cell.type,cell.offset,cell.size)<0)return 7;
      ++sections;
    }
    if(added<0 || unsigned(added)!=id)return 7;
  }
  unsigned bytes;auto *raw=static_cast<const unsigned char *>(btf__raw_data(out,&bytes));
  if(!raw || bytes>originalBytes) {fprintf(stderr,"linked BTF would grow its allocated section\n");return 7;}
  std::vector<unsigned char> data(raw,raw+bytes);data.resize(originalBytes,0);
  // Unused empty strings preserve __start_BTF/__stop_BTF and every ELF span.
  // Numeric type IDs and all used strings retain their meaning.
  auto *header=reinterpret_cast<btf_header *>(data.data());
  if(uint64_t(header->hdr_len)+header->str_off+header->str_len!=bytes)return 7;
  header->str_len+=originalBytes-bytes;
  btf *check=btf__new(data.data(),data.size());if(libbpf_get_error(check))return 7;
  btf__free(check);
  FILE *file=fopen(argv[3],"wb");if(!file)return 8;
  bool okay=fwrite(data.data(),1,data.size(),file)==data.size();okay=fclose(file)==0 && okay;
  printf("types=%u sections=%u matched=%u moved=%u retired=%u percpu=%u bytes=%u\n",
      btf__type_cnt(old.data)-1,sections,matched,moved,retired,percpu,originalBytes);
  btf__free(out);return okay?0:8;
}
