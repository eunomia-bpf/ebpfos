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
static std::string filename(const DIFile *file) {
 if(!file)return {};
 SmallString<256> path;
 if(!sys::path::is_absolute(file->getFilename()))path=file->getDirectory();
 sys::path::append(path,file->getFilename());sys::path::remove_dots(path,true);
 return path.str().str();
}
static bool nominal(DIType *a,DIType *b,std::set<std::pair<DIType *,DIType *>> &seen) {
 if(a==b)return true;
 if(!a||!b)return false;
 if(!seen.emplace(a,b).second)return true;
 if(auto *x=dyn_cast<DIDerivedType>(a)) {
  auto *y=dyn_cast<DIDerivedType>(b);return y&&nominal(x->getBaseType(),y->getBaseType(),seen);
 }
 if(auto *x=dyn_cast<DISubroutineType>(a)) {
  auto *y=dyn_cast<DISubroutineType>(b);if(!y)return false;
  auto left=x->getTypeArray(),right=y->getTypeArray();if(left.size()!=right.size())return false;
  for(unsigned i=0;i<left.size();++i)if(!nominal(dyn_cast_or_null<DIType>(left[i]),
      dyn_cast_or_null<DIType>(right[i]),seen))return false;
 }
 if(auto *x=dyn_cast<DICompositeType>(a)) {
  auto *y=dyn_cast<DICompositeType>(b);if(!y)return false;
  if(x->getTag()!=dwarf::DW_TAG_array_type&&(x->getName()!=y->getName()||
     x->getLine()!=y->getLine()||filename(x->getFile())!=filename(y->getFile())))return false;
  if(!nominal(x->getBaseType(),y->getBaseType(),seen))return false;
  auto left=x->getElements(),right=y->getElements();if(left.size()!=right.size())return false;
  for(unsigned i=0;i<left.size();++i)if(auto *type=dyn_cast<DIType>(left[i]))
   if(!nominal(type,dyn_cast<DIType>(right[i]),seen))return false;
 }
 return true;
}
static bool attributes(AttributeSet a,AttributeSet b) {
 if(a.getNumAttributes()!=b.getNumAttributes())return false;
 auto next=b.begin();
 for(auto x:a) {
  auto y=*next++;
  if(x.isStringAttribute()||y.isStringAttribute()) {
   if(!x.isStringAttribute()||!y.isStringAttribute()||x.getKindAsString()!=y.getKindAsString()||
      x.getValueAsString()!=y.getValueAsString())return false;
  }else {
   if(x.getKindAsEnum()!=y.getKindAsEnum()||x.isTypeAttribute()!=y.isTypeAttribute()||
      x.isIntAttribute()!=y.isIntAttribute())return false;
   if(x.isTypeAttribute()) {
    std::set<std::pair<Type *,Type *>> seen;
    if(!component_link::sameUnitType(x.getValueAsType(),y.getValueAsType(),seen))return false;
   }else if(x.isIntAttribute()&&x.getValueAsInt()!=y.getValueAsInt())return false;
  }
 }return true;
}
static bool declaration(Function &a,Function &b) {
 auto *x=a.getSubprogram(),*y=b.getSubprogram();
 if(!x||!y||!x->getFile()||!y->getFile()||x->getName()!=y->getName()||
    x->getLine()!=y->getLine()||filename(x->getFile())!=filename(y->getFile()))return false;
 std::set<std::pair<DIType *,DIType *>> seen;
 if(!component_link::sameSourceType(x->getType(),y->getType(),seen,true,true))return false;
 seen.clear();return nominal(x->getType(),y->getType(),seen);
}
int main(int argc,char **argv)try {
 if(argc==4&&StringRef(argv[1])=="--check-data-object") {
  auto object=ObjectFile::createObjectFile(argv[2]);
  if(!object)throw std::runtime_error(toString(object.takeError()));
  json::Array empty;uint64_t data=0;
  for(auto section:object->getBinary()->sections()) {
   if(section.isText()) {
    if(section.getSize())throw std::runtime_error("type object defines machine instructions");
    auto name=section.getName();if(!name)throw std::runtime_error("unreadable code section");
    empty.push_back(name->str());
   }else if(ELFSectionRef(section).getFlags()&ELF::SHF_ALLOC)data+=section.getSize();
  }
  std::ofstream report(argv[3]);report<<formatv("{0:2}\n",json::Value(json::Object{
   {"valid",true},{"empty_code_sections",std::move(empty)},
   {"allocated_data_bytes",data}})).str();return report?0:2;
 }
 if(argc==5&&StringRef(argv[1])=="--check-machine") {
  auto before=ObjectFile::createObjectFile(argv[2]),after=ObjectFile::createObjectFile(argv[3]);
  if(!before||!after)throw std::runtime_error("cannot read metadata machine objects");
  using Key=std::pair<std::string,uint64_t>;
  std::map<Key,std::vector<SectionRef>> sections;
  uint64_t oldBytes=0,newBytes=0,codeBytes=0;unsigned codeSections=0;
  for(auto section:after->getBinary()->sections()) {
   uint64_t flags=ELFSectionRef(section).getFlags();if(!(flags&ELF::SHF_ALLOC))continue;
   auto name=section.getName();if(!name)throw std::runtime_error("unreadable section name");
   sections[{name->str(),flags}].push_back(section);
   newBytes+=section.getSize();
  }
  for(auto section:before->getBinary()->sections()) {
   uint64_t flags=ELFSectionRef(section).getFlags();if(!(flags&ELF::SHF_ALLOC))continue;
   auto name=section.getName();if(!name)throw std::runtime_error("unreadable section name");
   auto found=sections.find({name->str(),flags});
   if(found==sections.end())throw std::runtime_error("native allocated section removed");
   auto x=section.getContents();if(!x)throw std::runtime_error("unreadable native section");
   auto &candidates=found->second;
   auto choose=[&](bool exact) {
    return std::find_if(candidates.begin(),candidates.end(),[&](const auto &other) {
     auto y=other.getContents();if(!y)return false;
     return other.getSize()>=section.getSize()&&y->starts_with(*x)&&
       (!(exact||(flags&ELF::SHF_EXECINSTR))||other.getSize()==section.getSize());
    });
   };
   auto match=choose(true);if(match==candidates.end())match=choose(false);
   if(match==candidates.end())throw std::runtime_error("existing native code or data changed: "+name->str());
   oldBytes+=section.getSize();
   if(flags&ELF::SHF_EXECINSTR) {
    codeBytes+=section.getSize();++codeSections;
   }
   candidates.erase(match);
  }
  for(auto &[key,values]:sections)for(auto section:values)
   if((key.second&ELF::SHF_EXECINSTR)&&section.getSize())
    throw std::runtime_error("new machine instructions in type object");
  std::ofstream report(argv[4]);report<<formatv("{0:2}\n",json::Value(json::Object{
   {"valid",true},{"unchanged_code_bytes",codeBytes},{"unchanged_code_sections",codeSections},
   {"additional_allocated_bytes",newBytes-oldBytes}})).str();return report?0:2;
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
  else if(function->getCallingConv()!=CallingConv::C||original->getCallingConv()!=CallingConv::C||
      function->getAddressSpace()||original->getAddressSpace()||function->isVarArg()||
      function->hasFnAttribute(Attribute::Naked)||original->hasFnAttribute(Attribute::Naked)||
      function->hasFnAttribute(Attribute::NoCfCheck)||original->hasFnAttribute(Attribute::NoCfCheck))reason="not_complete_C_ABI";
  else if(!declaration(*function,*original))reason="source_declaration_type_differs";
  else {
   std::set<std::pair<Type *,Type *>> seen;
   if(!component_link::sameUnitType(function->getFunctionType(),original->getFunctionType(),seen)||
      !attributes(function->getAttributes().getRetAttrs(),original->getAttributes().getRetAttrs()))
    reason="physical_return_ABI_differs";
   for(unsigned i=0;reason.empty()&&i<function->arg_size();++i)
    if(!attributes(function->getAttributes().getParamAttrs(i),original->getAttributes().getParamAttrs(i)))
     reason="physical_argument_ABI_differs";
  }
  auto found=function?symbols.find(function->getName().str()):symbols.end();
  if(reason.empty()&&(found==symbols.end()||found->second.size()!=1||!found->second[0].function||
     !found->second[0].section.isText()||!found->second[0].size))reason="nonunique_native_function";
  if(reason.empty()) {
   auto &symbol=found->second[0];auto contents=symbol.section.getContents();
   if(!contents)throw std::runtime_error(toString(contents.takeError()));
   const unsigned char endbr[]={0xf3,0x0f,0x1e,0xfa};
   if(symbol.size<sizeof(endbr)||symbol.offset>contents->size()||contents->size()-symbol.offset<sizeof(endbr)||
      memcmp(contents->data()+symbol.offset,endbr,sizeof(endbr)))reason="missing_indirect_landing_pad";
  }
  SmallVector<DIGlobalVariableExpression *,1> debug;global.getDebugInfo(debug);
  auto *unit=debug.size()==1?dyn_cast_or_null<DICompileUnit>(debug[0]->getVariable()->getScope()):nullptr;
  if(reason.empty()&&(!unit||!global.isConstant()||!global.getValueType()->isPointerTy()||
      global.getAddressSpace()))reason="missing_C_pointer_variable";
  json::Object record{{"variable",global.getName().str()},
   {"function",function?function->getName().str():""},
   {"status",reason.empty()?"retained":"refused"},{"reason",reason}};
  if(reason.empty()) {
   auto alias="__ebpfos_source_type_target_"+
       global.getName().drop_front(StringRef("__ebpfos_source_function_type_").size()).str();
   if(symbols.count(alias)||output.getNamedValue(alias))throw std::runtime_error("type target collision");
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
 if(verifyModule(output,&errs()))return 1;
 std::error_code error;raw_fd_ostream bitcode(argv[4],error,sys::fs::OF_None);
 if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(output,bitcode);
 std::ofstream report(argv[6]);report<<formatv("{0:2}\n",json::Value(json::Object{
  {"retained",accepted},{"defined_functions",0},{"rows",std::move(records)}})).str();
 return aliases&&report?0:2;
}catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
