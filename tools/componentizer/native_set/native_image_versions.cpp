// SPDX-License-Identifier: GPL-2.0-only
// Compile resident native versions from source IR, sharing the original data
// and calling unchanged kernel symbols. No runtime generator or code cache.
#include "native_entry_padding.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <fstream>
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc==6&&StringRef(argv[1])=="--callable-roots") {
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[2],diagnostic,context);
  if(!module){diagnostic.print(argv[0],errs());return 1;}
  std::set<std::string> closed;
  for(auto &function:*module)for(auto &block:function)for(auto &instruction:block)
   if(auto *call=dyn_cast<CallBase>(&instruction))if(auto *target=call->getCalledFunction())
    if(target->hasFnAttribute("dontcall-error"))closed.insert(function.getName().str());
  std::ifstream roots(argv[3]);std::ofstream supported(argv[4]);json::Array rows;std::string name;
  if(!roots||!supported)return 2;
  while(roots>>name) {
   bool eligible=!closed.count(name);
   rows.push_back(json::Object{{"function",name},{"status",eligible?"candidate":"source_requires_closed_call_invariants"}});
   if(eligible)supported<<name<<'\n';
  }
  std::error_code error;raw_fd_ostream report(argv[5],error);if(error)return 1;
  report<<formatv("{0:2}\n",json::Value(json::Object{{"functions",std::move(rows)},
   {"scope","source call-invariant diagnostic; no assertion is removed or bypassed"}}));
  return roots.eof()?0:2;
 }
 if(argc!=6){errs()<<"native-image-versions INPUT_IR ROOTS OUTPUT_IR MANIFEST REPORT\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 std::ifstream roots(argv[2]);std::ofstream manifest(argv[4]);
 if(!roots||!manifest)return 2;
 std::set<std::string> names;std::string name;json::Array rows;
 SmallVector<GlobalValue *,64> retained;unsigned count=0;
 while(roots>>name) {
  if(!names.insert(name).second){errs()<<"duplicate source symbol\n";return 2;}
  auto *function=module->getFunction(name);
  json::Object row{{"function",name}};std::string reason;
  if(!function||function->isDeclaration())reason="source_definition_absent";
  else {
   auto padding=function->getFnAttribute("patchable-function-entry");
   if(!padding.isStringAttribute()||padding.getValueAsString()!="5")reason="source_entry_not_reserved";
   else if(!ebpfos::native_set::nativeEntryRegisterConvention(*function))reason="source_callable_abi";
   else if(function->isWeakForLinker()||function->hasAvailableExternallyLinkage())reason="source_interposable";
   else if(function->hasFnAttribute(Attribute::Naked))reason="source_naked";
   // A static label table would still point into the old body. Sharing it
   // with a new frame is not an ordinary call to an unchanged kernel entry.
   else for(auto *user:function->users())if(isa<BlockAddress>(user)) {
    reason="source_block_address";break;
   }
  }
  if(!reason.empty()){row["status"]=reason;rows.push_back(std::move(row));continue;}
  std::string targets[2];
  for(unsigned generation=0;generation<2;++generation) {
   auto target="__ebpfos_native_version"+std::to_string(generation+1)+"_"+std::to_string(count);
   if(module->getNamedValue(target)){errs()<<"native version symbol collision\n";return 2;}
   ValueToValueMapTy values;
   // CloneFunction keeps references to the original globals and kernel
   // entries, including recursive calls. Only this function body is copied.
   auto *version=CloneFunction(function,values);
   version->setName(target);version->setLinkage(GlobalValue::ExternalLinkage);
   version->setDSOLocal(true);
   if(auto *scope=version->getSubprogram()) {
    scope->replaceOperandWith(2,MDString::get(context,target));
    scope->replaceLinkageName(MDString::get(context,target));
   }
   retained.push_back(version);targets[generation]=target;
  }
  manifest<<name<<'\t'<<targets[0]<<'\t'<<targets[1]<<'\n';
  row["status"]="compiled_ir";row["first"]=targets[0];row["second"]=targets[1];
  rows.push_back(std::move(row));++count;
 }
 if(!roots.eof()||!count)return 2;
 // Retain the ordinary source ABIs through native LTO. The stock native
 // compiler, linker and BTF producer still compile and type every version.
 appendToCompilerUsed(*module,retained);
 // Versions also contain inline copies of source helpers. Keep their entry
 // reservations so a later complete source unit can include these callers.
 auto *table=module->getGlobalVariable("ebpfos_native_entry_functions");
 auto *number=module->getGlobalVariable("ebpfos_native_entry_function_count");
 auto *storage=table&&table->hasInitializer()?dyn_cast<GlobalVariable>(table->getInitializer()->stripPointerCasts()):nullptr;
 auto *array=storage&&storage->hasInitializer()?dyn_cast<ConstantArray>(storage->getInitializer()):nullptr;
 if(!array||!number||!number->hasInitializer()){errs()<<"source reservation table absent\n";return 1;}
 SmallVector<Constant *,64> addresses,blacklist;
 for(auto &value:array->operands())addresses.push_back(cast<Constant>(value));
 for(auto *value:retained){addresses.push_back(value);blacklist.push_back(value);}
 auto *all=ArrayType::get(PointerType::getUnqual(context),addresses.size());
 auto *entries=new GlobalVariable(*module,all,true,GlobalValue::PrivateLinkage,
  ConstantArray::get(all,addresses),"__ebpfos_native_version_entry_storage");
 table->setInitializer(entries);
 number->setInitializer(ConstantInt::get(number->getValueType(),addresses.size()));
 auto *blocked=ArrayType::get(PointerType::getUnqual(context),blacklist.size());
 auto *probes=new GlobalVariable(*module,blocked,false,GlobalValue::PrivateLinkage,
  ConstantArray::get(blocked,blacklist),"__ebpfos_native_version_kprobe_blacklist");
 probes->setSection("_kprobe_blacklist");probes->setAlignment(Align(8));
 appendToCompilerUsed(*module,{probes});
 if(verifyModule(*module,&errs()))return 1;
 std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 1;
 WriteBitcodeToFile(*module,output);output.close();
 raw_fd_ostream report(argv[5],error);if(error)return 1;
 report<<formatv("{0:2}\n",json::Value(json::Object{{"selected",names.size()},
  {"versioned",count},{"generations",2},{"functions",std::move(rows)},
  {"scope","same-source native versions; shared original storage; no verification claim"}}));
 return 0;
}
