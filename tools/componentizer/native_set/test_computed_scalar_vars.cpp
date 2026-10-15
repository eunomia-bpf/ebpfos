// SPDX-License-Identifier: GPL-2.0-only
// Minimal retained scalar vocabulary and real ELF section extents for host tests.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <map>
#include <string>
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);
  size_t strings;if(!elf || elf_getshdrstrndx(elf,&strings))return 3;
  auto *types=btf__new_empty();btf__add_int(types,"_Bool",1,BTF_INT_BOOL);
  btf__add_int(types,"u8",1,0);btf__add_int(types,"u16",2,0);
  unsigned u32=btf__add_int(types,"u32",4,0);btf__add_int(types,"u64",8,0);btf__add_const(types,u32);
  Elf_Scn *section=nullptr;
  while((section=elf_nextscn(elf,section))) {
    GElf_Shdr h;if(!gelf_getshdr(section,&h))return 4;
    if(!(h.sh_flags&SHF_ALLOC) || h.sh_flags&(SHF_EXECINSTR|SHF_TLS) || !h.sh_size)continue;
    if(btf__add_datasec(types,elf_strptr(elf,strings,h.sh_name),h.sh_size)<0)return 4;
  }
  unsigned bytes;const void *raw=btf__raw_data(types,&bytes);FILE *out=fopen(argv[2],"wb");
  if(!out || fwrite(raw,1,bytes,out)!=bytes || fclose(out))return 5;
  btf__free(types);elf_end(elf);close(fd);return 0;
}
