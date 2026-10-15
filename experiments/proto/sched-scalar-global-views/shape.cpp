// SPDX-License-Identifier: GPL-2.0-only
// Re-express a static object's scalar read through the same bounded storage.
#include "views.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <map>
using namespace llvm;
struct Symbol {unsigned count=0;std::string section;unsigned long long offset=0,size=0;};
int main(int argc,char **argv){
 if(argc!=7)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;auto *b=btf__parse(argv[2],nullptr);if(libbpf_get_error(b))return 4;
 elf_version(EV_CURRENT);int fd=open(argv[3],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);if(!elf)return 5;size_t str;elf_getshdrstrndx(elf,&str);std::map<std::string,Symbol> symbols;
 for(Elf_Scn *s=nullptr;(s=elf_nextscn(elf,s));){GElf_Shdr h;gelf_getshdr(s,&h);if(h.sh_type!=SHT_SYMTAB)continue;auto *d=elf_getdata(s,nullptr);for(unsigned i=0;i<h.sh_size/h.sh_entsize;i++){GElf_Sym sym;gelf_getsym(d,i,&sym);if(GELF_ST_TYPE(sym.st_info)!=STT_OBJECT||sym.st_shndx>=SHN_LORESERVE||sym.st_shndx==SHN_UNDEF)continue;GElf_Shdr sec;gelf_getshdr(elf_getscn(elf,sym.st_shndx),&sec);auto &v=symbols[elf_strptr(elf,h.sh_link,sym.st_name)];v.count++;v.section=elf_strptr(elf,str,sec.sh_name);v.offset=sym.st_value;v.size=sym.st_size;}}
 std::ifstream selection(argv[4]);std::ofstream views(argv[6]);std::string name;std::map<std::pair<std::string,unsigned>,GlobalVariable*> aliases;unsigned loads=0;DIBuilder debug(*m,true);auto *file=debug.createFile("scalar-global-views",".");auto *cu=debug.createCompileUnit(dwarf::DW_LANG_C,file,"checked scalar storage view prototype",false,"",0);
 while(selection>>name){auto *f=m->getFunction(name);if(!f||f->isDeclaration())return 6;for(auto &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i)){
   if(!load->getType()->isIntegerTy(32)&&!load->getType()->isIntegerTy(64))continue;int64_t offset=0;Value *root=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,m->getDataLayout());auto *g=dyn_cast<GlobalVariable>(root);if(!g||g->getSection()!=".ksyms"||offset<0||g->hasInitializer())return 7;
   std::string owner=g->getName().str();auto sym=symbols[owner];unsigned bytes=load->getType()->getIntegerBitWidth()/8;int id=btf__find_by_name_kind(b,owner.c_str(),BTF_KIND_VAR);if(id<1||sym.count!=1||offset>sym.size||bytes>sym.size-offset||sym.section.find("percpu")!=std::string::npos||sym.section.find(".init")!=std::string::npos||sym.section.find(".exit")!=std::string::npos)return 8;
   unsigned rootType=btf__type_by_id(b,id)->type;unsigned rootRecord=rootType;unqual(b,rootRecord);
   if(m->getDataLayout().getTypeAllocSize(g->getValueType())!=btf__resolve_size(b,rootType))return 9;
   unsigned type=scalar_leaf(b,rootType,offset,bytes);if(!type)return 9;
   auto *access=load->getMetadata("ebpfos.btf.access");if(!access||access->getNumOperands()!=3)return 9;
   uint64_t expected[]={rootRecord,uint64_t(offset),type};for(unsigned i=0;i<3;i++){auto *v=mdconst::dyn_extract<ConstantInt>(access->getOperand(i));if(!v||v->getZExtValue()!=expected[i])return 9;}
   View v{"__px2_read_"+owner+"_at_"+std::to_string(offset),owner,sym.section,unsigned(offset),bytes,type,sym.offset+offset};if(!valid_view(b,v))return 10;
   auto key=std::make_pair(owner,unsigned(offset));auto *&alias=aliases[key];if(!alias){alias=new GlobalVariable(*m,load->getType(),false,GlobalValue::ExternalLinkage,nullptr,v.alias);alias->setSection(".ksyms");alias->setAlignment(Align(bytes));auto *t=btf__type_by_id(b,type);unsigned encoding=btf_is_int(t)&&(btf_int_encoding(t)&BTF_INT_SIGNED)?dwarf::DW_ATE_signed:dwarf::DW_ATE_unsigned;auto *scalar=debug.createBasicType(bytes==4?"int":"unsigned long",bytes*8,encoding);alias->addDebugInfo(debug.createGlobalVariableExpression(cu,v.alias,v.alias,file,1,scalar,false,false));views<<v.alias<<' '<<v.owner<<' '<<v.offset<<' '<<v.size<<' '<<v.type<<' '<<v.section<<' '<<v.section_offset<<'\n';}
   load->setOperand(0,alias);loads++;
  }}
 debug.finalize();if(loads!=2||aliases.size()!=2)return 11;if(verifyModule(*m,&errs()))return 12;std::error_code ec;raw_fd_ostream output(argv[5],ec);if(ec)return 13;WriteBitcodeToFile(*m,output);elf_end(elf);close(fd);btf__free(b);return 0;
}
