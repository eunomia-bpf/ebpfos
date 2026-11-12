// SPDX-License-Identifier: GPL-2.0-only
// Native vocabulary and complete retained-type comparison for encoded cells.
#include "../btf_image.h"
#include "global_storage_views.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
using namespace ebpfos;
using namespace llvm;
static std::vector<std::string> names(const BTF &b,unsigned id,std::vector<char> &bytes) {
  auto *t=b.type(id);size_t size=sizeof(*t);unsigned count=btf_vlen(t);
  switch(btf_kind(t)) {
    case BTF_KIND_INT:case BTF_KIND_VAR:case BTF_KIND_DECL_TAG:size+=4;break;
    case BTF_KIND_ARRAY:size+=sizeof(struct btf_array);break;
    case BTF_KIND_STRUCT:case BTF_KIND_UNION:size+=count*sizeof(struct btf_member);break;
    case BTF_KIND_ENUM:size+=count*sizeof(struct btf_enum);break;
    case BTF_KIND_ENUM64:size+=count*sizeof(struct btf_enum64);break;
    case BTF_KIND_FUNC_PROTO:size+=count*sizeof(struct btf_param);break;
    case BTF_KIND_DATASEC:size+=count*sizeof(struct btf_var_secinfo);break;
  }
  bytes.assign(reinterpret_cast<const char *>(t),reinterpret_cast<const char *>(t)+size);
  auto *copy=reinterpret_cast<btf_type *>(bytes.data());std::vector<std::string> result;
  auto capture=[&](unsigned &offset){result.push_back(btf__name_by_offset(b.data,offset));offset=0;};
  capture(copy->name_off);
  for(unsigned i=0;i<count;++i) {
    if(btf_is_struct(copy)||btf_is_union(copy))capture(const_cast<struct btf_member *>(btf_members(copy))[i].name_off);
    else if(btf_is_enum(copy))capture(const_cast<struct btf_enum *>(btf_enum(copy))[i].name_off);
    else if(btf_is_enum64(copy))capture(const_cast<struct btf_enum64 *>(btf_enum64(copy))[i].name_off);
    else if(btf_is_func_proto(copy))capture(const_cast<struct btf_param *>(btf_params(copy))[i].name_off);
  }
  return result;
}
int main(int argc,char **argv) {
  if(argc==5 && StringRef(argv[1])=="contract") {
    BTF image(argv[2]);if(!image.data)return 3;
    auto ids=image.find(BTF_KIND_VAR,"ordinary");if(ids.size()!=1)return 3;
    unsigned target=ids.front();std::string kind=argv[4];
    if(kind=="wrapper")target=image.type(target)->type;
    if(kind=="physical")target=native_set::globalStorageValue(image.data,image.type(target)->type);
    if(!target || btf__add_decl_tag(image.data,"extra-value-contract",target,-1)<0)return 3;
    unsigned size;auto *bytes=btf__raw_data(image.data,&size);FILE *out=fopen(argv[3],"wb");
    return !out || fwrite(bytes,1,size,out)!=size || fclose(out) ? 3:0;
  }
  if(argc==5 && (StringRef(argv[1])=="coordinate" || StringRef(argv[1])=="extent" || StringRef(argv[1])=="variable-contract")) {
    BTF image(argv[2]);if(!image.data)return 3;unsigned selected=0;
    for(unsigned id:image.find(BTF_KIND_VAR,argv[3])) {if(selected)return 3;selected=id;}
    if(!selected)return 3;
    if(StringRef(argv[1])=="variable-contract") {
      if(btf__add_decl_tag(image.data,"unknown-variable-contract",selected,-1)<0)return 3;
    } else for(unsigned id=1;id<btf__type_cnt(image.data);++id) {
      auto *section=btf__type_by_id(image.data,id);if(!btf_is_datasec(section))continue;
      for(unsigned i=0;i<btf_vlen(section);++i)
        if(btf_var_secinfos(section)[i].type==selected) {
          auto &cell=const_cast<btf_var_secinfo *>(btf_var_secinfos(section))[i];
          if(StringRef(argv[1])=="extent")++cell.size;else ++cell.offset;
        }
    }
    unsigned size;auto *bytes=btf__raw_data(image.data,&size);FILE *out=fopen(argv[4],"wb");
    return !out || fwrite(bytes,1,size,out)!=size || fclose(out) ? 3:0;
  }
  if(argc==5 && StringRef(argv[1])=="vocabulary") {
    btf *image=btf__new_empty();std::string mode=argv[3];unsigned legacy=0,storageRecord=0;
    std::string legacyName="legacy_words";unsigned legacyBytes=16;
    btf__add_int(image,"int",4,mode=="wrong-logical"?0:BTF_INT_SIGNED);
    if(StringRef(mode).starts_with("source-definitions")) {
      btf__add_int(image,"_Bool",1,BTF_INT_BOOL);
      unsigned word=btf__add_int(image,"unsigned long",8,0);btf__add_ptr(image,0);
      unsigned parent=btf__add_struct(image,"source_split",16);
      btf__add_field(image,"unused",1,0,0);
      btf__add_field(image,"value",word,mode=="source-definitions-offset"?32:64,0);
      if(mode=="source-definitions-contract")btf__add_decl_tag(image,"unknown-storage-contract",parent,-1);
      unsigned container=btf__add_struct(image,"source_container",32);
      btf__add_field(image,"head",word,0,0);btf__add_field(image,"member",parent,64,0);
      btf__add_field(image,"tail",word,192,0);
      btf__add_decl_tag(image,mode=="source-definitions-container-align"?"bpf:abi-align:16":"bpf:abi-align:8",container,-1);
      if(mode=="source-definitions-container-contract")btf__add_decl_tag(image,"unknown-container-contract",container,-1);
      btf__add_struct(image,"bpf_subprog_arg_info",8);
      btf__add_field(image,"has_btf_offset",1,0,0);btf__add_field(image,"btf_offset",1,32,0);
    }
    if(mode!="no-byte")btf__add_int(image,"unsigned char",1,BTF_INT_CHAR);
    if(mode=="flexible-logical") {
      unsigned word=btf__add_int(image,"unsigned long",8,0);
      unsigned tail=btf__add_array(image,1,2,0);
      unsigned record=btf__add_struct(image,"flexible_record",8);
      btf__add_field(image,"head",word,0,0);btf__add_field(image,"tail",tail,64,0);
      legacyName="flexible";legacyBytes=8;
      legacy=btf__add_var(image,legacyName.c_str(),BTF_VAR_GLOBAL_ALLOCATED,record);
    }
    btf__add_volatile(image,1);
    if(mode=="values") {
      btf__add_int(image,"unsigned long",8,0);btf__add_ptr(image,0);
      unsigned cookie=btf__add_int(image,"unsigned long long",8,0);
      unsigned prototype=btf__add_func_proto(image,0);btf__add_func_param(image,"cookie",cookie);
      btf__add_func(image,"bpf_throw",BTF_FUNC_GLOBAL,prototype);
    }
    if(StringRef(mode).starts_with("fragments")) {
      unsigned half=btf__add_int(image,"unsigned short",2,0);
      unsigned word=btf__add_int(image,"unsigned long",8,0);
      unsigned pointer=btf__add_ptr(image,0);
      unsigned inner=btf__add_struct(image,"fragment_inner",16);
      btf__add_field(image,"first",word,0,0);btf__add_field(image,"second",word,64,0);
      unsigned record=btf__add_struct(image,"fragment_record",32);
      btf__add_field(image,"number",half,0,0);btf__add_field(image,"inner",inner,64,0);
      btf__add_field(image,"pointer",pointer,192,0);
      btf__add_decl_tag(image,"bpf:abi-align:8",inner,-1);
      btf__add_decl_tag(image,"bpf:abi-align:8",record,-1);
      if(mode=="fragments-contract")btf__add_decl_tag(image,"extra-value-contract",record,0);
      unsigned array=btf__add_array(image,1,word,2);
      storageRecord=record;
      if(mode!="fragments-type-only" && !StringRef(mode).starts_with("fragments-fresh"))
        legacy=btf__add_var(image,"legacy_words",BTF_VAR_GLOBAL_ALLOCATED,array);
    }
    elf_version(EV_CURRENT);int fd=open(argv[2],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;
    if(!elf || elf_getshdrstrndx(elf,&strings))return 3;
    uint64_t legacyAddress=0,storageAddress=0;unsigned storageSection=0;
    if(legacy || storageRecord)for(Elf_Scn *section=nullptr;(section=elf_nextscn(elf,section));) {
      GElf_Shdr h;gelf_getshdr(section,&h);if(h.sh_type!=SHT_SYMTAB)continue;
      auto *data=elf_getdata(section,nullptr);
      for(unsigned i=0;i<h.sh_size/h.sh_entsize;++i) {
        GElf_Sym symbol;if(!gelf_getsym(data,i,&symbol))return 3;
        const char *name=elf_strptr(elf,h.sh_link,symbol.st_name);
        if(name==legacyName)legacyAddress=symbol.st_value;
        if(!strcmp(name,"whole")) {storageAddress=symbol.st_value;storageSection=symbol.st_shndx;}
      }
    }
    unsigned freshVar=0;
    if(StringRef(mode).starts_with("fragments-fresh")) {
      freshVar=btf__add_var(image,"whole",mode=="fragments-fresh-local"?BTF_VAR_STATIC:BTF_VAR_GLOBAL_ALLOCATED,storageRecord);
      if(mode=="fragments-fresh-contract")btf__add_decl_tag(image,"unknown-allocation-contract",freshVar,-1);
    }
    for(Elf_Scn *section=nullptr;(section=elf_nextscn(elf,section));) {
      GElf_Shdr h;if(!gelf_getshdr(section,&h))return 3;
      if(mode=="fragments-type-only")continue;
      if(h.sh_flags&SHF_ALLOC && !(h.sh_flags&(SHF_EXECINSTR|SHF_TLS)) && h.sh_size) {
        if(btf__add_datasec(image,elf_strptr(elf,strings,h.sh_name),h.sh_size)<0)return 3;
        if(freshVar && elf_ndxscn(section)==storageSection)
          if(btf__add_datasec_var_info(image,freshVar,storageAddress-h.sh_addr+(mode=="fragments-fresh-offset"),mode=="fragments-fresh-extent"?31:32)<0)return 3;
        if(legacy && legacyAddress>=h.sh_addr && legacyAddress-h.sh_addr<h.sh_size)
          if(btf__add_datasec_var_info(image,legacy,legacyAddress-h.sh_addr,legacyBytes)<0)return 3;
      }
    }
    unsigned size;auto *data=btf__raw_data(image,&size);FILE *out=fopen(argv[4],"wb");
    if(!out || fwrite(data,1,size,out)!=size || fclose(out))return 3;
    btf__free(image);elf_end(elf);close(fd);return 0;
  }
  if(argc==4 && (StringRef(argv[1])=="compare" || StringRef(argv[1])=="graphs")) {
    bool allowRebase=StringRef(argv[1])=="graphs";unsigned sectionsRebased=0;
    BTF before(argv[2]),after(argv[3]);if(!before.data||!after.data)return 3;
    unsigned count=btf__type_cnt(before.data);if(btf__type_cnt(after.data)<count)return 4;
    for(unsigned id=1;id<count;++id) {
      auto *a=before.type(id),*b=after.type(id);
      if(btf_is_datasec(a)) {
        if(!btf_is_datasec(b)||before.name(id)!=after.name(id))return 5;
        bool rebased=a->size!=b->size;
        for(unsigned j=0;j<btf_vlen(a);++j) {
          auto old=btf_var_secinfos(a)[j];bool found=false;
          for(unsigned k=0;k<btf_vlen(b);++k)found|=!memcmp(&old,&btf_var_secinfos(b)[k],sizeof(old));
          rebased|=!found;
        }
        if(rebased && !allowRebase)return 5;
        sectionsRebased+=rebased;
      } else {
        std::vector<char> aBytes,bBytes;
        if(names(before,id,aBytes)!=names(after,id,bBytes)||aBytes!=bBytes) {errs()<<"changed retained type "<<id<<'\n';return 6;}
      }
    }
    outs()<<json::Value(json::Object{{"retained_types",count-1},
        {"lost_or_changed_non_datasec_types",0},{"datasec_rebased",sectionsRebased}})<<'\n';return 0;
  }
  if(argc!=3 || StringRef(argv[1])!="read")return 2;
  BTF image(argv[2]);if(!image.data)return 3;json::Array rows;
  std::set<unsigned> allocated,encoded;std::map<unsigned,unsigned> allocationBytes;
  for(unsigned id=1;id<btf__type_cnt(image.data);++id) {
    auto *type=image.type(id);
    if(btf_is_datasec(type))for(unsigned k=0;k<btf_vlen(type);++k) {
      auto cell=btf_var_secinfos(type)[k];allocated.insert(cell.type);allocationBytes[cell.type]=cell.size;
    }
    if(btf_is_decl_tag(type) && image.name(id)=="ebpfos.storage.encoded_value")encoded.insert(type->type);
  }
  for(unsigned id=1;id<btf__type_cnt(image.data);++id) {
    auto *var=image.type(id);if(!btf_is_var(var))continue;
    auto value=native_set::globalStorageValue(image.data,var->type);if(!value)value=var->type;
    auto *type=image.type(value);unsigned contracts=encoded.count(id);
    rows.push_back(json::Object{{"symbol",image.name(id)},{"var",id},{"value",value},
        {"bytes",int64_t(btf__resolve_size(image.data,value))},{"encoded_contracts",contracts},{"allocated",allocated.count(id)!=0},
        {"allocation_bytes",allocationBytes[id]},
        {"unsigned_cell",btf_is_int(type)&&!(btf_int_encoding(type)&~BTF_INT_CHAR)}});
  }
  outs()<<json::Value(std::move(rows))<<'\n';return 0;
}
