// SPDX-License-Identifier: GPL-2.0-only
// Export selected, internally optimized functions through the source C ABI.
// The default keeps the implementation's convention; --inline-entry emits
// one C body and updates its existing direct callers at compile time.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <fstream>
#include <set>
#include <vector>
using namespace llvm;
int main(int argc,char **argv)
{
 bool direct=argc==5 && StringRef(argv[3])=="--inline-entry";
 if(argc!=3 && !direct){errs()<<"usage: export-abi INPUT.bc OUTPUT.bc [--inline-entry MEMBERS]\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 1;}
 std::set<std::string> selected;
 if(direct){std::ifstream input(argv[4]);std::string name;while(std::getline(input,name))if(!name.empty())selected.insert(name);if(!input.eof()||selected.empty())return 1;}
 std::vector<Function *> exports;
 for(auto &function:*module)if(!function.isDeclaration() &&
    (direct ? selected.count(function.getName().str()) &&
      (function.getCallingConv()!=CallingConv::C || function.hasLocalLinkage() || function.hasHiddenVisibility() ||
       (function.getSubprogram() && (function.getSubprogram()->isLocalToUnit() ||
        function.getSubprogram()->getType()->getCC()==dwarf::DW_CC_nocall))) :
      !function.hasLocalLinkage() && function.getCallingConv()!=CallingConv::C))exports.push_back(&function);
 // No approximation of a target-specific convention. The Fast convention
 // comes from LLVM's optimization of a fixed C source signature.
 for(auto *function:exports)
  if((function->getCallingConv()!=CallingConv::Fast && !(direct&&function->getCallingConv()==CallingConv::C)) || function->isVarArg() || !function->getSubprogram()){
   errs()<<"unsupported public calling convention: "<<function->getName()<<'\n';return 1;
  }
 DIBuilder debug(*module,true);
 for(auto *body:exports){
  std::string name=body->getName().str();auto linkage=body->getLinkage();auto visibility=body->getVisibility();
  body->setName(name+".implementation");body->setLinkage(GlobalValue::InternalLinkage);
  body->setVisibility(GlobalValue::DefaultVisibility);
  auto *entry=Function::Create(body->getFunctionType(),direct?GlobalValue::ExternalLinkage:linkage,body->getAddressSpace(),name,module.get());
  entry->setVisibility(direct?GlobalValue::DefaultVisibility:visibility);entry->setCallingConv(CallingConv::C);
  entry->setAttributes(body->getAttributes());entry->setSection(body->getSection());
  auto *source=body->getSubprogram();
  // LLVM marks an internally specialized C body DW_CC_nocall. This public
  // wrapper supplies the C calling convention; retain every source type.
  auto publicType=[&](DISubroutineType *type){
   return type && type->getCC()==dwarf::DW_CC_nocall?
    debug.createSubroutineType(type->getTypeArray(),type->getFlags(),0):type;
  };
  auto *scope=debug.createFunction(source->getScope(),name,name,source->getFile(),source->getLine(),
    publicType(source->getType()),source->getScopeLine(),source->getFlags(),source->getSPFlags() & ~DISubprogram::SPFlagLocalToUnit);
  scope->replaceUnit(source->getUnit());entry->setSubprogram(scope);
  if(auto *signature=body->getMetadata("ebpfos.source.value-abi")){
   if(signature->getNumOperands()!=1 || !isa<DISubroutineType>(signature->getOperand(0))){
    errs()<<"invalid source signature: "<<name<<'\n';return 1;
   }
   entry->setMetadata("ebpfos.source.value-abi",MDNode::get(context,publicType(cast<DISubroutineType>(signature->getOperand(0)))));
  }
  if(auto *transport=body->getMetadata("ebpfos.source.transport-abi"))
   entry->setMetadata("ebpfos.source.transport-abi",transport);
  // The export retains the same physical formals and constant-specialized
  // implementation. Keep its original-formal mapping for checked imports;
  // source type equality alone cannot distinguish two specializations.
  if(auto *projection=body->getMetadata("ebpfos.native.constant-formals"))
   entry->setMetadata("ebpfos.native.constant-formals",projection);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",entry));
  builder.SetCurrentDebugLocation(DILocation::get(context,source->getLine(),0,scope));
  SmallVector<Value *,8> arguments;
  SmallVector<Metadata *,8> parameters;auto signature=source->getType()->getTypeArray();
  for(auto &argument:entry->args()){
   arguments.push_back(&argument);unsigned index=argument.getArgNo()+1;
   if(index>=signature.size())continue;
   auto *type=dyn_cast_or_null<DIType>(signature[index]);if(!type)continue;
   // The later memory-contract pass reads formal descriptions as well as
   // the prototype. Preserve source argument annotations, without adding
   // nonnull/trusted or optimizer assumptions to the wrapper.
   DILocalVariable *original=nullptr;
   for(auto *node:source->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
    if(variable->getScope()==source && variable->getArg()==index)original=variable;
   auto *variable=DILocalVariable::get(context,scope,"ebpfos_export_arg"+std::to_string(index),
     source->getFile(),source->getLine(),type,index,DINode::FlagArtificial,
     original?original->getAlignInBits():0,original?original->getAnnotations():DINodeArray());
   parameters.push_back(variable);
   debug.insertDbgValueIntrinsic(&argument,variable,debug.createExpression(),
     DILocation::get(context,source->getLine(),0,scope),builder.GetInsertBlock());
  }
  // The physical packet formal can be void*. Its retained representation
  // describes which words carry addresses, and is needed at another checked
  // compiled import. Keep that existing type in the new export's scope.
  for(auto *node:source->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node)){
   if(variable->getScope()!=source)continue;
   auto *pointer=dyn_cast_or_null<DIDerivedType>(variable->getType());
   auto *record=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type?
    dyn_cast_or_null<DICompositeType>(pointer->getBaseType()):nullptr;
   if(!record || !record->getName().starts_with("__ebpfos_scalar_tail_"))continue;
   parameters.push_back(DILocalVariable::get(context,scope,variable->getName(),variable->getFile(),
    variable->getLine(),variable->getType(),variable->getArg(),variable->getFlags(),
    variable->getAlignInBits(),variable->getAnnotations()));
  }
  scope->replaceRetainedNodes(debug.getOrCreateArray(parameters));
  auto *call=builder.CreateCall(body,arguments);call->setCallingConv(body->getCallingConv());
  call->setAttributes(body->getAttributes());
  if(body->getReturnType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(call);
  if(direct){
   // All source formals, attributes and computations stay unchanged. Existing
   // calls use this C export; inline its original implementation only here,
   // leaving one real body and no runtime adapter or duplicate private copy.
   body->replaceAllUsesWith(entry);call->setCalledFunction(body);
   for(auto &function:*module)for(auto &instruction:instructions(function))
    if(auto *site=dyn_cast<CallBase>(&instruction);site &&
       site->getCalledOperand()->stripPointerCasts()==entry)site->setCallingConv(CallingConv::C);
   InlineFunctionInfo info;
   if(!InlineFunction(*call,info).isSuccess() || !body->use_empty()){
    errs()<<"cannot inline C export: "<<name<<'\n';return 1;
   }
   body->eraseFromParent();
  }
 }
 debug.finalize();
 if(verifyModule(*module,&errs()))return 1;
 std::error_code error;raw_fd_ostream output(argv[2],error,sys::fs::OF_None);
 if(error){errs()<<error.message()<<'\n';return 1;}
 WriteBitcodeToFile(*module,output);return 0;
}
