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
#include <fstream>
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=7){errs()<<"native-version prepare|extract INPUT ROOTS PREFIX OUTPUT REPORT\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[2],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 auto fail=[](const Twine &message){errs()<<message<<"\n";return 1;};
 std::ifstream roots(argv[3]);std::string name;std::vector<std::string> source;
 while(roots>>name)source.push_back(name);
 if(source.empty())return fail("empty native source unit");
 std::set<const GlobalValue *> selected;json::Array entries;
 bool prepare=StringRef(argv[1])=="prepare";
 if(!prepare&&StringRef(argv[1])!="extract")return fail("unknown native version operation");
 for(unsigned i=0;i<source.size();++i){
  std::string target=std::string(argv[4])+"_"+std::to_string(i);
  auto *function=module->getFunction(prepare?source[i]:target);
  if(!function||function->isDeclaration())return fail("missing source definition: "+source[i]);
  // External C roots retain the source calling convention through optimization.
  // A private image function may have an IPO-specialized ABI: do not guess it.
  if(function->hasLocalLinkage()||function->getCallingConv()!=CallingConv::C||function->isVarArg())
   return fail("native source entry needs an external, fixed C ABI: "+source[i]);
  if(prepare){function->setName(target);function->setDSOLocal(true);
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
     if(auto *call=dyn_cast<CallBase>(&instruction))
      if(call->getCallingConv()!=CallingConv::C&&!call->isInlineAsm())return fail("non-C imported call ABI");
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
  // Discard only translation-unit export records, never executable assembly,
  // storage or binding definitions. Decode the assembler with LLVM MC first.
  if(!module->getModuleInlineAsm().empty()){
   auto assembled=asm_lifter::assembleTemplate(module->getModuleInlineAsm());
   if(!assembled)return fail("module assembly cannot be decoded: "+toString(assembled.takeError()));
   for(auto section:assembled->getBinary()->sections()){
    auto name=section.getName();if(!name)return fail(toString(name.takeError()));
    object::ELFSectionRef elf(section);
    if((elf.getFlags()&ELF::SHF_ALLOC)&&section.getSize()&&(*name!=".export_symbol"||section.isText()))
     return fail("module assembly needs retained code/storage: "+*name);
   }
   for(auto symbol:assembled->getBinary()->symbols()){
    auto flags=symbol.getFlags();if(!flags)return fail(toString(flags.takeError()));
    if(*flags&object::SymbolRef::SF_Undefined)continue;
    auto section=symbol.getSection();if(!section)return fail(toString(section.takeError()));
    if(*section==assembled->getBinary()->section_end())return fail("module assembly defines an unbound alias");
    auto name=(*section)->getName();if(!name)return fail(toString(name.takeError()));
    if(*name!=".export_symbol")return fail("module assembly defines a non-export symbol");
   }
  }
  ValueToValueMapTy map;auto extracted=CloneModule(*module,map,[&](const GlobalValue *value){return definitions.count(value);});
  // Function versions do not re-register source translation-unit exports.
  // Body-local asm and its exception tables remain in the selected bodies;
  // unresolved imports still go through ordinary modpost.
  report["source_translation_unit_asm_bytes"]=int64_t(extracted->getModuleInlineAsm().size());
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
