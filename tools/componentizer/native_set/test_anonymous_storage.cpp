// SPDX-License-Identifier: GPL-2.0-only
// Native type vocabulary; allocations and DWARF come from real C objects.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <string>
int main(int argc,char **argv) {
 if(argc!=4)return 2;std::string mode=argv[2];auto *b=btf__new_empty();
 unsigned integer=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 unsigned byte=btf__add_int(b,"unsigned char",1,0);
 auto anonymous=[&](){unsigned id=btf__add_struct(b,"",4);btf__add_field(b,mode=="anonymous-name"?"different":"counter",integer,0,0);return id;};
 unsigned atom=anonymous(),atomic=btf__add_typedef(b,"atomic",atom);
 unsigned wrapped=btf__add_struct(b,"wrapped",4);btf__add_field(b,"enabled",atomic,0,0);
 if(mode=="duplicate-root"){btf__add_struct(b,"wrapped",4);btf__add_field(b,"enabled",atomic,0,0);}
 unsigned bytes=btf__add_struct(b,"",2);btf__add_field(b,"locked",byte,0,0);btf__add_field(b,"pending",byte,8,0);
 unsigned both=btf__add_union(b,mode=="union-name"?"different":"",mode=="union-size"?8:4);
 btf__add_field(b,"val",atomic,0,0);btf__add_field(b,mode=="member-name"?"different":"",bytes,mode=="union-offset"?8:0,0);
 unsigned nested=btf__add_struct(b,"nested",4);btf__add_field(b,"",both,0,0);
 unsigned code=btf__add_struct(b,"",4);btf__add_field(b,"value",integer,0,0);
 unsigned qualified=btf__add_const(b,code),ptr=btf__add_ptr(b,mode=="pointer-qualifier"?code:qualified);
 unsigned reference=btf__add_struct(b,"reference",8);btf__add_field(b,"item",ptr,0,0);
 unsigned arr=btf__add_array(b,integer,code,mode=="array-bound"?3:2);
 unsigned matrix=btf__add_struct(b,"matrix",8);btf__add_field(b,"cells",arr,0,0);
 unsigned recursivePointer=btf__type_cnt(b);btf__add_ptr(b,recursivePointer+2);
 unsigned link=btf__add_struct(b,"",16);btf__add_field(b,"next",recursivePointer,0,0);btf__add_field(b,"value",integer,64,0);
 unsigned recursive=btf__add_struct(b,"recursive",16);btf__add_field(b,"link",link,0,0);
 unsigned owner=btf__add_struct(b,"owner",4);btf__add_field(b,"cell",code,0,0);btf__add_typedef(b,"owned",owner);
 if(mode=="duplicate-anonymous"){anonymous();btf__add_union(b,"",4);btf__add_field(b,"val",atomic,0,0);btf__add_field(b,"",bytes,0,0);}
 if(mode=="type-contract")btf__add_decl_tag(b,"unproven-contract",atom,-1);
 if(mode=="field-contract")btf__add_decl_tag(b,"unproven-field",both,1);
 // Unanchored anonymous roots remain refused, including qualified/array/pointer roots.
 unsigned unanchored=btf__add_struct(b,"",4);btf__add_field(b,"orphan",integer,0,0);
 unsigned unanchoredPtr=btf__add_ptr(b,unanchored);btf__add_typedef(b,"orphan_pointer",unanchoredPtr);
 btf__add_array(b,integer,unanchored,2);
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;
 if(!elf || elf_getshdrstrndx(elf,&strings))return 3;
 for(Elf_Scn *section=nullptr;(section=elf_nextscn(elf,section));) {
  GElf_Shdr h;if(!gelf_getshdr(section,&h))return 4;
  if(h.sh_flags&SHF_ALLOC && !(h.sh_flags&(SHF_EXECINSTR|SHF_TLS)) && h.sh_size)
   if(btf__add_datasec(b,elf_strptr(elf,strings,h.sh_name),h.sh_size)<0)return 4;
 }
 unsigned size;auto *data=btf__raw_data(b,&size);FILE *out=fopen(argv[3],"wb");
 if(!out || fwrite(data,1,size,out)!=size || fclose(out))return 5;
 btf__free(b);elf_end(elf);close(fd);return 0;
}
