// SPDX-License-Identifier: GPL-2.0-only
// Host controls for the closed probe-address entry representation.
#include "native_entry_addresses.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=7)return 2;
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 3;}
 auto *function=module->getFunction("root");if(!function)return 4;
 ebpfos::ImageTypes types(argv[2],module->getDataLayout());
 auto *scope=function->getSubprogram();if(!scope)return 5;
 if(StringRef(argv[4])=="outlined") {
  SmallPtrSet<LoadInst *,8> reads;
  for(Instruction &i:instructions(function))if(auto *read=dyn_cast<LoadInst>(&i))reads.insert(read);
  ebpfos::outlineReadLoads(*module,reads);
 }
 function->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{scope->getType()}));
 if(StringRef(argv[4])=="missing-source")function->setMetadata("ebpfos.source.value-abi",nullptr);
 DIBuilder debug(*module,true);auto *address=debug.createPointerType(nullptr,64);
 SmallVector<Metadata *,8> signature(scope->getType()->getTypeArray().begin(),scope->getType()->getTypeArray().end());
 if(StringRef(argv[4])!="typed")signature[1]=address;
 auto *current=cast<DIType>(signature[1]);
 SmallVector<Metadata *,4> tags;
 SmallVector<StringRef,4> names;StringRef(argv[3]).split(names,',');
 for(StringRef name:names)tags.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,name)}));
 auto annotations=debug.getOrCreateArray(tags);
 DenseMap<DILocalVariable *,DILocalVariable *> variables;
 auto remap=[&](DILocalVariable *v) {
  if(v->getScope()!=scope || v->getArg()!=1)return v;
  auto [it,inserted]=variables.try_emplace(v,nullptr);
  if(inserted)it->second=DILocalVariable::get(context,scope,v->getName(),v->getFile(),v->getLine(),current,1,v->getFlags(),v->getAlignInBits(),annotations);
  return it->second;
 };
 SmallVector<Metadata *,16> retained;
 for(DINode *node:scope->getRetainedNodes())retained.push_back(isa<DILocalVariable>(node)?remap(cast<DILocalVariable>(node)):node);
 for(Instruction &i:instructions(function)) {
  if(auto *d=dyn_cast<DbgVariableIntrinsic>(&i))d->setVariable(remap(d->getVariable()));
  for(DPValue &d:i.getDbgValueRange())d.setVariable(remap(d.getVariable()));
 }
 scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(signature)));
 scope->replaceRetainedNodes(debug.getOrCreateArray(retained));debug.finalize();
 unsigned changed=component_link::lowerNativeProbeAddresses(*function,types);
 function=module->getFunction("root");
 unsigned second=component_link::lowerNativeProbeAddresses(*function,types);
 if(verifyModule(*module,&errs()))return 6;
 outs()<<json::Value(json::Object{{"changed",int(changed)},{"repeat",int(second)},
  {"word",function->getArg(0)->getType()->isIntegerTy(64)},
  {"logical_source",function->getMetadata("ebpfos.source.value-abi")!=nullptr},
  {"retained_pointer_profile",function->getArg(0)->getType()->isPointerTy() && function->getAttributes().hasParamAttr(0,"ebpfos.address.value")}})<<'\n';
 std::error_code error;raw_fd_ostream output(argv[5],error,sys::fs::OF_None);if(error)return 7;WriteBitcodeToFile(*module,output);
 return changed==unsigned(std::atoi(argv[6]))?0:8;
}
