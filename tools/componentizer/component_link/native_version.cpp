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
// Linux x86-64 C and fastcc share the integer/void return convention when
// the complete source signature has no parameters. This is the same case
// admitted by native_entry_padding.h, without retagging native callers.
static bool privateNoArgumentEntry(const Function &function) {
 Triple target(function.getParent()->getTargetTriple());
 auto *scope=function.getSubprogram();auto *signature=scope?scope->getType():nullptr;
 auto *result=function.getReturnType();
 return target.getArch()==Triple::x86_64&&target.isOSLinux()&&
  function.getParent()->getDataLayout().getPointerSizeInBits()==64&&
  function.arg_empty()&&!function.isVarArg()&&!function.getAddressSpace()&&
  (result->isVoidTy()||(result->isIntegerTy()&&result->getIntegerBitWidth()<=64))&&
  signature&&signature->getTypeArray().size()==1&&
  (!signature->getCC()||signature->getCC()==dwarf::DW_CC_normal)&&
  ebpfos::native_set::NativeEntryConvention::sourceRegister(result,
   dyn_cast_or_null<DIType>(signature->getTypeArray()[0]));
}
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
 auto padding=original->getFnAttribute("patchable-function-entry");
 if(!padding.isStringAttribute()||padding.getValueAsString()!="5")return false;
 // A replaceable entry still requires its actual reservation. Imports only
 // call original exported addresses and do not patch those entries.
 auto *table=native->getGlobalVariable("ebpfos_native_entry_functions");
 auto *storage=table&&table->hasInitializer()?dyn_cast<GlobalVariable>(table->getInitializer()->stripPointerCasts()):nullptr;
 auto *array=storage&&storage->isConstant()&&storage->hasInitializer()?dyn_cast<ConstantArray>(storage->getInitializer()):nullptr;
 if(array)for(auto &value:array->operands())if(value->stripPointerCasts()==original)return true;
 return false;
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
 if(source.empty())return fail("empty native source unit");
 std::set<const GlobalValue *> selected;json::Array entries;
 StringRef operation(argv[1]);
 bool partial=operation.ends_with("-part");
 bool prepare=operation=="prepare"||operation=="prepare-part";
 if(!prepare&&operation!="extract"&&operation!="extract-part")return fail("unknown native version operation");
 // Binding an original public table removes its source initializer before
 // optimization. Preserve the existing ABI check while its direct method
 // fields are still available; importing data changes no function's ABI.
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
    auto variable=*row->getString("variable");auto owner=row->getString("owner");
    if(alias&&*alias==variable){
     auto *global=module->getGlobalVariable(variable,true);
     // Other source units keep declarations at their original exported name.
     if(!global||global->isDeclaration())continue;
     auto *bound=native->getGlobalVariable(variable);
     if(!bound||!ebpfos::native_set::sameNativePublicData(*global,*bound))
      return fail("native public data import needs its original source storage: "+variable);
     global->setInitializer(nullptr);global->setLinkage(GlobalValue::ExternalLinkage);
     global->clearMetadata();++importsBound;++publicDataBound;continue;
    }
    if(!alias||!owner||alias->str()!="__ebpfos_native_import_"+variable.str())return fail("invalid native data import");
    auto *global=module->getGlobalVariable(variable,true);
    if(!global || global->isDeclaration()){
     // Another translation unit owns this definition and its source contract.
     // Leave declarations at their original names. If a selected body uses
     // one, ordinary module linking still needs that original export.
     if(partial)continue;
     if(!global)return fail("missing native data source");
    }
    auto *exported=native->getNamedAlias(*alias);
    auto *bound=exported?ebpfos::native_set::nativeDataAlias(*exported):native->getGlobalVariable(*alias);
    auto *original=native->getGlobalVariable(variable,true);
    auto *sourceOwner=module->getFunction(*owner),*nativeOwner=native->getFunction(*owner);
    auto *sourceDebug=ebpfos::native_set::nativeDataSource(*global);
    auto *nativeDebug=bound?ebpfos::native_set::nativeDataSource(*bound):nullptr;
    auto sourceType=ebpfos::native_set::nativeDataStorage(*global);
    auto nativeType=bound?ebpfos::native_set::nativeDataStorage(*bound):std::nullopt;
    // The same header can instantiate a private object in several units.
    // A matching name and type must still denote this owner's allocation.
    auto *sourceUnit=sourceDebug?dyn_cast_or_null<DICompileUnit>(sourceDebug->getScope()):nullptr;
    auto *nativeUnit=nativeDebug?dyn_cast_or_null<DICompileUnit>(nativeDebug->getScope()):nullptr;
    bool ownerUnits=sourceUnit && nativeUnit && sourceOwner && nativeOwner &&
     sourceOwner->getSubprogram() && nativeOwner->getSubprogram() &&
     sourceOwner->getSubprogram()->getUnit()==sourceUnit &&
     nativeOwner->getSubprogram()->getUnit()==nativeUnit;
    bool recordType=true;
    if(sourceType && *sourceType==ebpfos::native_set::nativeDataRecordContract) {
     std::set<std::pair<DIType *,DIType *>> seen;
     recordType=sourceDebug && nativeDebug &&
      module->getDataLayoutStr()==native->getDataLayoutStr() &&
      component_link::sameSourceType(sourceDebug->getType(),nativeDebug->getType(),seen,true,true);
    }
    if(!bound || (original&&bound!=original) || !sourceType || !nativeType || !(*sourceType==*nativeType) ||
       !ownerUnits || !recordType ||
       !ebpfos::native_set::sameObjectStorage(global->getValueType(),bound->getValueType(),module->getDataLayout()) || global->getAlign()!=bound->getAlign() ||
       global->getSection()!=bound->getSection() ||
       !sourceDebug || !nativeDebug || sourceDebug->getName()!=variable || nativeDebug->getName()!=variable ||
       !ebpfos::native_set::sameNativeDataPointers(sourceDebug->getType(),nativeDebug->getType()) ||
       !sourceOwner || !nativeOwner || !sourceOwner->getSubprogram() || !nativeOwner->getSubprogram() ||
       sourceDebug->getFile()!=sourceOwner->getSubprogram()->getFile() ||
       nativeDebug->getFile()!=nativeOwner->getSubprogram()->getFile())
     return fail("native data import needs its original source storage: "+variable);
    // The original alias and complete storage checks above anchor this
    // allocation just as an ordinary public symbol does. Compare its values
    // with the same rules; importing it publishes no callback or call ABI.
    if(global->isConstant()!=bound->isConstant() ||
       (global->isConstant()&&(!global->hasInitializer()||!bound->hasInitializer()||
        !ebpfos::native_set::sameNativePublicConstant(global->getInitializer(),bound->getInitializer(),*global,*bound))))
     return fail("native read-only import needs its original initializer: "+variable);
    if(auto *existing=module->getNamedValue(*alias);existing&&existing!=global){
     auto *sourceAlias=dyn_cast<GlobalAlias>(existing);
     if(!sourceAlias||ebpfos::native_set::nativeDataAlias(*sourceAlias)!=global)return fail("native data source alias mismatch");
     sourceAlias->replaceAllUsesWith(global);sourceAlias->eraseFromParent();
    }
    global->setName(*alias);global->setInitializer(nullptr);global->setLinkage(GlobalValue::ExternalLinkage);
    global->clearMetadata();++importsBound;continue;
   }
   if(!name||!alias||(*alias!=*name&&alias->str()!="__ebpfos_native_import_"+name->str()))return fail("invalid native import alias");
   if(std::find(source.begin(),source.end(),name->str())!=source.end())return fail("function is both changed and imported");
   auto *function=module->getFunction(*name);if(!function){if(partial)continue;return fail("missing native import source");}
   auto *exported=native->getNamedAlias(*alias);
   auto *bound=exported?ebpfos::native_set::nativeAliasTarget(*exported):native->getFunction(*alias);
   auto *original=native->getFunction(*name);
   bool matching=bound&&(original?bound==original:
     bound->hasExternalLinkage()&&bound->getSubprogram()&&function->getSubprogram()&&
     bound->getSubprogram()->getName()==function->getSubprogram()->getName());
   // The ordinary export/alias preserves the native callee's address. Check
   // its final C registers, source formal positions and complete source types;
   // neither entry patch space nor an entry reservation is needed for a call.
   if(!matching||function->getCallingConv()!=CallingConv::C||!function->getSubprogram()||
      !function->getSubprogram()->getType()||!nativeSourceCABI(*function,bound)||
      !component_link::sameUnitSourceTypes(*function,*bound))
    return fail("native import needs its preserved source C ABI: "+*name);
   if(auto *existing=module->getNamedValue(*alias);existing&&existing!=function){
    auto *sourceAlias=dyn_cast<GlobalAlias>(existing);
    if(!sourceAlias||ebpfos::native_set::nativeAliasTarget(*sourceAlias)!=function)return fail("native import source alias mismatch");
    sourceAlias->replaceAllUsesWith(function);sourceAlias->eraseFromParent();
   }
   // The exported alias is the original kernel address, including its private
   // storage. Remove the source body before optimization can copy it into the
   // replacement. No new call wrapper or mutable state is created.
   function->setName(*alias);function->setLinkage(GlobalValue::ExternalLinkage);
   function->deleteBody();function->setSubprogram(nullptr);++importsBound;
  }
 }
 unsigned privateSourceABIs=0,constantEntries=0,tableEntries=0;
 for(unsigned i=0;i<source.size();++i){
  std::string target=std::string(argv[4])+"_"+std::to_string(i);
  auto *function=module->getFunction(prepare?source[i]:target);
  if(!function&&prepare)function=ebpfos::native_set::materializeNativeAlias(*module,source[i]);
  if(!function||function->isDeclaration()){
   if(!partial)return fail("missing source definition: "+source[i]);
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
  if((privateEntry&&!privateNoArgumentEntry(*function)&&!checkedABI)||function->getCallingConv()!=CallingConv::C||function->isVarArg())
   return fail("native source entry needs an external, fixed C ABI: "+source[i]);
  privateSourceABIs+=checkedABI;
  if(prepare){function->setName(target);function->setDSOLocal(true);
   if(privateEntry)function->setLinkage(GlobalValue::ExternalLinkage);
   if(auto *debug=function->getSubprogram()){
    debug->replaceOperandWith(2,MDString::get(context,target));
    debug->replaceLinkageName(MDString::get(context,target));
   }}
  selected.insert(function);entries.push_back(json::Object{{"source",source[i]},{"target",target}});
 }
 json::Object report{{"entries",std::move(entries)},{"trust","native module"},
  {"private_native_source_abis",privateSourceABIs},{"private_native_constant_entries",constantEntries},{"private_native_table_entries",tableEntries},{"native_imports_bound",importsBound}};
 if(publicDataBound)report["native_public_definitions_bound"]=publicDataBound;
 if(!prepare){
  // Constants used by these bodies belong to the new module. Mutable Linux
  // objects remain imports, so this cannot silently create private kernel state.
  std::set<const GlobalValue *> definitions=selected;std::set<const Value *> seen;
  bool bodyInlineAsm=false;
  std::vector<const Value *> queue;
  for(auto *global:selected)queue.push_back(global);
  while(!queue.empty()){
   auto *value=queue.back();queue.pop_back();if(!seen.insert(value).second)continue;
   if(auto *function=dyn_cast<Function>(value)){
    if(!selected.count(function)){
     if(function->hasLocalLinkage())return fail("private function import needs its original source binding: "+function->getName());
     continue;
    }
    for(auto &block:*function)for(auto &instruction:block){
     if(auto *call=dyn_cast<CallBase>(&instruction)){
      bodyInlineAsm|=call->isInlineAsm()&&!cast<InlineAsm>(call->getCalledOperand())->getAsmString().empty();
      if(call->getCallingConv()!=CallingConv::C&&!call->isInlineAsm())return fail("non-C imported call ABI");
     }
     for(auto &operand:instruction.operands())queue.push_back(operand);
    }
   }else if(auto *global=dyn_cast<GlobalVariable>(value)){
    if(global->hasLocalLinkage()&&!global->isConstant())return fail("private mutable storage needs its original source binding: "+global->getName());
    if(global->hasLocalLinkage()&&global->isConstant()&&global->hasInitializer()){
     definitions.insert(global);queue.push_back(global->getInitializer());
    }
   }else if(isa<GlobalAlias>(value)||isa<GlobalIFunc>(value))return fail("alias import needs its original source binding");
   else if(auto *user=dyn_cast<User>(value))for(auto &operand:user->operands())queue.push_back(operand);
  }
  // Function versions do not repeat a translation unit's boot initcall.
  // Recognize its actual four-byte PC-relative record and require both its
  // target and every defined symbol to be absent from the selected closure.
  // Other assembly storage and executable definitions remain refusals.
  unsigned initcallRecords=0,staticCallSections=0,tracepointRecords=0;
  if(!module->getModuleInlineAsm().empty()){
   auto assembled=asm_lifter::assembleTemplate(module->getModuleInlineAsm());
   if(!assembled)return fail("module assembly cannot be decoded: "+toString(assembled.takeError()));
   std::set<uint64_t> initcallSections,staticCallText,tracepointSections;
   for(auto section:assembled->getBinary()->sections()){
    auto name=section.getName();if(!name)return fail(toString(name.takeError()));
    object::ELFSectionRef elf(section);
    // A full Linux source file can define unrelated static-call trampolines.
    // Do not reproduce them in a function version. Without body asm, every
    // reference from the selected C closure is represented in `seen`; check
    // all defined symbols below before dropping this executable section.
    if(*name==".static_call.text"&&section.isText()&&elf.getType()==ELF::SHT_PROGBITS&&!bodyInlineAsm){
     staticCallText.insert(section.getIndex());++staticCallSections;
    }
    if(*name=="__tracepoints_ptrs" && !bodyInlineAsm && section.getSize() && section.getSize()%4==0 &&
       elf.getType()==ELF::SHT_PROGBITS && !(elf.getFlags()&(ELF::SHF_WRITE|ELF::SHF_EXECINSTR))){
     bool valid=true;unsigned records=0;
     auto contents=section.getContents();if(!contents)return fail(toString(contents.takeError()));
     valid=contents->find_first_not_of('\0')==StringRef::npos;
     for(auto carrier:assembled->getBinary()->sections()){
      object::ELFSectionRef relocationSection(carrier);
      if(relocationSection.getType()!=ELF::SHT_REL&&relocationSection.getType()!=ELF::SHT_RELA)continue;
      auto relocated=carrier.getRelocatedSection();if(!relocated)return fail(toString(relocated.takeError()));
      if(*relocated==assembled->getBinary()->section_end()||(*relocated)->getIndex()!=section.getIndex())continue;
      for(auto relocation:carrier.relocations()){
       auto symbol=relocation.getSymbol();auto addend=object::ELFRelocationRef(relocation).getAddend();
       if(!addend)return fail(toString(addend.takeError()));
       if(symbol==assembled->getBinary()->symbol_end()){valid=false;continue;}
       auto target=symbol->getName();if(!target)return fail(toString(target.takeError()));
       auto *global=module->getGlobalVariable(*target,true);
       valid &= relocation.getType()==ELF::R_X86_64_PC32 && relocation.getOffset()==records*4 && *addend==0 &&
        global && global->hasInitializer() && global->getSection()=="__tracepoints" && !seen.count(global);
       ++records;
      }
     }
     for(auto *value:seen)if(auto *global=dyn_cast<GlobalValue>(value)){
      StringRef symbol=global->getName();symbol.consume_front("\1");
      if(symbol=="__start___tracepoints_ptrs"||symbol=="__stop___tracepoints_ptrs"||symbol=="__tracepoints_ptrs")valid=false;
     }
     if(valid&&records==section.getSize()/4){tracepointSections.insert(section.getIndex());tracepointRecords+=records;}
    }
    if(name->starts_with(".initcall")&&!section.isText()&&section.getSize()==4&&
       elf.getType()==ELF::SHT_PROGBITS){
     auto contents=section.getContents();if(!contents)return fail(toString(contents.takeError()));
     std::vector<object::RelocationRef> relocations;
     for(auto carrier:assembled->getBinary()->sections()){
      object::ELFSectionRef relocationSection(carrier);
      if(relocationSection.getType()!=ELF::SHT_REL&&relocationSection.getType()!=ELF::SHT_RELA)continue;
      auto relocated=carrier.getRelocatedSection();if(!relocated)return fail(toString(relocated.takeError()));
      if(*relocated!=assembled->getBinary()->section_end()&&(*relocated)->getIndex()==section.getIndex())
       for(auto relocation:carrier.relocations())relocations.push_back(relocation);
     }
     auto relocation=relocations.begin();
     bool valid=*contents==StringRef("\0\0\0\0",4)&&relocation!=relocations.end();
     if(valid){
      auto symbol=relocation->getSymbol();valid=relocation->getOffset()==0&&relocation->getType()==ELF::R_X86_64_PC32&&symbol!=assembled->getBinary()->symbol_end();
      if(valid){
       auto target=symbol->getName();if(!target)return fail(toString(target.takeError()));
       auto *function=module->getFunction(*target);
       auto addend=object::ELFRelocationRef(*relocation).getAddend();if(!addend)return fail(toString(addend.takeError()));
       valid=*addend==0&&function&&!function->isDeclaration()&&function->getSection()==".init.text"&&!seen.count(function);
      }
      ++relocation;valid&=relocation==relocations.end();
     }
     if(valid){initcallSections.insert(section.getIndex());++initcallRecords;}
    }
    if((elf.getFlags()&ELF::SHF_ALLOC)&&section.getSize()&&
       (*name!=".export_symbol"||section.isText())&&!initcallSections.count(section.getIndex())&&!staticCallText.count(section.getIndex())&&!tracepointSections.count(section.getIndex()))
     return fail("module assembly needs retained code/storage: "+*name);
   }
   for(auto symbol:assembled->getBinary()->symbols()){
    auto flags=symbol.getFlags();if(!flags)return fail(toString(flags.takeError()));
    if(*flags&object::SymbolRef::SF_Undefined)continue;
    auto section=symbol.getSection();if(!section)return fail(toString(section.takeError()));
    if(*section==assembled->getBinary()->section_end())return fail("module assembly defines an unbound alias");
    auto name=(*section)->getName();if(!name)return fail(toString(name.takeError()));
    if(*name!=".export_symbol"){
     bool staticCall=staticCallText.count((*section)->getIndex());
     if(!initcallSections.count((*section)->getIndex())&&!staticCall&&!tracepointSections.count((*section)->getIndex()))return fail("module assembly defines a non-export symbol");
     auto symbolName=symbol.getName();if(!symbolName)return fail(toString(symbolName.takeError()));
     for(auto *value:seen)if(auto *global=dyn_cast<GlobalValue>(value)){
      StringRef sourceName=global->getName();sourceName.consume_front("\1");
      if(sourceName==*symbolName)return fail(staticCall?"selected body uses its static-call trampoline":tracepointSections.count((*section)->getIndex())?"selected body uses its tracepoint record":"selected body uses its initcall record");
     }
    }
   }
  }
  ValueToValueMapTy map;auto extracted=CloneModule(*module,map,[&](const GlobalValue *value){return definitions.count(value);});
  // Function versions do not re-register source translation-unit exports.
  // Body-local asm and its exception tables remain in the selected bodies;
  // unresolved imports still go through ordinary modpost.
  report["source_translation_unit_asm_bytes"]=int64_t(extracted->getModuleInlineAsm().size());
  report["source_translation_unit_initcall_records"]=initcallRecords;
  report["source_translation_unit_static_call_sections"]=staticCallSections;
  report["source_translation_unit_tracepoint_records"]=tracepointRecords;
  extracted->setModuleInlineAsm("");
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
