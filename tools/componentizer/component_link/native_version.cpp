// SPDX-License-Identifier: GPL-2.0-only
// Extract ordinary C entry bodies, with unchanged storage imported, not cloned.
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/Instructions.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/JSON.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include "../plan/asm_object_assembler.h"
#include <llvm/Object/ELFObjectFile.h>
#include "../native_set/native_entry_convention.h"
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
int main(int argc,char **argv) {
 if(argc!=7){errs()<<"native-version prepare|extract|prepare-part|extract-part INPUT ROOTS PREFIX OUTPUT REPORT\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[2],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 auto fail=[](const Twine &message){errs()<<message<<"\n";return 1;};
 std::ifstream roots(argv[3]);std::string name;std::vector<std::string> source;
 while(roots>>name)source.push_back(name);
 if(source.empty())return fail("empty native source unit");
 std::set<const GlobalValue *> selected;json::Array entries;
 StringRef operation(argv[1]);
 bool partial=operation.ends_with("-part");
 bool prepare=operation=="prepare"||operation=="prepare-part";
 if(!prepare&&operation!="extract"&&operation!="extract-part")return fail("unknown native version operation");
 for(unsigned i=0;i<source.size();++i){
  std::string target=std::string(argv[4])+"_"+std::to_string(i);
  auto *function=module->getFunction(prepare?source[i]:target);
  if(!function||function->isDeclaration()){
   if(!partial)return fail("missing source definition: "+source[i]);
   // Every translation unit uses the same root order and prefix. References
   // to another selected unit bind to that generation, not the old image.
   if(prepare&&function)function->setName(target);
   continue;
  }
  // A private entry with parameters may have an IPO-specialized ABI. Keep
  // refusing it until that original entry and all native callers are rebuilt.
  bool privateEntry=function->hasLocalLinkage();
  if((privateEntry&&!privateNoArgumentEntry(*function))||function->getCallingConv()!=CallingConv::C||function->isVarArg())
   return fail("native source entry needs an external, fixed C ABI: "+source[i]);
  if(prepare){function->setName(target);function->setDSOLocal(true);
   if(privateEntry)function->setLinkage(GlobalValue::ExternalLinkage);
   if(auto *debug=function->getSubprogram()){
    debug->replaceOperandWith(2,MDString::get(context,target));
    debug->replaceLinkageName(MDString::get(context,target));
   }}
  selected.insert(function);entries.push_back(json::Object{{"source",source[i]},{"target",target}});
 }
 json::Object report{{"entries",std::move(entries)},{"trust","native module"}};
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
      bodyInlineAsm|=call->isInlineAsm();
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
  unsigned initcallRecords=0,staticCallSections=0;
  if(!module->getModuleInlineAsm().empty()){
   auto assembled=asm_lifter::assembleTemplate(module->getModuleInlineAsm());
   if(!assembled)return fail("module assembly cannot be decoded: "+toString(assembled.takeError()));
   std::set<uint64_t> initcallSections,staticCallText;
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
       (*name!=".export_symbol"||section.isText())&&!initcallSections.count(section.getIndex())&&!staticCallText.count(section.getIndex()))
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
     if(!initcallSections.count((*section)->getIndex())&&!staticCall)return fail("module assembly defines a non-export symbol");
     auto symbolName=symbol.getName();if(!symbolName)return fail(toString(symbolName.takeError()));
     if(auto *value=module->getNamedValue(*symbolName))if(seen.count(value))
      return fail(staticCall?"selected body uses its static-call trampoline":"selected body uses its initcall record");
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
