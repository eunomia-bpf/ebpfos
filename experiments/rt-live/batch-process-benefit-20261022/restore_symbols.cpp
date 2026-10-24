// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic input recovery: append ELF symbols from this kernel's own kallsyms.
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <fcntl.h>
#include <fstream>
#include <gelf.h>
#include <libelf.h>
#include <set>
#include <string>
#include <unistd.h>
#include <vector>
struct Symbol {std::string name;uint64_t address;char type;};
int main(int argc,char **argv){
 if(argc!=4||elf_version(EV_CURRENT)==EV_NONE)return 2;
 int fd=open(argv[1],O_RDONLY);Elf *elf=fd<0?nullptr:elf_begin(fd,ELF_C_READ,nullptr);if(!elf||gelf_getclass(elf)!=ELFCLASS64)return 2;
 size_t bytes=0;const char *raw=elf_rawfile(elf,&bytes);if(!raw||bytes<sizeof(Elf64_Ehdr))return 2;
 std::vector<char> output(raw,raw+bytes);Elf64_Ehdr header;std::memcpy(&header,raw,sizeof(header));if(header.e_ident[EI_DATA]!=ELFDATA2LSB||header.e_shentsize!=sizeof(Elf64_Shdr))return 2;
 size_t count,strings;if(elf_getshdrnum(elf,&count)||elf_getshdrstrndx(elf,&strings))return 2;std::vector<Elf64_Shdr> sections(count);
 for(size_t i=0;i<count;i++)if(!gelf_getshdr(elf_getscn(elf,i),&sections[i]))return 2;
 uint64_t offsets=std::stoull(argv[3],nullptr,0);std::ifstream input(argv[2]);std::vector<Symbol> symbols;std::set<uint64_t> addresses;std::string name;char kind;
 // Linux 7.1 scripts/kallsyms.c emits signed offsets relative to each word.
 while(input>>kind>>name){
  uint64_t position=offsets+4*symbols.size();if(position>bytes||bytes-position<4)return 2;uint64_t address=0;
  for(auto &sh:sections)if((sh.sh_flags&SHF_ALLOC)&&sh.sh_type!=SHT_NOBITS&&position>=sh.sh_offset&&position-sh.sh_offset<sh.sh_size){address=sh.sh_addr+position-sh.sh_offset;break;}
  if(!address)return 2;int32_t delta;std::memcpy(&delta,raw+position,4);address+=delta;symbols.push_back({name,address,kind});addresses.insert(address);
 }
 if(symbols.empty())return 2;
 std::string sectionNames(raw+sections[strings].sh_offset,sections[strings].sh_size);unsigned tableName=sectionNames.size();sectionNames.append(".symtab",8);unsigned stringName=sectionNames.size();sectionNames.append(".strtab",8);
 std::string names(1,'\0');std::vector<Elf64_Sym> table(1);
 for(auto &symbol:symbols){
  size_t section=0;
  for(size_t i=1;i<sections.size();i++){auto &sh=sections[i];if((sh.sh_flags&SHF_ALLOC)&&sh.sh_size&&symbol.address>=sh.sh_addr&&symbol.address<sh.sh_addr+sh.sh_size){section=i;break;}}
  if(!section)for(size_t i=1;i<sections.size();i++){auto &sh=sections[i];if((sh.sh_flags&SHF_ALLOC)&&sh.sh_size&&symbol.address==sh.sh_addr+sh.sh_size){section=i;break;}}
  if(!section)continue;
  Elf64_Sym entry{};entry.st_name=names.size();names.append(symbol.name);names.push_back('\0');entry.st_info=ELF64_ST_INFO(STB_GLOBAL,(symbol.type=='t'||symbol.type=='T'||symbol.type=='W'||symbol.type=='w')?STT_FUNC:STT_OBJECT);entry.st_shndx=section;entry.st_value=symbol.address;
  auto next=addresses.upper_bound(symbol.address);uint64_t end=sections[section].sh_addr+sections[section].sh_size;if(next!=addresses.end())end=std::min(end,*next);entry.st_size=end-symbol.address;table.push_back(entry);
 }
 auto append=[&](const void *data,size_t size,unsigned align){while(output.size()%align)output.push_back(0);uint64_t offset=output.size();auto *p=static_cast<const char*>(data);output.insert(output.end(),p,p+size);return offset;};
 sections[strings].sh_offset=append(sectionNames.data(),sectionNames.size(),1);sections[strings].sh_size=sectionNames.size();
 Elf64_Shdr str{};str.sh_name=stringName;str.sh_type=SHT_STRTAB;str.sh_addralign=1;str.sh_offset=append(names.data(),names.size(),1);str.sh_size=names.size();unsigned link=sections.size();sections.push_back(str);
 Elf64_Shdr sym{};sym.sh_name=tableName;sym.sh_type=SHT_SYMTAB;sym.sh_link=link;sym.sh_info=1;sym.sh_addralign=8;sym.sh_entsize=sizeof(Elf64_Sym);sym.sh_size=table.size()*sizeof(Elf64_Sym);sym.sh_offset=append(table.data(),sym.sh_size,8);sections.push_back(sym);
 header.e_shoff=append(sections.data(),sections.size()*sizeof(Elf64_Shdr),8);header.e_shnum=sections.size();std::memcpy(output.data(),&header,sizeof(header));elf_end(elf);close(fd);
 std::ofstream file(argv[1],std::ios::binary|std::ios::trunc);file.write(output.data(),output.size());file.close();return file?0:2;
}
