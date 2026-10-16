// SPDX-License-Identifier: GPL-2.0-only
// Fixture vocabulary only; the allocations and source types come from C/DWARF.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <cstdio>
#include <cstring>
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 const char *mode=argv[2];btf *b=btf__new_empty();
 auto enumeration=[&](const char *name,bool sign,bool wide,const char *a,long long av,
                      const char *z,unsigned long long zv) {
  int id=wide?btf__add_enum64(b,name,8,sign):btf__add_enum(b,name,4);
  auto *t=const_cast<btf_type *>(btf__type_by_id(b,id));if(sign)t->info|=1U<<31;
  if(wide){btf__add_enum64_value(b,a,av);btf__add_enum64_value(b,z,zv);}
  else{btf__add_enum_value(b,a,av);btf__add_enum_value(b,z,zv);}
  return id;
 };
 unsigned p=enumeration(!strcmp(mode,"name")?"other":"positive",false,false,"POS_ZERO",0,"POS_LAST",!strcmp(mode,"value")?8:7);
 if(!strcmp(mode,"sign"))const_cast<btf_type *>(btf__type_by_id(b,p))->info|=1U<<31;
 unsigned n=enumeration("negative",true,false,"NEG_FIRST",-3,"NEG_LAST",5);
 enumeration("high",false,false,"HIGH_ZERO",0,"HIGH_LAST",0x80000000ULL);
 enumeration("wide_signed",true,true,"WIDE_NEG",-1,"WIDE_POS",0x100000000ULL);
 enumeration("wide_unsigned",false,true,"WIDE_ZERO",0,"WIDE_HIGH",0x8000000000000000ULL);
 unsigned rec=btf__add_struct(b,"enum_record",8);btf__add_field(b,"positive",p,0,0);btf__add_field(b,"negative",n,32,0);
 btf__add_const(b,p);
 unsigned cyc=btf__add_struct(b,"enum_cycle",16);btf__add_field(b,"value",p,0,0);btf__add_field(b,"next",cyc+1,64,0);btf__add_ptr(b,cyc);
 unsigned anon=enumeration("",false,false,"ANON_FIRST",0,"ANON_LAST",9);
 btf__add_struct(b,"enum_anonymous",4);btf__add_field(b,"value",anon,0,0);
 if(!strcmp(mode,"contract"))btf__add_decl_tag(b,"enum-contract",p,-1);
 if(!strcmp(mode,"field-contract"))btf__add_decl_tag(b,"field-contract",rec,0);
 if(!strcmp(mode,"width"))const_cast<btf_type *>(btf__type_by_id(b,p))->size=2;
 if(!strcmp(mode,"enumerator"))btf_enum(btf__type_by_id(b,p))[1].name_off=btf_enum(btf__type_by_id(b,p))[0].name_off;
 if(!strcmp(mode,"count")) { // A complete native type has an extra enumerator.
  enumeration("positive",false,false,"POS_ZERO",0,"POS_LAST",7);
  btf__add_enum_value(b,"POS_EXTRA",12);
  // Replace every edge to the old spelling with this incompatible type.
  const_cast<btf_type *>(btf__type_by_id(b,p))->name_off=0;
 }
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);size_t names;
 if(!elf||elf_getshdrstrndx(elf,&names))return 3;
 for(Elf_Scn *s=nullptr;(s=elf_nextscn(elf,s));) {
  GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;
  if((h.sh_flags&SHF_ALLOC)&&!(h.sh_flags&(SHF_EXECINSTR|SHF_TLS))&&h.sh_size)
   if(btf__add_datasec(b,elf_strptr(elf,names,h.sh_name),h.sh_size)<0)return 3;
 }
 unsigned size;auto *bytes=btf__raw_data(b,&size);FILE *f=fopen(argv[3],"wb");
 return !f||fwrite(bytes,1,size,f)!=size||fclose(f)?3:0;
}
