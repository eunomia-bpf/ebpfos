// SPDX-License-Identifier: GPL-2.0-only
// Native child IDs are fixed by matched field and named-alias edges.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <cstdio>
#include <string>
int main(int argc,char**argv) {
 if(argc!=4)return 2;std::string mode=argv[2];auto*b=btf__new_empty();unsigned integer=btf__add_int(b,"int",4,BTF_INT_SIGNED),word=btf__add_int(b,"unsigned long",8,0);
 unsigned target=mode=="opaque-kind"?btf__add_union(b,"opaque",4):btf__add_struct(b,mode=="opaque-name"?"wrong":"opaque",4);btf__add_field(b,"payload",integer,0,0);
 // The unrelated duplicate has an incompatible complete layout. It cannot
 // change the exact target ID in an already matched enclosing record.
 btf__add_struct(b,"opaque",8);btf__add_field(b,"other",word,0,0);
 if(mode=="opaque-contract")btf__add_decl_tag(b,"target-contract",target,-1);
 unsigned pointer=btf__add_ptr(b,target),tag=btf__add_type_tag(b,mode=="pointer-tag"?"user":"rcu",target),tagged=btf__add_ptr(b,tag);
 unsigned prototype=btf__add_func_proto(b,integer);btf__add_func_param(b,"arg",pointer);unsigned callback=btf__add_ptr(b,prototype),array=btf__add_array(b,integer,pointer,2);
 for(auto entry:{std::pair<const char*,unsigned>{"plain_record",pointer},{"tagged_record",tagged},{"array_record",array},{"callback_record",callback}}) {
  unsigned record=btf__add_struct(b,entry.first,entry.second==array?16:8);btf__add_field(b,"value",entry.second,0,0);
  if(mode=="field-contract"&&std::string(entry.first)=="plain_record")btf__add_decl_tag(b,"field-contract",record,0);
 }
 if(mode=="outer-duplicate"){btf__add_struct(b,"plain_record",8);btf__add_field(b,"value",pointer,0,0);}
 unsigned atom=btf__add_struct(b,"",4);btf__add_field(b,mode=="alias-layout"?"wrong":"counter",integer,0,0);
 unsigned alias=btf__add_typedef(b,mode=="alias-name"?"wrong_alias":"atomic_cell_t",atom);
 if(mode=="alias-duplicate")btf__add_typedef(b,"atomic_cell_t",atom);
 btf__add_const(b,alias);btf__add_typedef(b,"atomic_alias_t",alias);btf__add_array(b,integer,alias,2);
 unsigned voidPointer=btf__add_ptr(b,0),node=btf__add_struct(b,"",16);btf__add_field(b,"link",voidPointer,0,0);btf__add_field(b,"counter",integer,64,0);btf__add_typedef(b,"node_alias_t",node);
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);auto*e=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;if(!e||elf_getshdrstrndx(e,&strings))return 3;
 for(Elf_Scn*s=nullptr;(s=elf_nextscn(e,s));){GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;if(!(h.sh_flags&SHF_ALLOC)||h.sh_flags&(SHF_EXECINSTR|SHF_TLS)||!h.sh_size)continue;if(btf__add_datasec(b,elf_strptr(e,strings,h.sh_name),h.sh_size)<0)return 3;}
 unsigned size;auto*data=btf__raw_data(b,&size);auto*f=fopen(argv[3],"wb");return !f||fwrite(data,1,size,f)!=size||fclose(f)?3:0;
}
