// SPDX-License-Identifier: GPL-2.0-only
// Compile resident native versions from source IR, sharing the original data
// and calling unchanged kernel symbols. No runtime generator or code cache.
#include "native_entry_padding.h"
#include "native_link_resolution.h"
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
 if(argc==6&&StringRef(argv[1])=="--check-resolution") {
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[2],diagnostic,context);
  if(!module){diagnostic.print(argv[0],errs());return 1;}
  ebpfos::native_set::NativeLinkResolution resolution;
  if(!resolution.load(argv[4],argv[2]))return 2;
  std::ifstream manifest(argv[3]);std::string source,first,second;json::Array rows;bool valid=true;
  while(manifest>>source>>first>>second) {
   auto *function=module->getFunction(source);if(!function)return 2;
   if(!function->isWeakForLinker())continue;
   bool selected=resolution.prevailing(source)&&resolution.selectedDefinition(first)&&resolution.selectedDefinition(second);
   rows.push_back(json::Object{{"function",source},{"prevailing",selected}});valid&=selected;
  }
  if(!manifest.eof())return 2;
  std::error_code error;raw_fd_ostream report(argv[5],error);if(error)return 1;
  report<<formatv("{0:2}\n",json::Value(json::Object{{"input",resolution.input},
    {"valid",valid},{"functions",std::move(rows)}}));
  return valid?0:1;
 }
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
 bool resolveWeak=argc==8&&StringRef(argv[6])=="--resolution";
 if(argc!=6&&!resolveWeak){errs()<<"native-image-versions INPUT_IR ROOTS OUTPUT_IR MANIFEST REPORT [--resolution LLD_RESOLUTIONS]\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 ebpfos::native_set::NativeLinkResolution resolution;
 if(resolveWeak&&!resolution.load(argv[7],argv[1])){errs()<<"source link resolution is absent or ambiguous\n";return 2;}
 std::ifstream roots(argv[2]);std::ofstream manifest(argv[4]);
 if(!roots||!manifest)return 2;
 std::set<std::string> names;std::string name;json::Array rows;
 SmallVector<GlobalValue *,64> retained;SmallVector<Function *,64> resolved;unsigned count=0;
 while(roots>>name) {
  if(!names.insert(name).second){errs()<<"duplicate source symbol\n";return 2;}
  auto *function=module->getFunction(name);
  json::Object row{{"function",name}};std::string reason;bool resolvedWeak=false;
  if(!function||function->isDeclaration())reason="source_definition_absent";
  else {
   if(resolveWeak&&function->isWeakForLinker()) {
    if(!resolution.prevailing(name))reason="source_not_prevailing";
    else {
     reason=ebpfos::native_set::reserveNativeEntryPadding(*function,true);
     if(reason.empty()){resolvedWeak=true;row["prevailing_weak_definition"]=true;}
    }
   }
   auto padding=function->getFnAttribute("patchable-function-entry");
   if(reason.empty()) {
   if(!padding.isStringAttribute()||padding.getValueAsString()!="5")reason="source_entry_not_reserved";
   else if(!ebpfos::native_set::nativeEntryRegisterConvention(*function))reason="source_callable_abi";
   else if((function->isWeakForLinker()&&!resolveWeak)||function->hasAvailableExternallyLinkage())reason="source_interposable";
   else if(function->hasFnAttribute(Attribute::Naked))reason="source_naked";
   // A static label table would still point into the old body. Sharing it
   // with a new frame is not an ordinary call to an unchanged kernel entry.
   else for(auto *user:function->users())if(isa<BlockAddress>(user)) {
    reason="source_block_address";break;
   }
   }
  }
  if(!reason.empty()){row["status"]=reason;rows.push_back(std::move(row));continue;}
  row["entry_offset"]=ebpfos::native_set::nativeEntryLandingPadBytes(*function);
  if(resolvedWeak)resolved.push_back(function);
  std::string targets[2];
  for(unsigned generation=0;generation<2;++generation) {
   auto target="__ebpfos_native_version"+std::to_string(generation+1)+"_"+std::to_string(count);
   if(module->getNamedValue(target)){errs()<<"native version symbol collision\n";return 2;}
   ValueToValueMapTy values;
   // CloneFunction keeps references to the original globals and kernel
   // entries, including recursive calls. Only this function body is copied.
   auto *version=CloneFunction(function,values);
   version->setName(target);version->setLinkage(GlobalValue::ExternalLinkage);
   // Versions are named native program bodies. Linux's hidden source
   // visibility would make the final ELF symbol local.
   version->setVisibility(GlobalValue::DefaultVisibility);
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
 for(auto *value:resolved){addresses.push_back(value);blacklist.push_back(value);}
 for(auto *value:retained){addresses.push_back(value);blacklist.push_back(value);}
 auto *all=ArrayType::get(PointerType::getUnqual(context),addresses.size());
 auto *entries=new GlobalVariable(*module,all,true,GlobalValue::PrivateLinkage,
  ConstantArray::get(all,addresses),"__ebpfos_native_version_entry_storage");
 table->setInitializer(entries);
 number->setInitializer(ConstantInt::get(number->getValueType(),addresses.size()));
 SmallVector<Constant *,64> offsets;
 for(auto *address:addresses) {
  auto *function=dyn_cast<Function>(address->stripPointerCasts());
  if(!function){errs()<<"reservation is not a function entry\n";return 1;}
  offsets.push_back(ConstantInt::get(Type::getInt8Ty(context),
    ebpfos::native_set::nativeEntryLandingPadBytes(*function)));
 }
 auto *offsetType=ArrayType::get(Type::getInt8Ty(context),offsets.size());
 auto *offsetStorage=new GlobalVariable(*module,offsetType,true,GlobalValue::PrivateLinkage,
  ConstantArray::get(offsetType,offsets),"__ebpfos_native_version_entry_offsets");
 auto *offsetTable=module->getGlobalVariable("ebpfos_native_entry_offsets");
 if(offsetTable&&(!offsetTable->isConstant()||offsetTable->getValueType()!=PointerType::getUnqual(context))) {
  errs()<<"invalid source reservation offset declaration\n";return 1;
 }
 if(!offsetTable)offsetTable=new GlobalVariable(*module,PointerType::getUnqual(context),true,
  GlobalValue::ExternalLinkage,nullptr,"ebpfos_native_entry_offsets");
 offsetTable->setLinkage(GlobalValue::ExternalLinkage);offsetTable->setInitializer(offsetStorage);
 appendToCompilerUsed(*module,{offsetTable});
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
