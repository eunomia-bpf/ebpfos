// SPDX-License-Identifier: GPL-2.0-only
#include READ_HEADER
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3 && argc!=4)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);if(!module)return 3;
  for(Function &function:*module) {
    if(!function.getName().starts_with("case_") || function.isDeclaration())continue;
    auto name=function.getName();auto *scope=function.getSubprogram();
    bool plain=name=="case_plain",explicitRole=name=="case_explicit";
    if(!plain) {
      SmallVector<Metadata *,2> tags;
      auto tag=[&](StringRef text){tags.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,text)}));};
      tag(name=="case_trusted" ? "arg:trusted" : "arg:untrusted");
      if(name=="case_nullable")tag("arg:nullable");
      if(name=="case_nonnull")tag("arg:nonnull");
      auto *annotations=MDTuple::get(context,tags);DenseMap<DILocalVariable *,DILocalVariable *> replacements;
      auto replace=[&](DILocalVariable *v){if(v->getScope()!=scope || v->getArg()!=1)return v;auto [at,inserted]=replacements.try_emplace(v,nullptr);if(inserted)at->second=DILocalVariable::get(context,scope,v->getName(),v->getFile(),v->getLine(),v->getType(),1,v->getFlags(),v->getAlignInBits(),annotations);return at->second;};
      SmallVector<Metadata *,8> retained;for(DINode *n:scope->getRetainedNodes())retained.push_back(isa<DILocalVariable>(n)?replace(cast<DILocalVariable>(n)):n);
      for(Instruction &i:instructions(function)){if(auto *d=dyn_cast<DbgVariableIntrinsic>(&i))d->setVariable(replace(d->getVariable()));for(DPValue &d:i.getDbgValueRange())d.setVariable(replace(d.getVariable()));}
      scope->replaceRetainedNodes(MDTuple::get(context,retained));
      if(!explicitRole){if(name!="case_partial_read")function.getArg(0)->addAttr(Attribute::get(context,"ebpfos.typed.object"));if(name!="case_partial_typed")function.getArg(0)->addAttr(Attribute::get(context,"ebpfos.inferred.read.object"));}
    }
    function.addFnAttr("ebpfos.source.callable-registers");
    if(name=="case_profile")module->getFunction("profiled")->getArg(0)->addAttr(Attribute::get(context,"ebpfos.read.graph","read"));
    auto *type=function.getFunctionType();auto attributes=function.getAttributes();SmallVector<Instruction *,32> body;for(Instruction &i:instructions(function))body.push_back(&i);
    unsigned count=ebpfos::readonly_arguments::memoryPointeeABI(function,[](unsigned,DIType*){return true;},argc==4);
    if(function.getFunctionType()!=type || !function.hasFnAttribute("ebpfos.source.callable-registers"))return 4;
    unsigned position=0;for(Instruction &i:instructions(function))if(position>=body.size() || body[position++]!=&i)return 5;if(position!=body.size())return 6;
    for(Argument &argument:function.args())for(Attribute a:attributes.getParamAttrs(argument.getArgNo())) {
      if(a.isStringAttribute() && (a.getKindAsString()=="ebpfos.typed.object" || a.getKindAsString()=="ebpfos.inferred.read.object"))continue;
      if(a.isStringAttribute() && !function.getAttributes().getParamAttrs(argument.getArgNo()).hasAttribute(a.getKindAsString()))return 7;
      if(!a.isStringAttribute() && !function.getAttributes().hasParamAttr(argument.getArgNo(),a.getKindAsEnum()))return 7;
    }
    if(count && function.getAttributes().hasParamAttr(0,"ebpfos.typed.object"))return 8;
    if(count && !function.getMetadata("ebpfos.source.value-abi"))return 9;
    outs()<<name<<'\t'<<count<<'\n';
  }
  if(verifyModule(*module,&errs()))return 10;
  std::error_code errorCode;raw_fd_ostream output(argv[2],errorCode,sys::fs::OF_None);if(errorCode)return 11;WriteBitcodeToFile(*module,output);return 0;
}
