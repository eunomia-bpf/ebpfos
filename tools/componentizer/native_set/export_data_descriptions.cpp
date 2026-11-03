// SPDX-License-Identifier: GPL-2.0-only
// Describe real strong ELF objects through their configured C typeof witnesses.
// COMMON descriptions resolve to those objects; they supply no new storage.
#include "data_descriptions.h"
#include "../btf/btf_debug_types.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <map>
#include <set>
using namespace llvm;
namespace {
using ebpfos::Address;
using ebpfos::ImageTypes;
#include "../btf/btf_storage_types.h"
}
struct Allocation { std::string section; uint64_t size; };
static bool scalarStorage(Type *type) {
  if(auto *integer=dyn_cast<IntegerType>(type))return integer->getBitWidth()==8 ||
      integer->getBitWidth()==16 || integer->getBitWidth()==32 || integer->getBitWidth()==64;
  if(auto *array=dyn_cast<ArrayType>(type))return scalarStorage(array->getElementType());
  auto *record=dyn_cast<StructType>(type);
  if(!record || record->isOpaque() || record->isPacked() || !record->getNumElements())return false;
  for(auto *element:record->elements())if(!scalarStorage(element))return false;
  return true;
}
int main(int argc,char **argv) {
  if(argc==5 && StringRef(argv[1])=="attach") {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
    if(!module)return 1;
    ebpfos::ImageTypes types(argv[3],module->getDataLayout());
    unsigned count=ebpfos::native_set::materializeImageDataDescriptions<ebpfos::DebugTypes>(*module,types,
        [&](Type *type,unsigned id){return matchesStorage(types,type,id);});
    if(verifyModule(*module,&errs()))return 1;
    std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 1;
    WriteBitcodeToFile(*module,output);outs()<<count<<'\n';return 0;
  }
  if(argc!=4){errs()<<"usage: export-data-descriptions CAPTURE_BC MATCHING_ELF OUTPUT_BC\n"
      "  attach SOURCE_BC MATCHING_ELF OUTPUT_BC\n";return 2;}
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  elf_version(EV_CURRENT);int fd=open(argv[2],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);
  if(!elf)return 1;size_t strings;if(elf_getshdrstrndx(elf,&strings))return 1;
  std::map<std::string,SmallVector<Allocation,2>> allocations;
  for(Elf_Scn *section=nullptr;(section=elf_nextscn(elf,section));) {
    GElf_Shdr h;if(!gelf_getshdr(section,&h))return 1;if(h.sh_type!=SHT_SYMTAB)continue;
    auto *data=elf_getdata(section,nullptr);if(!data || !h.sh_entsize)return 1;
    for(size_t i=0;i<h.sh_size/h.sh_entsize;++i) {
      GElf_Sym s;if(!gelf_getsym(data,i,&s))return 1;
      if(s.st_shndx==SHN_UNDEF || s.st_shndx>=SHN_LORESERVE)continue;
      GElf_Shdr a;if(!gelf_getshdr(elf_getscn(elf,s.st_shndx),&a))return 1;
      if(!(a.sh_flags&SHF_ALLOC) || (a.sh_flags&SHF_EXECINSTR) ||
          GELF_ST_TYPE(s.st_info)!=STT_OBJECT || GELF_ST_BIND(s.st_info)!=STB_GLOBAL || !s.st_size)continue;
      if(s.st_value<a.sh_addr || s.st_value-a.sh_addr>a.sh_size || s.st_size>a.sh_size-(s.st_value-a.sh_addr))return 1;
      allocations[elf_strptr(elf,h.sh_link,s.st_name)].push_back({elf_strptr(elf,strings,a.sh_name),s.st_size});
    }
  }
  auto *units=module->getNamedMetadata("llvm.dbg.cu");
  if(!units || units->getNumOperands()!=1)return 1;
  auto *unit=cast<DICompileUnit>(units->getOperand(0));DIBuilder debug(*module,true,unit);
  SmallVector<GlobalVariable *,8> witnesses,keep;
  for(auto &global:module->globals())if(global.getName().starts_with("__ebpfos_data_type_"))witnesses.push_back(&global);
  json::Array rows;std::set<GlobalVariable *> described;
  for(auto *witness:witnesses) {
    auto *global=witness->hasInitializer()?dyn_cast<GlobalVariable>(witness->getInitializer()->stripPointerCasts()):nullptr;
    SmallVector<DIGlobalVariableExpression *,1> info;witness->getDebugInfo(info);
    json::Object row{{"witness",witness->getName().str()},{"symbol",global?global->getName().str():""}};
    auto refuse=[&](StringRef why){row["status"]="refused";row["reason"]=why.str();rows.push_back(std::move(row));};
    if(!global || !global->isDeclaration() || !global->hasExternalLinkage() || global->isConstant() ||
        global->isThreadLocal() || global->getAddressSpace() || info.size()!=1 ||
        info[0]->getExpression()->getNumElements() || !described.insert(global).second){refuse("ambiguous or nonordinary source declaration");continue;}
    auto *variable=info[0]->getVariable();auto *pointer=dyn_cast<DIDerivedType>(variable->getType());
    auto *type=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type && pointer->getAnnotations().empty()?pointer->getBaseType():nullptr;
    auto found=allocations.find(global->getName().str());
    if(found==allocations.end() || found->second.size()!=1){refuse("no unique strong allocated ELF object");continue;}
    auto allocation=found->second[0];StringRef section(allocation.section);
    if(section.starts_with(".init") || section.starts_with(".exit") || section.contains("percpu")) {refuse("nonpersistent or per-CPU object");continue;}
    if(!ebpfos::native_set::scalarDataDescription(type) || !scalarStorage(global->getValueType()) || !variable->getAnnotations().empty()){refuse("not a complete scalar-only source type");continue;}
    Type *storage=global->getValueType();bool completed=false;
    if(auto *array=dyn_cast<ArrayType>(storage);array && !array->getNumElements()) {
      auto *description=dyn_cast<DICompositeType>(type);
      auto size=module->getDataLayout().getTypeAllocSize(array->getElementType());
      if(!description || description->getTag()!=dwarf::DW_TAG_array_type ||
          description->getElements().size()!=1 || !size || size.isScalable() || allocation.size%size.getFixedValue()) {
        refuse("unsupported incomplete-array declaration");continue;
      }
      uint64_t count=allocation.size/size.getFixedValue();
      auto *range=dyn_cast<DISubrange>(description->getElements()[0]);
      auto *oldCount=range?range->getCount().dyn_cast<ConstantInt *>():nullptr;
      if(!count || count>INT32_MAX || (oldCount && !oldCount->isMinusOne() && !oldCount->isZero())) {refuse("conflicting array bound");continue;}
      storage=ArrayType::get(array->getElementType(),count);
      type=debug.createArrayType(allocation.size*8,description->getAlignInBits(),description->getBaseType(),
          debug.getOrCreateArray({debug.getOrCreateSubrange(0,count)}));completed=true;
    }
    if(!storage->isSized() || module->getDataLayout().getTypeAllocSize(storage)!=allocation.size ||
        ebpfos::native_set::scalarDataBits(type)!=allocation.size*8) {refuse("source and ELF extents differ");continue;}
    if(storage!=global->getValueType()) {
      auto *next=new GlobalVariable(*module,storage,false,GlobalValue::ExternalLinkage,nullptr,"");
      next->copyAttributesFrom(global);next->takeName(global);global->replaceAllUsesWith(next);global->eraseFromParent();global=next;
    }
    global->setInitializer(Constant::getNullValue(storage));global->setLinkage(GlobalValue::CommonLinkage);
    global->setVisibility(GlobalValue::DefaultVisibility);global->setDSOLocal(false);
    global->addDebugInfo(debug.createGlobalVariableExpression(unit,global->getName(),global->getName(),variable->getFile(),variable->getLine(),type,false,true));
    keep.push_back(global);
    row["status"]="described";row["bytes"]=allocation.size;row["section"]=allocation.section;row["completed_array"]=completed;rows.push_back(std::move(row));
  }
  removeFromUsedLists(*module,[](Constant *){return true;});
  for(auto *witness:witnesses) { witness->removeDeadConstantUsers();if(!witness->use_empty())return 1;witness->eraseFromParent(); }
  SmallPtrSet<GlobalVariable *,8> retained(keep.begin(),keep.end());
  for(auto it=module->global_begin();it!=module->global_end();) {
    auto &global=*it++;if(retained.contains(&global))continue;
    if(!global.use_empty()){errs()<<"unexpected capture dependency\n";return 1;}global.eraseFromParent();
  }
  for(auto &function:*module)if(!function.isDeclaration())return 1;
  debug.finalize();if(verifyModule(*module,&errs()))return 1;
  std::error_code ec;raw_fd_ostream output(argv[3],ec);if(ec)return 1;WriteBitcodeToFile(*module,output);
  outs()<<formatv("{0:2}\n",json::Value(std::move(rows)));elf_end(elf);close(fd);
}
