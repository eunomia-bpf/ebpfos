// SPDX-License-Identifier: GPL-2.0-only
#include "views.h"
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <map>
#include <cstdio>
#include <cstdint>
static std::map<std::string,uint64_t> symbols(const char *path){std::map<std::string,uint64_t> out;elf_version(EV_CURRENT);int fd=open(path,O_RDONLY);auto *elf=elf_begin(fd,ELF_C_READ,nullptr);if(!elf)return {};for(Elf_Scn *s=nullptr;(s=elf_nextscn(elf,s));){GElf_Shdr h;gelf_getshdr(s,&h);if(h.sh_type!=SHT_SYMTAB)continue;auto *d=elf_getdata(s,nullptr);for(unsigned i=0;i<h.sh_size/h.sh_entsize;i++){GElf_Sym sym;gelf_getsym(d,i,&sym);if(GELF_ST_TYPE(sym.st_info)==STT_OBJECT)out[elf_strptr(elf,h.sh_link,sym.st_name)]=sym.st_value;}}elf_end(elf);close(fd);return out;}
int main(int argc,char **argv){
 if(argc!=4)return 2;auto *a=btf__parse(argv[1],nullptr),*b=btf__parse(argv[2],nullptr);if(libbpf_get_error(a)||libbpf_get_error(b))return 3;auto views=read_views(argv[3]);if(views.size()!=2||btf__type_cnt(b)!=btf__type_cnt(a)+2)return 4;
 unsigned raw_a_size,raw_b_size;auto *raw_a=(const char*)btf__raw_data(a,&raw_a_size),*raw_b=(const char*)btf__raw_data(b,&raw_b_size);auto *header_a=(const btf_header*)raw_a,*header_b=(const btf_header*)raw_b;unsigned strings_a_size=header_a->str_len,strings_b_size=header_b->str_len;auto *strings_a=raw_a+header_a->hdr_len+header_a->str_off,*strings_b=raw_b+header_b->hdr_len+header_b->str_off;if(strings_b_size<strings_a_size||memcmp(strings_a,strings_b,strings_a_size))return 5;
 for(unsigned id=1;id<btf__type_cnt(a);id++){auto *x=btf__type_by_id(a,id),*y=btf__type_by_id(b,id);
  // Compare complete original type records by their adjacent raw positions.
  auto *next=id+1<btf__type_cnt(a)?btf__type_by_id(a,id+1):btf__type_by_id(b,btf__type_cnt(a));
  auto *next_b=btf__type_by_id(b,id+1);size_t span;
  if(id+1<btf__type_cnt(a))span=(const char*)next-(const char*)x;
  else span=(const char*)next_b-(const char*)y;
  if(span>65536||memcmp(x,y,span))return 6;
 }
 auto values=symbols(argv[2]);puts("alias,owner,offset,size,native_scalar_type,address_matches,bounds_checked,readonly");
 for(auto &v:views){int id=btf__find_by_name_kind(b,v.alias.c_str(),BTF_KIND_VAR);if(!valid_view(b,v)||id<1||btf__type_by_id(b,id)->type!=v.type||!values.count(v.alias)||!values.count(v.owner)||values[v.alias]!=values[v.owner]+v.offset)return 7;printf("%s,%s,%u,%u,%u,1,1,1\n",v.alias.c_str(),v.owner.c_str(),v.offset,v.size,v.type);}
 fprintf(stderr,"all %u original type records and %u string bytes identical\n",btf__type_cnt(a)-1,strings_a_size);btf__free(a);btf__free(b);return 0;
}
