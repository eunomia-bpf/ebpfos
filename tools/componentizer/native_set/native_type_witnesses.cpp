// SPDX-License-Identifier: GPL-2.0-only
// Retain actual C declaration types without recompiling existing native code.
#include "../component_link/unit_types.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/GlobalVariable.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Object/ELFObjectFile.h>
#include <llvm/Object/ObjectFile.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/Path.h>
#include <llvm/TargetParser/Triple.h>
#include <llvm/Transforms/Utils/ModuleUtils.h>
#include <fstream>
#include <map>
#include <stdexcept>
using namespace llvm;
using namespace llvm::object;
int main(int argc,char **argv)try {
 if(argc==4&&StringRef(argv[1])=="--check-data-object") {
  auto object=ObjectFile::createObjectFile(argv[2]);
  if(!object)throw std::runtime_error(toString(object.takeError()));
  json::Array empty;uint64_t data=0;
  for(auto section:object->getBinary()->sections()) {
   if(section.isText()) {

    auto name=section.getName();if(!name)throw std::runtime_error("unreadable code section");
    empty.push_back(name->str());
   }else if(ELFSectionRef(section).getFlags()&ELF::SHF_ALLOC)data+=section.getSize();
  }
  std::ofstream report(argv[3]);report<<formatv("{0:2}\n",json::Value(json::Object{
   {"valid",true},{"empty_code_sections",std::move(empty)},
   {"allocated_data_bytes",data}})).str();return report?0:2;
 }
 
 if(argc!=7) {
  errs()<<"native-type-witnesses DECLARATIONS.bc NATIVE_SOURCE.bc AGGREGATE.o OUT.bc ALIASES.tsv REPORT\n";return 2;
 }
 LLVMContext context;SMDiagnostic diagnostic;
 auto source=parseIRFile(argv[1],diagnostic,context),native=parseIRFile(argv[2],diagnostic,context);
 if(!source||!native){diagnostic.print(argv[0],errs());return 1;}
 if(source->getTargetTriple()!=native->getTargetTriple()||
    source->getDataLayout()!=native->getDataLayout()||
    Triple(source->getTargetTriple()).getArch()!=Triple::x86_64||
    !Triple(source->getTargetTriple()).isOSLinux())throw std::runtime_error("different native targets");
 auto object=ObjectFile::createObjectFile(argv[3]);
 if(!object)throw std::runtime_error(toString(object.takeError()));
 auto &binary=*object->getBinary();auto *elf=dyn_cast<ELFObjectFileBase>(&binary);
 if(!elf||elf->getEType()!=ELF::ET_REL||elf->getEMachine()!=ELF::EM_X86_64)
  throw std::runtime_error("requires the native x86-64 machine aggregate");
 struct Symbol {SectionRef section;uint64_t offset,size;bool function;};
 std::map<std::string,std::vector<Symbol>> symbols;
 for(auto symbol:binary.symbols()) {
  auto name=symbol.getName();auto section=symbol.getSection();
  auto address=symbol.getAddress();auto type=symbol.getType();
  if(!name||!section||!address||!type)throw std::runtime_error("unreadable native symbol");
  if(*section==binary.section_end())continue;
  symbols[name->str()].push_back({**section,*address-(*section)->getAddress(),
      ELFSymbolRef(symbol).getSize(),*type==SymbolRef::ST_Function});
 }
 Module output("native C declaration types",context);
 output.setTargetTriple(source->getTargetTriple());output.setDataLayout(source->getDataLayout());
 if(auto *flags=source->getNamedMetadata("llvm.module.flags"))
  for(auto *node:flags->operands())output.getOrInsertNamedMetadata("llvm.module.flags")->addOperand(node);
 std::ofstream aliases(argv[5]);if(!aliases)return 2;
 SmallVector<GlobalValue *,8> retained;std::set<DICompileUnit *> units;
 json::Array records;unsigned accepted=0;
 for(auto &global:source->globals()) {
  if(!global.getName().starts_with("__ebpfos_source_function_type_"))continue;
  auto *function=global.hasInitializer()?dyn_cast<Function>(global.getInitializer()->stripPointerCasts()):nullptr;
  auto *original=function?native->getFunction(function->getName()):nullptr;
  std::string reason;
  if(!function||!original||function->isDeclaration()||original->isDeclaration())reason="missing_source_definition";
  auto found=function?symbols.find(function->getName().str()):symbols.end();
  if(reason.empty()&&(found==symbols.end()||!found->second[0].function||
     !found->second[0].section.isText()||!found->second[0].size))reason="nonunique_native_function";
  SmallVector<DIGlobalVariableExpression *,1> debug;global.getDebugInfo(debug);
  auto *unit=!debug.empty()?dyn_cast_or_null<DICompileUnit>(debug[0]->getVariable()->getScope()):nullptr;
  if(reason.empty()&&(!unit||!global.getValueType()->isPointerTy()))reason="missing_C_pointer_variable";
  json::Object record{{"variable",global.getName().str()},
   {"function",function?function->getName().str():""},
   {"status",reason.empty()?"retained":"refused"},{"reason",reason}};
  if(reason.empty()) {
   auto alias="__ebpfos_source_type_target_"+
       global.getName().drop_front(StringRef("__ebpfos_source_function_type_").size()).str();

   auto &symbol=found->second[0];auto section=symbol.section.getName();
   if(!section)throw std::runtime_error(toString(section.takeError()));
   // A relocation label names the existing entry; it is not another function
   // or replacement slot. The variable's actual C pointer type stays in DI.
   auto *target=new GlobalVariable(output,Type::getInt8Ty(context),true,
       GlobalValue::ExternalLinkage,nullptr,alias);
   auto *pointer=new GlobalVariable(output,global.getValueType(),true,GlobalValue::InternalLinkage,
       target,global.getName());
   pointer->copyAttributesFrom(&global);pointer->copyMetadata(&global,0);
   retained.push_back(pointer);units.insert(unit);
   aliases<<alias<<'\t'<<section->str()<<'\t'<<symbol.offset<<'\t'<<function->getName().str()<<'\n';
   record["native_alias"]=alias;++accepted;
  }
  records.push_back(std::move(record));
 }
 for(auto *unit:units)output.getOrInsertNamedMetadata("llvm.dbg.cu")->addOperand(unit);
 appendToCompilerUsed(output,retained);
 
 std::error_code error;raw_fd_ostream bitcode(argv[4],error,sys::fs::OF_None);
 if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(output,bitcode);
 std::ofstream report(argv[6]);report<<formatv("{0:2}\n",json::Value(json::Object{
  {"retained",accepted},{"defined_functions",0},{"rows",std::move(records)}})).str();
 return aliases&&report?0:2;
}catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
