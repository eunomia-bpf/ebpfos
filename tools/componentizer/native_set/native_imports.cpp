// SPDX-License-Identifier: GPL-2.0-only
// Make selected original C functions callable by ordinary GPL modules.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/JSON.h>
#include <fstream>
#include <set>
#include <algorithm>
#include <cctype>
#include "native_data.h"
#include "native_import_plan.h"
using namespace llvm;
static bool identifier(StringRef name) {
 if(name.empty()||!(std::isalpha(static_cast<unsigned char>(name.front()))||name.front()=='_'))return false;
 return std::all_of(name.begin(),name.end(),[](unsigned char c){return std::isalnum(c)||c=='_';});
}
int main(int argc,char **argv) {
 if(argc==8&&StringRef(argv[1])=="--plan")return planNativeImports(argv);
 if(argc!=6&&argc!=7){errs()<<"native-imports SOURCE_IR FUNCTIONS ORIGINAL_C WRAPPER_C REPORT [PUBLIC_EXPORTS]\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 std::ifstream names(argv[2]);std::string name;std::set<std::string> seen;json::Array entries;
 std::string text="#include "+formatv("{0}",json::Value(argv[3])).str()+"\n#include <linux/export.h>\n";
 while(names>>name){
  if(!seen.insert(name).second){errs()<<"duplicate native import\n";return 1;}
  auto *function=module->getFunction(name);auto *scope=function?function->getSubprogram():nullptr;
  if(!function){
   auto *global=module->getGlobalVariable(name,true);
   auto *source=global?ebpfos::native_set::nativeDataSource(*global):nullptr;
   if(!global||global->isDeclaration()||!source||!identifier(name)||source->getName()!=name||
      !ebpfos::native_set::nativeDataStorage(*global)){
    errs()<<"native data import needs its original file-scope integer/enum/pointer storage, mutable or read-only: "<<name<<'\n';return 1;
   }
   std::string alias="__ebpfos_native_import_"+name;
   text+="extern typeof("+name+") "+alias+" __attribute__((alias(\""+name+"\")));\nEXPORT_SYMBOL_GPL("+alias+");\n";
   entries.push_back(json::Object{{"variable",name},{"alias",alias}});continue;
  }
  if(!function||function->isDeclaration()||!scope||!identifier(name)||!identifier(scope->getName())){
   errs()<<"native import needs its original C definition: "<<name<<'\n';return 1;
  }
  if(scope->getName()!=name){errs()<<"native import needs its C symbol name\n";return 1;}
  std::string alias="__ebpfos_native_import_"+name;
  text+="extern typeof("+scope->getName().str()+") "+alias+
   " __attribute__((alias(\""+name+"\")));\nEXPORT_SYMBOL_GPL("+alias+");\n";
  entries.push_back(json::Object{{"function",name},{"alias",alias}});
 }
 json::Array exports;
 if(argc==7){
  std::ifstream direct(argv[6]);if(!direct){errs()<<"native exports cannot be read\n";return 1;}
  while(direct>>name){
   if(!identifier(name)||!seen.insert(name).second){errs()<<"duplicate or invalid native export\n";return 1;}
   auto *value=module->getNamedValue(name);auto *function=dyn_cast_or_null<Function>(value);
   auto *global=dyn_cast_or_null<GlobalVariable>(value);
   // Ordinary public C definitions need no alias or IR rewrite. Their users
   // retain the declarations compiled from Linux's original headers, exactly
   // as for an existing module export. Private definitions keep the alias path.
   bool valid=value&&value->hasExternalLinkage()&&!value->isDeclaration();
   if(function){auto *scope=function->getSubprogram();valid&=scope&&scope->getName()==name&&function->getCallingConv()==CallingConv::C;}
   else if(global){auto *source=ebpfos::native_set::nativeDataSource(*global);valid&=source&&source->getName()==name&&bool(ebpfos::native_set::nativeDataStorage(*global));}
   else valid=false;
   if(!valid){errs()<<"native export needs its original public C definition: "<<name<<'\n';return 1;}
   text+="EXPORT_SYMBOL_GPL("+name+");\n";
   exports.push_back(json::Object{{"symbol",name},{"kind",function?"function":"data"}});
  }
 }
 if(seen.empty()){errs()<<"empty native imports\n";return 1;}
 std::error_code error;raw_fd_ostream output(argv[4],error);if(error)return 1;output<<text;output.close();
 raw_fd_ostream report(argv[5],error);if(error)return 1;report<<formatv("{0:2}\n",json::Value(json::Object{{"imports",std::move(entries)},{"exports",std::move(exports)}}));
}
