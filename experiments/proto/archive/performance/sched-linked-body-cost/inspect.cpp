// SPDX-License-Identifier: GPL-2.0-only
// Read the shared linked object; generate only native timing fixture declarations.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Module.h>
#include <llvm/Support/SourceMgr.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <fstream>
#include <map>
#include <set>
using namespace llvm;
static bool used(Argument &argument) {
 for(auto *user:argument.users())if(!isa<DbgInfoIntrinsic>(user))return true;
 return false;
}
static const btf_type *base(btf *b,unsigned id) {
 for(unsigned i=0;i<32;i++) {
  auto *t=btf__type_by_id(b,id);if(!t)return nullptr;
  if(!btf_is_mod(t)&&!btf_is_typedef(t)&&!btf_is_type_tag(t))return t;
  id=t->type;
 }
 return nullptr;
}
static std::string spelling(btf *b,unsigned id) {
 if(!id)return "void";
 auto *t=base(b,id);if(!t)return {};
 if(btf_is_ptr(t))return "void *";
 if(btf_is_enum(t))return t->size==4?"unsigned int":"";
 if(!btf_is_int(t))return {};
 if(btf_int_encoding(t)&BTF_INT_BOOL)return "bool";
 switch(t->size){case 1:return "unsigned char";case 2:return "unsigned short";case 4:return "unsigned int";case 8:return "U64";default:return {};}
}
struct Symbol {unsigned count=0;std::string section;unsigned long long address=0;};
int main(int argc,char **argv) {
 if(argc!=6)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 auto *b=btf__parse(argv[2],nullptr);if(libbpf_get_error(b))return 4;
 elf_version(EV_CURRENT);int fd=open(argv[2],O_RDONLY);auto *elf=elf_begin(fd,ELF_C_READ,nullptr);if(!elf)return 5;
 size_t strings;elf_getshdrstrndx(elf,&strings);std::map<std::string,Symbol> symbols;
 for(Elf_Scn *section=nullptr;(section=elf_nextscn(elf,section));) {
  GElf_Shdr header;gelf_getshdr(section,&header);if(header.sh_type!=SHT_SYMTAB)continue;
  auto *data=elf_getdata(section,nullptr);
  for(unsigned i=0;i<header.sh_size/header.sh_entsize;i++) {
   GElf_Sym symbol;gelf_getsym(data,i,&symbol);if(GELF_ST_TYPE(symbol.st_info)!=STT_FUNC||!symbol.st_size||symbol.st_shndx==SHN_UNDEF)continue;
   auto *owner=elf_getscn(elf,symbol.st_shndx);GElf_Shdr definition;if(!owner||!gelf_getshdr(owner,&definition))continue;
   auto &row=symbols[elf_strptr(elf,header.sh_link,symbol.st_name)];row.count++;row.address=symbol.st_value;row.section=elf_strptr(elf,strings,definition.sh_name);
  }
 }
 std::ifstream selection(argv[3]);std::ofstream header(argv[4]),report(argv[5]);
 report<<"function,status,slot,source_id,native_arguments,compiled_arguments,result_bits,native_section,native_address\n";
 std::string id,name;unsigned slot=0;
 while(selection>>id>>name) {
  auto *f=module->getFunction(name);std::string reason,types,arguments;unsigned resultBits=0,count=0;
  if(!f||f->isDeclaration())reason="missing_compiled_definition";
  int nativeId=btf__find_by_name_kind(b,name.c_str(),BTF_KIND_FUNC);const btf_type *prototype=nullptr;
  if(nativeId<1)reason="missing_native_prototype";
  else prototype=btf__type_by_id(b,btf__type_by_id(b,nativeId)->type);
  if(!prototype||!btf_is_func_proto(prototype))reason="invalid_native_prototype";
  auto &symbol=symbols[name];if(symbol.count!=1)reason="missing_or_ambiguous_native_symbol";
  else if(symbol.section.find(".init")!=std::string::npos||symbol.section.find(".exit")!=std::string::npos)reason="retired_native_section";
  if(reason.empty()) {
   count=btf_vlen(prototype);if(f->isVarArg()||count!=f->arg_size()||count>5)reason="register_argument_count";
   auto result=spelling(b,prototype->type);if(result.empty()||result=="void *")reason="unsupported_result";
   if(f->getReturnType()->isIntegerTy())resultBits=f->getReturnType()->getIntegerBitWidth();
   else if(!f->getReturnType()->isVoidTy())reason="unsupported_compiled_result";
   if((result=="void")!=f->getReturnType()->isVoidTy())reason="result_mismatch";
   for(auto &instruction:instructions(f)) {
    if(isa<DbgInfoIntrinsic>(instruction))continue;
    bool arithmeticIntrinsic=false;
    if(auto *intrinsic=dyn_cast<IntrinsicInst>(&instruction))
     arithmeticIntrinsic=intrinsic->getIntrinsicID()==Intrinsic::umax||intrinsic->getIntrinsicID()==Intrinsic::umin;
    if(instruction.mayReadOrWriteMemory()||(isa<CallBase>(instruction)&&!arithmeticIntrinsic)||isa<AllocaInst>(instruction))reason="not_pure_scalar_body";
   }
   if(count==f->arg_size())for(unsigned i=0;i<count;i++) {
    auto type=spelling(b,btf_params(prototype)[i].type);auto &arg=*f->getArg(i);
    if(type.empty()||type=="void")reason="unsupported_native_argument";
    if(type=="void *") {
     if(used(arg))reason="used_pointer_argument";
    }else if(!arg.getType()->isIntegerTy())reason="not_scalar_argument";
    if(i){types+=",";arguments+=",";}
    types+=type+" a"+std::to_string(i);arguments+=type=="void *"?"(void *)0":"("+type+")r.args["+std::to_string(i)+"]";
   }
   if(reason.empty()) {
    if(!count)types="void";
    // The result is observed at its actual width. Void bodies contribute zero.
    header<<"MEMBER("<<slot<<","<<id<<",\""<<name<<"\","<<result<<",("<<types<<"),("<<arguments<<"),"<<(result=="void"?0:1)<<","<<resultBits<<","<<symbol.address<<"ULL)\n";
   }
  }
  report<<name<<','<<(reason.empty()?"selected":reason)<<','<<(reason.empty()?std::to_string(slot++):"")<<','<<id<<','<<count<<','<<(f?f->arg_size():0)<<','<<resultBits<<','<<symbol.section<<','<<symbol.address<<'\n';
 }
 if(!slot)return 6;
 outs()<<"selected,"<<slot<<'\n';elf_end(elf);close(fd);btf__free(b);return 0;
}
