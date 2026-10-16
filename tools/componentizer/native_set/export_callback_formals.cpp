// SPDX-License-Identifier: GPL-2.0-only
// Put an actual native body, with one fixed native callback, at a typed entry.
#include "callback_formal_name.h"
#include "compiler_imports.h"
#include "declarations.h"
#include "inline_packet_body.h"
#include "erased_callback_formals.h"
#include "../native_constant_formals.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <fstream>
using namespace llvm;
using namespace ebpfos::native_set;
int main(int argc,char **argv) {
  if(argc!=7){errs()<<"usage: export-callback-formals NATIVE_IR IMAGE_BTF CATALOG REQUESTS OUTPUT_IR FRAGMENT\n";return 2;}
  LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);
  if(!m){error.print(argv[0],errs());return 1;}
  ebpfos::ImageTypes image(argv[2],m->getDataLayout());if(!image.image.data)return 1;
  auto list=read(argv[3],false);std::ifstream requests(argv[4]);std::ofstream fragment(argv[6]);
  if(!requests || !fragment)return 1;
  DIBuilder debug(*m,true);json::Array rows;unsigned count=0,index;std::string original,callback;
  while(requests>>original>>index>>callback) {
    json::Object row{{"original",original},{"index",index},{"callback",callback}};
    auto *body=m->getFunction(original),*fixed=m->getFunction(callback);std::string reason;
    auto ids=image.image.find(BTF_KIND_FUNC,original),cbIDs=image.image.find(BTF_KIND_FUNC,callback);
    auto *scope=body?body->getSubprogram():nullptr;auto signature=scope&&scope->getType()?scope->getType()->getTypeArray():DITypeRefArray();
    auto erased=body?erasedCallbackFormals(*body):std::nullopt;
    if(erased) {
      std::string target=callbackFormalName(original,index,callback);
      bool valid=erased->index==index && erased->fixed==fixed && body && !body->isDeclaration() &&
          fixed && !fixed->isDeclaration() && fixed->getCallingConv()==CallingConv::C &&
          scope && scope->getAnnotations().empty() && body->isDSOLocal() && !body->isInterposable() &&
          !body->getSection().contains("init") && !body->getSection().contains("exit") &&
          !fixed->getSection().contains("init") && !fixed->getSection().contains("exit") &&
          callbackIdentifier(original) && callbackIdentifier(callback) &&
          ids.size()==1 && cbIDs.size()==1 && list.entries.count(original) &&
          !image.functionSignatureTags.count(ids[0]) && !image.functionSignatureTags.count(cbIDs[0]) &&
          target.size()<512 && !m->getNamedValue(target);
      if(valid)valid=erasedCallbackImage(image,*body,*erased,image.image.type(ids[0])->type,
          image.image.type(cbIDs[0])->type);
      // Reference acquisition/release has positional lifetime obligations;
      // this class does not project those contracts through erased formals.
      if(valid) {
        StringRef flags=list.entries.at(original).arguments.back();
        valid &= !flags.contains("KF_ACQUIRE") && !flags.contains("KF_RELEASE");
      }
      for(auto &contract:list.contracts)if(contract.arguments[0]==original)valid=false;
      if(!valid) {
        row["status"]="refused";row["reason"]="fixed erased callback lacks complete native evidence";
        rows.push_back(std::move(row));continue;
      }
      SmallVector<Type *,8> parameters;SmallVector<AttributeSet,8> attrs;
      for(unsigned i:erased->arguments){parameters.push_back(body->getArg(i)->getType());attrs.push_back(body->getAttributes().getParamAttrs(i));}
      auto *entry=Function::Create(FunctionType::get(body->getReturnType(),parameters,false),GlobalValue::ExternalLinkage,target,*m);
      ValueToValueMapTy values;unsigned slot=0;
      for(unsigned i:erased->arguments)values[body->getArg(i)]=entry->getArg(slot++);
      SmallVector<ReturnInst *,8> returns;
      CloneFunctionInto(entry,body,values,CloneFunctionChangeType::LocalChangesOnly,returns);
      stripDebugInfo(*entry);entry->setCallingConv(CallingConv::C);
      entry->setMetadata(ebpfos::nativeConstantFormals,nullptr);
      entry->setMetadata("ebpfos.source.value-abi",nullptr);
      entry->setAttributes(AttributeList::get(c,body->getAttributes().getFnAttrs(),body->getAttributes().getRetAttrs(),attrs));
      entry->removeFnAttr(Attribute::AlwaysInline);entry->addFnAttr(Attribute::NoInline);
      auto *sp=debug.createFunction(scope->getScope(),target,target,scope->getFile(),scope->getLine(),
          debug.createSubroutineType(debug.getOrCreateTypeArray(erased->descriptions)),scope->getLine(),
          scope->getFlags(),DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized);
      sp->replaceUnit(scope->getUnit());entry->setSubprogram(sp);
      auto *location=DILocation::get(c,scope->getLine(),0,sp);SmallVector<Metadata *,8> retained;
      for(Instruction &instruction:instructions(*entry))instruction.setDebugLoc(location);
      auto logical=erased->signature->getTypeArray();
      slot=0;
      for(unsigned i=0;i<logical.size()-1;++i)if(i!=index) {
        auto *var=debug.createParameterVariable(sp,"arg"+std::to_string(i),slot+1,scope->getFile(),scope->getLine(),
            cast<DIType>(logical[i+1]),false);retained.push_back(var);
        debug.insertDbgValueIntrinsic(entry->getArg(slot++),var,debug.createExpression(),location,
            &*entry->getEntryBlock().getFirstInsertionPt());
      }
      sp->replaceRetainedNodes(debug.getOrCreateArray(retained));appendToCompilerUsed(*m,{entry});
      fragment<<"NATIVE_FUNCTION(\""<<target<<".source-callback\", "<<target<<", "<<list.entries.at(original).arguments.back()<<")\n";
      row["status"]="exported";row["native"]=target;row["erased_callback"]=true;
      rows.push_back(std::move(row));++count;continue;
    }
    if(!body || body->isDeclaration() || !fixed || fixed->isDeclaration() ||
        ids.size()!=1 || cbIDs.size()!=1 || !list.entries.count(original))reason="missing actual native body or image prototype";
    else if(body->isVarArg() || body->arg_size()>6 || index>=body->arg_size() ||
        signature.size()!=body->arg_size()+1 || body->getAddressSpace() ||
        body->isInterposable() || fixed->isInterposable() || !body->isDSOLocal() || !fixed->isDSOLocal() ||
        body->hasFnAttribute(Attribute::Naked) || body->hasFnAttribute(Attribute::AllocSize) ||
        (body->getCallingConv()!=CallingConv::C && body->getCallingConv()!=CallingConv::Fast) ||
        fixed->getCallingConv()!=CallingConv::C ||
        fixed->hasFnAttribute(Attribute::Naked) || !scope->getAnnotations().empty() ||
        body->getSection().contains("init") || body->getSection().contains("exit") ||
        fixed->getSection().contains("init") || fixed->getSection().contains("exit") ||
        !callbackIdentifier(original) || !callbackIdentifier(callback))reason="unsupported native callback interface";
    SmallVector<DILocalVariable *,8> variables(body?body->arg_size():0,nullptr);
    if(reason.empty()) {
      unsigned proto=image.image.type(ids[0])->type,cbProto=image.image.type(cbIDs[0])->type;
      auto *p=image.image.type(proto);
      if(!p || !btf_is_func_proto(p) || btf_vlen(p)!=body->arg_size()) {
        row["status"]="refused";row["reason"]="original prototype arity mismatch";rows.push_back(std::move(row));continue;
      }
      auto *formal=image.image.type(image.image.strip(btf_params(p)[index].type));
      if(!compilerImportABI(image,body->getFunctionType(),proto) ||
          !compilerImportABI(image,fixed->getFunctionType(),cbProto) ||
          !formal || !btf_is_ptr(formal) || !image.equivalent(formal->type,cbProto) ||
          !image.describesParameter(proto,scope->getType()) ||
          !fixed->getSubprogram() || !fixed->getSubprogram()->getType() ||
          !image.describesParameter(cbProto,fixed->getSubprogram()->getType()) ||
          image.functionSignatureTags.count(ids[0]))reason="callback or original prototype mismatch";
      for(auto &contract:list.contracts)if(contract.arguments[0]==original)reason="native contracts need explicit projection";
      for(unsigned i:fixed->getAttributes().indexes())if(i!=AttributeList::FunctionIndex)
        for(Attribute a:fixed->getAttributes().getAttributes(i))
          if(a.isTypeAttribute() || a.isStringAttribute() || a.hasAttribute(Attribute::InReg) ||
              a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) ||
              a.hasAttribute(Attribute::SwiftError))reason="special native callback ABI";
      for(auto &instruction:instructions(*body))if(auto *d=dyn_cast<DbgValueInst>(&instruction)) {
        auto *arg=d->getNumVariableLocationOps()==1?dyn_cast_or_null<Argument>(d->getValue()):nullptr;
        auto *v=d->getVariable();
        if(!arg || arg->getParent()!=body || v->getScope()!=scope ||
            v->getArg()!=arg->getArgNo()+1 || d->getExpression()->getNumElements())continue;
        auto *&previous=variables[arg->getArgNo()];
        if(previous && previous!=v)reason="ambiguous native formal";
        previous=v;
      }
      for(auto &arg:body->args()) {
        unsigned i=arg.getArgNo();auto *v=variables[i];
        if(!v || v->getType()!=signature[i+1] || !v->getAnnotations().empty() ||
            !ebpfos::nativeFormalType(dyn_cast_or_null<DIType>(signature[i+1]),arg.getType()))reason="unsupported source formal description";
        for(Attribute a:body->getAttributes().getParamAttrs(i))
          if(a.isTypeAttribute() || a.isStringAttribute() || a.hasAttribute(Attribute::InReg) ||
              a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) ||
              a.hasAttribute(Attribute::SwiftError))reason="special native parameter ABI";
      }
    }
    std::string target=callbackFormalName(original,index,callback);
    if(target.size()>=512 || m->getNamedValue(target))reason="native symbol collision or name limit";
    if(!reason.empty()){row["status"]="refused";row["reason"]=reason;rows.push_back(std::move(row));continue;}
    SmallVector<Type *,8> parameters;SmallVector<Metadata *,9> descriptions{signature[0]};
    SmallVector<AttributeSet,8> attrs;
    for(unsigned i=0;i<body->arg_size();++i)if(i!=index) {
      parameters.push_back(body->getArg(i)->getType());descriptions.push_back(signature[i+1]);
      attrs.push_back(body->getAttributes().getParamAttrs(i));
    }
    auto *entry=Function::Create(FunctionType::get(body->getReturnType(),parameters,false),
        GlobalValue::ExternalLinkage,target,*m);
    entry->setCallingConv(CallingConv::C);entry->addFnAttr(Attribute::NoInline);
    entry->setAttributes(AttributeList::get(c,entry->getAttributes().getFnAttrs(),body->getAttributes().getRetAttrs(),attrs));
    auto *sp=debug.createFunction(scope->getScope(),target,target,scope->getFile(),scope->getLine(),
        debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions)),scope->getLine(),
        scope->getFlags(),DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized);
    sp->replaceUnit(scope->getUnit());entry->setSubprogram(sp);
    IRBuilder<> b(BasicBlock::Create(c,"entry",entry));auto *location=DILocation::get(c,scope->getLine(),0,sp);b.SetCurrentDebugLocation(location);
    SmallVector<Value *,8> arguments;SmallVector<Metadata *,8> retained;unsigned slot=0;
    for(unsigned i=0;i<body->arg_size();++i) {
      if(i==index){arguments.push_back(fixed);continue;}
      auto *arg=entry->getArg(slot);arg->setName(variables[i]->getName());arguments.push_back(arg);
      auto *v=debug.createParameterVariable(sp,variables[i]->getName(),++slot,scope->getFile(),
          scope->getLine(),variables[i]->getType(),false);retained.push_back(v);
    }
    sp->replaceRetainedNodes(debug.getOrCreateArray(retained));
    auto *call=b.CreateCall(body,arguments);call->setCallingConv(body->getCallingConv());call->setAttributes(body->getAttributes());
    if(body->getReturnType()->isVoidTy())b.CreateRetVoid();else b.CreateRet(call);
    for(unsigned i=0;i<retained.size();++i)debug.insertDbgValueIntrinsic(entry->getArg(i),
        cast<DILocalVariable>(retained[i]),debug.createExpression(),location,entry->getEntryBlock().getTerminator());
    auto result=inlinePacketBody(*call);
    if(!result.isSuccess()){entry->eraseFromParent();row["status"]="refused";row["reason"]=result.getFailureReason();rows.push_back(std::move(row));continue;}
    appendToCompilerUsed(*m,{entry});
    fragment<<"NATIVE_FUNCTION(\""<<target<<".source-callback\", "<<target<<", "<<list.entries.at(original).arguments.back()<<")\n";
    row["status"]="exported";row["native"]=target;rows.push_back(std::move(row));++count;
  }
  if(!requests.eof())return 1;
  debug.finalize();if(verifyModule(*m,&errs()))return 1;
  std::error_code ec;raw_fd_ostream output(argv[5],ec);if(ec)return 1;WriteBitcodeToFile(*m,output);
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"exported",count},{"entries",std::move(rows)}}));
}
