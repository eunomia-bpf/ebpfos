// SPDX-License-Identifier: GPL-2.0-only
// Keep generated VAR/DATASEC descriptions consistent with the actual ELF.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <map>
#include <set>
#include <string>
#include <vector>
#include "global_storage_views.h"
#include "finalize_btf.h"
#include "flexible_storage_extent.h"

struct Allocation { std::string name,section; uint64_t offset,size; };
int main(int argc,char **argv) {
  if(argc!=3 && (argc!=4 || std::strcmp(argv[3],"--typed-storage")))return 2;
  elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);
  btf *input=btf__parse(argv[2],nullptr);
  if(!elf || !input || libbpf_get_error(input))return 3;
  size_t strings; if(elf_getshdrstrndx(elf,&strings))return 4;
  std::vector<Allocation> objects;Elf_Scn *section=nullptr;
  while((section=elf_nextscn(elf,section))) {
    GElf_Shdr header;if(!gelf_getshdr(section,&header))return 4;
    if(header.sh_type!=SHT_SYMTAB)continue;
    auto *data=elf_getdata(section,nullptr);if(!data || !header.sh_entsize)return 4;
    for(size_t i=0;i<header.sh_size/header.sh_entsize;++i) {
      GElf_Sym symbol; if(!gelf_getsym(data,i,&symbol))return 4;
      if(GELF_ST_TYPE(symbol.st_info)!=STT_OBJECT || !symbol.st_size ||
         symbol.st_shndx==SHN_UNDEF || symbol.st_shndx>=SHN_LORESERVE)continue;
      GElf_Shdr area;if(!gelf_getshdr(elf_getscn(elf,symbol.st_shndx),&area))return 4;
      if(symbol.st_value<area.sh_addr || symbol.st_value-area.sh_addr>area.sh_size ||
         symbol.st_size>area.sh_size-(symbol.st_value-area.sh_addr)) {
        std::fprintf(stderr,"omitted allocation with incompatible ELF extent: %s\n",
            elf_strptr(elf,header.sh_link,symbol.st_name));
        continue;
      }
      objects.push_back({elf_strptr(elf,header.sh_link,symbol.st_name),
          elf_strptr(elf,strings,area.sh_name),symbol.st_value-area.sh_addr,symbol.st_size});
    }
  }
  unsigned total=btf__type_cnt(input);std::set<unsigned> remove;
  std::map<unsigned,std::vector<btf_var_secinfo>> sections;
  for(unsigned id=1;id<total;++id) {
    auto *type=btf__type_by_id(input,id);if(!btf_is_datasec(type))continue;
    auto &cells=sections[id];uint64_t end=0;
    for(unsigned i=0;i<btf_vlen(type);++i) {
      auto cell=btf_var_secinfos(type)[i];auto *var=btf__type_by_id(input,cell.type);
      if(!var || !btf_is_var(var))return 5;
      const char *name=btf__name_by_offset(input,var->name_off);
      const char *area=btf__name_by_offset(input,type->name_off);
      int64_t bytes=btf__resolve_size(input,var->type);
      bool flexible=ebpfos::native_set::flexibleStorageElement(input,var->type,cell.size);
      unsigned matches=0;
      for(auto &object:objects)
        matches+=object.name==name && object.section==area && object.offset==cell.offset &&
            object.size==cell.size && bytes>=0 &&
            ebpfos::native_set::allocatedStorageExtent(input,var->type,object.size);
      if(flexible && btf_var(var)->linkage!=BTF_VAR_STATIC &&
          btf_var(var)->linkage!=BTF_VAR_GLOBAL_ALLOCATED)matches=0;
      // A flexible tail has a proven allocation extent beyond the C record.
      // Do not publish an aliased view of those additional bytes.
      if(flexible)for(auto &object:objects)
        if(object.section==area &&
            (object.name!=name || object.offset!=cell.offset || object.size!=cell.size) &&
            uint64_t(cell.offset)<object.offset+object.size &&
            object.offset<uint64_t(cell.offset)+cell.size)matches=0;
      // LTO can shrink an object without changing its source DWARF type.
      // Such a VAR must not claim its old source extent in the live image.
      // A checked flexible-array allocation is larger, not a shrunk object.
      if(matches!=1 || cell.offset<end || !cell.size || cell.offset>=type->size ||
         cell.size>type->size-cell.offset) {
        remove.insert(cell.type);
        std::printf("removed VAR %u %s %s offset=%u size=%u source_size=%lld matches=%u\n",
            cell.type,name,area,cell.offset,cell.size,(long long)bytes,matches);
        continue;
      }
      cells.push_back(cell);end=uint64_t(cell.offset)+cell.size;
    }
  }
  // Variable-specific annotations cannot retain an omitted allocation as a
  // dangling type reference. Other type and function contracts stay intact.
  for(unsigned id=1;id<total;++id) {
    auto *type=btf__type_by_id(input,id);
    if(btf_is_decl_tag(type) && remove.count(type->type))remove.insert(id);
  }
  btf *output=btf__new_empty();if(!output || libbpf_get_error(output))return 6;
  std::vector<unsigned> ids(total);unsigned next=1;
  for(unsigned id=1;id<total;++id)if(!remove.count(id))ids[id]=next++;
  auto remap=[&](unsigned &id) {if(id>=total || (id && !ids[id]))return false;id=ids[id];return true;};
  for(unsigned id=1;id<total;++id) {
    if(remove.count(id))continue;
    auto *old=btf__type_by_id(input,id);int added;
    if(btf_is_datasec(old)) {
      added=btf__add_datasec(output,btf__name_by_offset(input,old->name_off),old->size);
      for(auto cell:sections[id]) {
        if(remove.count(cell.type))continue;
        if(btf__add_datasec_var_info(output,ids[cell.type],cell.offset,cell.size)<0)return 6;
      }
    } else added=btf__add_type(output,input,old);
    if(added<0 || unsigned(added)!=ids[id])return 6;
    auto *type=const_cast<btf_type *>(btf__type_by_id(output,added));
    unsigned kind=btf_kind(type);
    if(kind==BTF_KIND_PTR || kind==BTF_KIND_TYPEDEF || kind==BTF_KIND_CONST ||
       kind==BTF_KIND_VOLATILE || kind==BTF_KIND_RESTRICT || kind==BTF_KIND_FUNC ||
       kind==BTF_KIND_FUNC_PROTO || kind==BTF_KIND_VAR || kind==BTF_KIND_DECL_TAG ||
       kind==BTF_KIND_TYPE_TAG)if(!remap(type->type))return 7;
    if(btf_is_array(type)) {
      auto *array=const_cast<struct btf_array *>(btf_array(type));
      if(!remap(array->type) || !remap(array->index_type))return 7;
    }
    if(btf_is_struct(type) || btf_is_union(type))
      for(unsigned i=0;i<btf_vlen(type);++i)
        if(!remap(const_cast<btf_member *>(btf_members(type))[i].type))return 7;
    if(btf_is_func_proto(type))
      for(unsigned i=0;i<btf_vlen(type);++i)
        if(!remap(const_cast<btf_param *>(btf_params(type))[i].type))return 7;
  }
  if(argc==4) {
    int views=ebpfos::native_set::describeGlobalStorageViews(output);
    if(views<0)return 7;
    std::printf("described %d original global storage views\n",views);
  }
  unsigned before=btf__type_cnt(output);
  if(ebpfos::native_set::finalizeBtf(output))return 7;
  std::printf("finalized native BTF: %u -> %u types before ID resolution\n",
      before,btf__type_cnt(output));
  unsigned size;const void *bytes=btf__raw_data(output,&size);
  FILE *file=fopen(argv[2],"wb");if(!bytes || !file)return 8;
  bool written=fwrite(bytes,1,size,file)==size && fclose(file)==0;
  std::printf("kept %u types; removed %zu invalid allocation descriptions\n",btf__type_cnt(output)-1,remove.size());
  btf__free(output);btf__free(input);elf_end(elf);close(fd);return written ? 0 : 8;
}
