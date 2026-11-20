// SPDX-License-Identifier: GPL-2.0-only
// Extract ordinary C entry bodies, with unchanged storage imported, not cloned.
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/InlineAsm.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include "../native_set/native_data.h"
#include "../sections/native_sections.h"
#include "../native_set/native_public_data.h"
#include "../native_set/object_formals.h"
#include <llvm/Transforms/Utils/Cloning.h>
#include "../plan/asm_object_assembler.h"
#include <llvm/Object/ELFObjectFile.h>
#include "../native_set/native_entry_convention.h"
#include "../native_set/native_alias.h"
#include "../native_set/native_constant_entry.h"
#include "../native_set/native_table_entry.h"
#include <fstream>
#include <set>
using namespace llvm;
static bool nativeSourceCABI(const Function &source,Function *original) {
 Triple target(source.getParent()->getTargetTriple());
 if(target.getArch()!=Triple::x86_64||!target.isOSLinux()||source.getAddressSpace()||
    source.getParent()->getDataLayout().getPointerSizeInBits()!=64)return false;
 if(!original||original->getCallingConv()!=CallingConv::C||
    original->getFunctionType()!=source.getFunctionType()||
    !ebpfos::native_set::NativeEntryConvention::sourceSignature(*original))return false;
 for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg}) {
  if(source.hasRetAttribute(kind)!=original->hasRetAttribute(kind))return false;
  for(unsigned i=0;i<source.arg_size();++i)
   if(source.hasParamAttribute(i,kind)!=original->hasParamAttribute(i,kind))return false;
 }
 for(auto &argument:source.args())
  for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,
      Attribute::InAlloca,Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,
      Attribute::SwiftError,Attribute::SwiftAsync})
   if(argument.hasAttribute(kind))return false;
 return true;
}
static bool preparedSourceABI(const Function &source,Module *native,StringRef name={}) {
 if(!native)return false;
 auto *original=native->getFunction(name.empty()?source.getName():name);
 if(!nativeSourceCABI(source,original))return false;
 return true;
}
int main(int argc,char **argv) {
 if(argc<7||argc>9){errs()<<"native-version prepare|extract|prepare-part|extract-part INPUT ROOTS PREFIX OUTPUT REPORT [PREPARED_NATIVE_IR [IMPORTS_JSON]]\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[2],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 auto fail=[](const Twine &message){errs()<<message<<"\n";return 1;};
 std::unique_ptr<Module> native;
 if(argc>=8){native=parseIRFile(argv[7],diagnostic,context);if(!native){diagnostic.print(argv[0],errs());return 1;}}
 std::ifstream roots(argv[3]);std::string name;std::vector<std::string> source;
 while(roots>>name)source.push_back(name);
 std::set<const GlobalValue *> selected;json::Array entries;
 StringRef operation(argv[1]);
 bool prepare=operation=="prepare"||operation=="prepare-part";
 if(!prepare&&operation!="extract"&&operation!="extract-part")return fail("unknown native version operation");
 // Record original table ABI observations before binding removes source
 // initializers. These observations impose no extraction precondition.
 std::set<const Function *> sourceTableEntries;
 if(prepare)for(auto &root:source) {
  auto *function=module->getFunction(root);
  if(!function)if(auto *alias=module->getNamedAlias(root))
   function=ebpfos::native_set::nativeAliasTarget(*alias);
  if(function && function->hasLocalLinkage() &&
     ebpfos::native_set::tableNativeEntry(*function,native.get()))sourceTableEntries.insert(function);
 }
 unsigned importsBound=0,publicDataBound=0;
 if(prepare&&argc==9){
  auto bytes=MemoryBuffer::getFile(argv[8]);if(!bytes)return fail("native imports cannot be read");
  auto document=json::parse((*bytes)->getBuffer());if(!document)return fail(toString(document.takeError()));
  auto *object=document->getAsObject();auto *imports=object?object->getArray("imports"):nullptr;
  if(!imports)return fail("native imports need an imports array");
  for(auto &item:*imports){
   auto *row=item.getAsObject();auto name=row?row->getString("function"):std::nullopt;
   auto alias=row?row->getString("alias"):std::nullopt;
   if(row&&row->getString("variable")){
    auto variable=*row->getString("variable");
    if(alias&&*alias==variable){
     auto *global=module->getGlobalVariable(variable,true);
     // Other source units keep declarations at their original exported name.
     if(!global||global->isDeclaration())continue;
     global->setInitializer(nullptr);global->setLinkage(GlobalValue::ExternalLinkage);
     global->clearMetadata();++importsBound;++publicDataBound;continue;
    }
    if(!alias)return fail("native data import needs an alias string");
    auto *global=module->getGlobalVariable(variable,true);
    if(!global || global->isDeclaration())continue;
    if(auto *existing=module->getNamedValue(*alias);existing&&existing!=global){
     auto *sourceAlias=dyn_cast<GlobalAlias>(existing);
     
     sourceAlias->replaceAllUsesWith(global);sourceAlias->eraseFromParent();
    }
    global->setName(*alias);global->setInitializer(nullptr);global->setLinkage(GlobalValue::ExternalLinkage);
    global->clearMetadata();++importsBound;continue;
   }
   if(!name||!alias)return fail("native function import needs name and alias strings");
   auto *function=module->getFunction(*name);if(!function)continue;
   if(auto *existing=module->getNamedValue(*alias);existing&&existing!=function){
    auto *sourceAlias=dyn_cast<GlobalAlias>(existing);
    
    sourceAlias->replaceAllUsesWith(function);sourceAlias->eraseFromParent();
   }
   // The exported alias is the original kernel address, including its private
   // storage. Remove the source body before optimization can copy it into the
   // replacement. No new call wrapper or mutable state is created.
   function->setName(*alias);function->setLinkage(GlobalValue::ExternalLinkage);
   function->deleteBody();function->setSubprogram(nullptr);++importsBound;
  }
 }
 unsigned privateSourceABIs=0,constantEntries=0,tableEntries=0;json::Array unavailable;
 for(unsigned i=0;i<source.size();++i){
  std::string target=std::string(argv[4])+"_"+std::to_string(i);
  auto *function=module->getFunction(prepare?source[i]:target);
  if(!function&&prepare)function=ebpfos::native_set::materializeNativeAlias(*module,source[i]);
  if(!function||function->isDeclaration()){
   unavailable.push_back(source[i]);
   // Every translation unit uses the same root order and prefix. References
   // to another selected unit bind to that generation, not the old image.
   if(prepare&&function)function->setName(target);
   continue;
  }
  bool privateEntry=function->hasLocalLinkage();
  bool constantABI=privateEntry&&ebpfos::native_set::constantNativeEntry(*function,native.get());
  bool tableABI=privateEntry&&sourceTableEntries.count(function);
  bool checkedABI=privateEntry&&(preparedSourceABI(*function,native.get())||constantABI||tableABI);
  constantEntries+=constantABI;
  tableEntries+=tableABI;
  privateSourceABIs+=checkedABI;
  if(prepare){function->setName(target);function->setDSOLocal(true);
   if(privateEntry)function->setLinkage(GlobalValue::ExternalLinkage);
   if(auto *debug=function->getSubprogram()){
    debug->replaceOperandWith(2,MDString::get(context,target));
    debug->replaceLinkageName(MDString::get(context,target));
   }}
  selected.insert(function);entries.push_back(json::Object{{"source",source[i]},{"target",target}});
 }
 json::Object report{{"entries",std::move(entries)},{"unavailable_entries",std::move(unavailable)},{"trust","native module"},
  {"private_native_source_abis",privateSourceABIs},{"private_native_constant_entries",constantEntries},{"private_native_table_entries",tableEntries},{"native_imports_bound",importsBound}};
 if(publicDataBound)report["native_public_definitions_bound"]=publicDataBound;
 if(!prepare){
  // Constants used by these bodies belong to the new module. Mutable Linux
  // objects remain imports, so this cannot silently create private kernel state.
  std::set<const GlobalValue *> definitions=selected;std::set<const Value *> seen;
  std::vector<const Value *> queue;
  for(auto *global:selected)queue.push_back(global);
  while(!queue.empty()){
   auto *value=queue.back();queue.pop_back();if(!seen.insert(value).second)continue;
   if(auto *function=dyn_cast<Function>(value)){
    if(!selected.count(function)){
     continue;
    }
    for(auto &block:*function)for(auto &instruction:block){
     for(auto &operand:instruction.operands())queue.push_back(operand);
    }
   }else if(auto *global=dyn_cast<GlobalVariable>(value)){
    if(global->hasLocalLinkage()&&global->isConstant()&&global->hasInitializer()){
     definitions.insert(global);queue.push_back(global->getInitializer());
    }
   }else if(isa<GlobalAlias>(value)||isa<GlobalIFunc>(value))continue;
   else if(auto *user=dyn_cast<User>(value))for(auto &operand:user->operands())queue.push_back(operand);
  }
  ValueToValueMapTy map;auto extracted=CloneModule(*module,map,[&](const GlobalValue *value){return definitions.count(value);});
  // Preserve source module assembly for the ordinary LLVM/backend link.
  // This extractor adds no assembly admission or equivalence decision.
  report["source_translation_unit_asm_bytes"]=int64_t(extracted->getModuleInlineAsm().size());
  for(auto &global:extracted->globals())if(global.isDeclaration()){
   global.setLinkage(GlobalValue::ExternalLinkage);global.setVisibility(GlobalValue::DefaultVisibility);
  }
  for(auto &function:*extracted)if(function.isDeclaration()){
   function.setLinkage(GlobalValue::ExternalLinkage);function.setVisibility(GlobalValue::DefaultVisibility);
  }
  module=std::move(extracted);
 }
 std::error_code error;raw_fd_ostream output(argv[5],error);if(error)return fail(error.message());
 WriteBitcodeToFile(*module,output);output.close();
 raw_fd_ostream receipt(argv[6],error);if(error)return fail(error.message());receipt<<formatv("{0:2}\n",json::Value(std::move(report)));
 return 0;
}
