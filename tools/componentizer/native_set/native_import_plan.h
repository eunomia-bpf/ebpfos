// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/Instructions.h>
#include <llvm/IR/InlineAsm.h>
#include <llvm/Object/Binary.h>
#include <llvm/Object/ObjectFile.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/JSON.h>
#include "native_data.h"
#include "native_public_data.h"
#include "native_alias.h"
#include "native_asm_imports.h"
#include <fstream>
#include <algorithm>
#include <iterator>
#include <map>
#include <sstream>

// Source dependencies for trusted native versions, not shared-state effects.
// Stop at unchanged native functions: their storage stays in the original
// image. Traverse helpers that have no native body so normal LLVM inlining can
// retain them in the selected unit; extraction still refuses residual privates.
static int planNativeImports(char **argv,int argc) {
 using namespace llvm;
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[2],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 auto original=parseIRFile(argv[3],diagnostic,context);
 if(!original){diagnostic.print(argv[0],errs());return 1;}
 std::unique_ptr<Module> publicDataImage;
 if(argc==9){
  publicDataImage=parseIRFile(argv[8],diagnostic,context);
  if(!publicDataImage){diagnostic.print(argv[0],errs());return 1;}
 }
 auto binary=object::createBinary(argv[4]);
 if(!binary){errs()<<toString(binary.takeError())<<'\n';return 1;}
 auto *image=dyn_cast<object::ObjectFile>(binary->getBinary());
 if(!image){errs()<<"native import plan needs an object image\n";return 1;}
 std::set<std::string> native,nativeData,exported,roots;
 for(auto symbol:image->symbols()){
  auto name=symbol.getName();auto type=symbol.getType();auto flags=symbol.getFlags();
  if(!name||!type||!flags){if(!name)consumeError(name.takeError());if(!type)consumeError(type.takeError());if(!flags)consumeError(flags.takeError());continue;}
  if(*type==object::SymbolRef::ST_Function&&!(*flags&object::SymbolRef::SF_Undefined))native.insert(name->str());
  if(*type==object::SymbolRef::ST_Data&&!(*flags&object::SymbolRef::SF_Undefined))nativeData.insert(name->str());
 }
 std::ifstream selected(argv[5]),symbols(argv[6]);std::string line,name;
 if(!selected||!symbols){errs()<<"native import roots or stock exports missing\n";return 1;}
 while(selected>>name)roots.insert(name);
 while(std::getline(symbols,line)){
  std::istringstream fields(line);std::string crc;if(fields>>crc>>name)exported.insert(name);
 }
 if(roots.empty()){errs()<<"empty native import roots\n";return 1;}
 std::set<std::string> exportedAssemblyFunctions;
 std::set_intersection(native.begin(),native.end(),exported.begin(),exported.end(),
  std::inserter(exportedAssemblyFunctions,exportedAssemblyFunctions.end()));
 std::set<std::string> allFunctions,allPublicFunctions,allOrdinaryFunctions,allOrdinaryData,allOrdinaryDefinitions,allInlineFunctions,allConstants,allAssemblyFunctions,found;
 std::map<std::string,std::string> allData,allPublicData;
 json::Array refusals,rootPlans;
 auto names=[](const auto &values){json::Array result;for(auto &value:values)result.push_back(value);return result;};
 std::set<const Function *> selectedBodies;
 for(auto &root:roots){
  auto *function=module->getFunction(root);
  if(!function)if(auto *alias=module->getNamedAlias(root))function=ebpfos::native_set::nativeAliasTarget(*alias);
  if(function&&!function->isDeclaration())selectedBodies.insert(function);
 }
 auto refuse=[&](StringRef root,StringRef dependency,StringRef reason){
  refusals.push_back(json::Object{{"root",root.str()},{"dependency",dependency.str()},{"reason",reason.str()}});
 };
 for(auto &root:roots){
  auto *function=module->getFunction(root);
  if(!function)if(auto *alias=module->getNamedAlias(root))function=ebpfos::native_set::nativeAliasTarget(*alias);
  if(!function||function->isDeclaration())continue;
  std::set<std::string> functions,publicFunctions,ordinaryFunctions,ordinaryData,ordinaryDefinitions,inlineFunctions,constants,selectedFunctions,assemblyFunctions;
  std::map<std::string,std::string> data,publicData;
  auto refusalStart=refusals.size();
  found.insert(root);std::set<const Value *> seen;std::vector<const Value *> queue;
  auto body=[&](const Function &f){for(auto &block:f)for(auto &instruction:block)queue.push_back(&instruction);};
  body(*function);
  while(!queue.empty()){
   auto *value=queue.back();queue.pop_back();if(!seen.insert(value).second)continue;
   if(isa<MetadataAsValue>(value))continue;
   if(auto *call=dyn_cast<CallBase>(value))if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand()))
    if(!assembly->getAsmString().empty())if(auto error=ebpfos::native_set::nativeAssemblyImports(*const_cast<CallBase *>(call),*assembly,exportedAssemblyFunctions,assemblyFunctions))
     refuse(root,"asm",toString(std::move(error)));
   if(auto *callee=dyn_cast<Function>(value)){
    if(callee->isIntrinsic())continue;
    if(roots.count(callee->getName().str())||selectedBodies.count(callee)){
     selectedFunctions.insert(callee->getName().str());continue;
    }
    if(!callee->isDeclaration()){
     // A bare ELF name can belong to a different TU's static function after
     // this TU's helper was inlined away. Only its own retained original body
     // can request an import; archive lookup later still rejects ambiguity.
     auto *old=original->getFunction(callee->getName());
     auto ownBody=[&](const Function *candidate){
      auto *a=callee->getSubprogram(),*b=candidate?candidate->getSubprogram():nullptr;
      return candidate&&!candidate->isDeclaration()&&a&&b&&a->getName()==b->getName()&&a->getLine()==b->getLine()&&
       a->getFile()&&b->getFile()&&a->getFile()->getFilename()==b->getFile()->getFilename()&&
       a->getFile()->getDirectory()==b->getFile()->getDirectory();
     };
     bool available=ownBody(old)&&native.count(callee->getName().str());
     // LLVM can retain the ordinary exported alias as the definition's IR
     // and ELF name. Follow that actual alias/body only when it still names
     // this TU's original C declaration and is in the real export table.
     // Import extraction subsequently checks its complete final C ABI.
     std::string alias="__ebpfos_native_import_"+callee->getName().str();
     if(!available&&exported.count(alias)&&native.count(alias)){
      auto *bound=original->getFunction(alias);
      if(auto *named=original->getNamedAlias(alias))bound=ebpfos::native_set::nativeAliasTarget(*named);
      available=ownBody(bound)&&bound->hasExternalLinkage()&&!bound->isInterposable();
     }
     if(available&&!callee->hasFnAttribute(Attribute::AlwaysInline))functions.insert(callee->getName().str());
     else {inlineFunctions.insert(callee->getName().str());body(*callee);}
    }else if(exported.count(callee->getName().str()))ordinaryFunctions.insert(callee->getName().str());
    else if(native.count(callee->getName().str()))publicFunctions.insert(callee->getName().str());
    else refuse(root,callee->getName(),"no_original_native_function");
   }else if(auto *global=dyn_cast<GlobalVariable>(value)){
    if(global->isDeclaration()){
     if(exported.count(global->getName().str()))ordinaryData.insert(global->getName().str());
     else if(auto *owner=nativeData.count(global->getName().str())?
        ebpfos::native_set::nativePublicDataOwner(*const_cast<GlobalVariable *>(global),publicDataImage?*publicDataImage:*original,native):nullptr)
      publicData.emplace(global->getName().str(),owner->getName().str());
     else refuse(root,global->getName(),"unresolved_external_data_owner");
    }else if(exported.count(global->getName().str())&&nativeData.count(global->getName().str())&&
             ebpfos::native_set::nativePublicData(*const_cast<GlobalVariable *>(global))){
     // Linked source IR retains definitions from other C units. An existing
     // ordinary export still names that original allocation. Prepare must
     // bind the definition before optimization can fold or copy its state.
     ordinaryData.insert(global->getName().str());ordinaryDefinitions.insert(global->getName().str());
    }else if(auto *source=ebpfos::native_set::nativeDataSource(*const_cast<GlobalVariable *>(global));source&&!source->getName().empty()){
     auto *scope=function->getSubprogram();
     if(scope&&source->getFile()==scope->getFile()&&source->getName()==global->getName()&&
        ebpfos::native_set::nativeDataStorage(*const_cast<GlobalVariable *>(global)) &&
        // Newly described public records retain their ordinary export route.
        // The extra private shapes must not turn an existing public-data
        // request into a private alias with a different initializer contract.
        !(ebpfos::native_set::nativePublicData(*const_cast<GlobalVariable *>(global)) &&
          (ebpfos::native_set::nativeDataRecordPadding(*const_cast<GlobalVariable *>(global)) ||
           ebpfos::native_set::nativeDataRecordStorage(*const_cast<GlobalVariable *>(global)))))
      data.emplace(global->getName().str(),root);
     else if(auto *owner=nativeData.count(global->getName().str())&&
                ebpfos::native_set::nativePublicData(*const_cast<GlobalVariable *>(global))?
         ebpfos::native_set::nativePublicDataOwner(*const_cast<GlobalVariable *>(global),publicDataImage?*publicDataImage:*original,native):nullptr){
      // The declaration route already discovers an ordinary public export.
      // A definition needs that same owner and binding before optimization;
      // it must not be mistaken for private storage or copy its initializer.
      publicData.emplace(global->getName().str(),owner->getName().str());
      ordinaryDefinitions.insert(global->getName().str());
     }else refuse(root,global->getName(),"unsupported_source_storage");
    }else if(global->isConstant()&&global->hasInitializer()){
     constants.insert(global->getName().str());queue.push_back(global->getInitializer());
    }else refuse(root,global->getName(),"unresolved_private_storage");
   }else if(auto *alias=dyn_cast<GlobalAlias>(value)){
    if(auto *target=ebpfos::native_set::nativeAliasTarget(*const_cast<GlobalAlias *>(alias)))queue.push_back(target);
    else refuse(root,alias->getName(),"unsupported_alias_dependency");
   }else if(isa<InlineAsm>(value)){
    // Its call site was checked with actual operands and constraints.
   }else if(isa<GlobalIFunc>(value))refuse(root,value->getName(),"unsupported_ifunc_dependency");
   else if(auto *user=dyn_cast<User>(value))for(auto &operand:user->operands())queue.push_back(operand);
  }
  json::Array storage,publicStorage;
  for(auto &[variable,owner]:data)storage.push_back(json::Object{{"variable",variable},{"owner",owner}});
  for(auto &[variable,owner]:publicData)publicStorage.push_back(json::Object{{"variable",variable},{"owner",owner}});
  json::Object rootPlan{{"function",root},{"functions",names(functions)},
   {"exports",names(publicFunctions)},{"data",std::move(storage)},
   {"ordinary_functions",names(ordinaryFunctions)},{"ordinary_data",names(ordinaryData)},
   {"selected_functions",names(selectedFunctions)},{"inline_helpers",names(inlineFunctions)},
   {"module_constants",names(constants)},{"status",refusals.size()==refusalStart?"prepared":"blocked"}};
  if(!publicStorage.empty())rootPlan["public_data"]=std::move(publicStorage);
  if(!ordinaryDefinitions.empty())rootPlan["ordinary_definitions"]=names(ordinaryDefinitions);
  if(!assemblyFunctions.empty())rootPlan["assembly_functions"]=names(assemblyFunctions);
  rootPlans.push_back(std::move(rootPlan));
  allFunctions.insert(functions.begin(),functions.end());allPublicFunctions.insert(publicFunctions.begin(),publicFunctions.end());
  allOrdinaryFunctions.insert(ordinaryFunctions.begin(),ordinaryFunctions.end());allOrdinaryData.insert(ordinaryData.begin(),ordinaryData.end());
  allOrdinaryDefinitions.insert(ordinaryDefinitions.begin(),ordinaryDefinitions.end());
  allInlineFunctions.insert(inlineFunctions.begin(),inlineFunctions.end());allConstants.insert(constants.begin(),constants.end());
  allData.insert(data.begin(),data.end());
  allPublicData.insert(publicData.begin(),publicData.end());
  allAssemblyFunctions.insert(assemblyFunctions.begin(),assemblyFunctions.end());
 }
 json::Array storage,publicExports;
 for(auto &[variable,owner]:allData)storage.push_back(json::Object{{"variable",variable},{"owner",owner}});
 for(auto &function:allPublicFunctions)publicExports.push_back(json::Object{{"function",function}});
 for(auto &[variable,owner]:allPublicData)publicExports.push_back(json::Object{{"variable",variable},{"owner",owner}});
 json::Object report{{"roots_found",names(found)},{"functions",names(allFunctions)},
  {"data",std::move(storage)},{"exports",std::move(publicExports)},
  {"ordinary_functions",names(allOrdinaryFunctions)},{"ordinary_data",names(allOrdinaryData)},
  {"inline_helpers",names(allInlineFunctions)},{"module_constants",names(allConstants)},
  {"root_plans",std::move(rootPlans)},
  {"status",refusals.empty()?"prepared":"blocked"},{"refusals",std::move(refusals)},
  {"scope","source import preparation only; existing ABI/storage/module admission remains required"}};
 if(!allAssemblyFunctions.empty())report["assembly_functions"]=names(allAssemblyFunctions);
 if(!allOrdinaryDefinitions.empty())report["ordinary_definitions"]=names(allOrdinaryDefinitions);
 std::error_code error;raw_fd_ostream output(argv[7],error);if(error)return 1;
 output<<formatv("{0:2}\n",json::Value(std::move(report)));
 return 0;
}
