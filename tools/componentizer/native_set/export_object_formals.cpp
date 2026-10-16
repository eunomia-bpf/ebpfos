// SPDX-License-Identifier: GPL-2.0-only
// Fix a closed permanent native object inside the actual native body. Remaining
// parameters keep their checked prototype; no object pointer travels in BPF.
#include "declarations.h"
#include "object_formal_name.h"
#include "object_formals.h"
#include "inline_packet_body.h"
#include "../btf_image_types.h"
#include "../btf_object_layout.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=7){errs()<<"usage: export-object-formals NATIVE_IR SOURCE_IR NATIVE_BTF BASE_DEF OUTPUT_IR FRAGMENT\n";return 2;}
  LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c),source=parseIRFile(argv[2],error,c);
  if(!m || !source){error.print(argv[0],errs());return 1;}
  if(m->getDataLayoutStr()!=source->getDataLayoutStr() || m->getTargetTriple()!=source->getTargetTriple())return 3;
  ebpfos::ImageTypes image(argv[3],m->getDataLayout());auto list=ebpfos::native_set::read(argv[4]);
  std::ofstream fragment(argv[6]);if(!fragment)return 1;DIBuilder debug(*m,true);json::Array rows;unsigned exported=0;
  for(auto &[name,target]:list.sources) {
    auto *f=source->getFunction(name);auto fact=f?ebpfos::native_set::objectFormal(*f):std::nullopt;if(!fact)continue;
    json::Object row{{"function",name},{"object",fact->object->getName().str()},{"index",fact->index}};
    auto refuse=[&](StringRef why){row["status"]="refused";row["reason"]=why.str();rows.push_back(std::move(row));};
    auto *body=m->getFunction(target);auto *scope=body?body->getSubprogram():nullptr;
    auto sig=scope&&scope->getType()?scope->getType()->getTypeArray():DITypeRefArray();
    auto *sourceScope=f->getSubprogram();
    auto sameFile=[](DIFile *a,DIFile *b){
      if(!a || !b)return false;auto x=a->getFilename(),y=b->getFilename();
      if(x.starts_with("kernel-src/"))x=x.drop_front(11);
      if(y.starts_with("kernel-src/"))y=y.drop_front(11);
      return x==y || (x.size()>y.size() && x.ends_with(y) && x[x.size()-y.size()-1]=='/') ||
          (y.size()>x.size() && y.ends_with(x) && y[y.size()-x.size()-1]=='/');
    };
    auto *g=m->getNamedGlobal(fact->object->getName());StringRef flags=list.entries.at(target).arguments.back();
    if(!body || body->isDeclaration() || body->isVarArg() || body->getAddressSpace() ||
        !sourceScope || !sameFile(scope?scope->getFile():nullptr,sourceScope->getFile()) ||
        scope->getName()!=sourceScope->getName() || scope->getLine()!=sourceScope->getLine() || !sourceScope->getAnnotations().empty() ||
        body->arg_size()!=f->arg_size()+1 || sig.size()!=body->arg_size()+1 || f->arg_size()>5 ||
        body->getReturnType()!=f->getReturnType() || (body->getCallingConv()!=CallingConv::C && body->getCallingConv()!=CallingConv::Fast) ||
        body->hasFnAttribute(Attribute::Naked) || body->hasFnAttribute(Attribute::AllocSize) || !scope->getAnnotations().empty() ||
        !g || !ebpfos::native_set::permanentZeroObject(*g) || g->isConstant()!=fact->object->isConstant() ||
        !ebpfos::native_set::sameObjectStorage(g->getValueType(),fact->object->getValueType(),m->getDataLayout()) ||
        flags.contains("KF_ACQUIRE") || flags.contains("KF_RELEASE")) {refuse("unsupported complete native/object ABI");continue;}
    bool valid=true;for(auto &contract:list.contracts)if(contract.arguments[0]==target)valid=false;
    auto ids=image.image.find(BTF_KIND_FUNC,target),vars=image.image.find(BTF_KIND_VAR,g->getName());
    valid &= ids.size()==1 && vars.size()==1;
    if(!valid){refuse("missing/contracted native interface or allocation");continue;}
    auto *proto=image.image.type(image.image.type(ids[0])->type);
    auto size=m->getDataLayout().getTypeAllocSize(g->getValueType());
    valid &= proto && btf_is_func_proto(proto) && btf_vlen(proto)==body->arg_size() &&
        !size.isScalable() && size.getFixedValue()>0 && int64_t(size.getFixedValue())==btf__resolve_size(image.image.data,image.image.type(vars[0])->type);
    SmallVector<Metadata *,16> types{sig[0]};SmallVector<AttributeSet,16> attrs;SmallVector<DILocalVariable *,16> variables(body->arg_size(),nullptr);
    for(Instruction &in:instructions(body))if(auto *d=dyn_cast<DbgValueInst>(&in)) {
      auto *v=d->getVariable();auto *a=d->getNumVariableLocationOps()==1?dyn_cast_or_null<Argument>(d->getValue()):nullptr;
      if(a && a->getParent()==body && v->getScope()==scope && v->getArg()==a->getArgNo()+1 && !d->getExpression()->getNumElements()) {
        auto *&old=variables[a->getArgNo()];if(old && old!=v)valid=false;old=v;
      }
    }
    unsigned slot=0;
    for(Argument &arg:body->args()) {
      unsigned i=arg.getArgNo();auto *v=variables[i];
      valid &= v && v->getType()==sig[i+1] && v->getAnnotations().empty() &&
          ebpfos::nativeFormalType(dyn_cast_or_null<DIType>(sig[i+1]),arg.getType());
      for(Attribute a:body->getAttributes().getParamAttrs(i))
        if(a.isTypeAttribute() || a.isStringAttribute() || a.hasAttribute(Attribute::NoAlias) || a.hasAttribute(Attribute::InReg) ||
            a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) || a.hasAttribute(Attribute::SwiftError))valid=false;
      if(i==fact->index) {
        valid &= objectParameterLayout(image,btf_params(proto)[i].type,dyn_cast_or_null<DIType>(fact->signature->getTypeArray()[i+1])) &&
            arg.getType()->isPointerTy() && !arg.getType()->getPointerAddressSpace() &&
            arg.getDereferenceableBytes()<=size.getKnownMinValue() && arg.getDereferenceableOrNullBytes()<=size.getKnownMinValue() &&
            arg.getParamAlign().valueOrOne()<=g->getAlign().valueOrOne();
      } else {
        auto *src=f->getArg(fact->arguments[slot++]);
        valid &= src->getType()==arg.getType() && image.describesParameter(btf_params(proto)[i].type,
            dyn_cast_or_null<DIType>(fact->signature->getTypeArray()[i+1]));
        types.push_back(sig[i+1]);attrs.push_back(body->getAttributes().getParamAttrs(i));
      }
    }
    std::string symbol=ebpfos::native_set::objectFormalName(target,fact->index,g->getName(),ebpfos::native_set::objectStorageContract(*g));
    StringRef original,object,storage;unsigned index;
    if(!ebpfos::native_set::objectFormalName(symbol,original,index,object,storage) || symbol.size()>=512)valid=false;
    if(!valid){refuse("source/physical contract or real allocation differs");continue;}
    if(m->getNamedValue(symbol)){row["status"]="existing";rows.push_back(std::move(row));continue;}
    SmallVector<Type *,16> params;for(unsigned i=0;i<body->arg_size();++i)if(i!=fact->index)params.push_back(body->getArg(i)->getType());
    auto *entry=Function::Create(FunctionType::get(body->getReturnType(),params,false),GlobalValue::ExternalLinkage,symbol,*m);
    entry->setCallingConv(CallingConv::C);entry->addFnAttr(Attribute::NoInline);
    entry->setAttributes(AttributeList::get(c,entry->getAttributes().getFnAttrs(),body->getAttributes().getRetAttrs(),attrs));
    auto *sp=debug.createFunction(scope->getScope(),symbol,symbol,scope->getFile(),scope->getLine(),debug.createSubroutineType(debug.getOrCreateTypeArray(types)),scope->getLine(),scope->getFlags(),DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized);
    sp->replaceUnit(scope->getUnit());entry->setSubprogram(sp);IRBuilder<> b(BasicBlock::Create(c,"entry",entry));
    auto *loc=DILocation::get(c,scope->getLine(),0,sp);b.SetCurrentDebugLocation(loc);
    SmallVector<Value *,16> args;SmallVector<Metadata *,16> retained;slot=0;
    for(unsigned i=0;i<body->arg_size();++i)if(i==fact->index)args.push_back(g);else {
      auto *a=entry->getArg(slot);auto *v=debug.createParameterVariable(sp,"arg"+std::to_string(i),++slot,scope->getFile(),scope->getLine(),cast<DIType>(sig[i+1]),false);
      retained.push_back(v);args.push_back(a);
    }
    sp->replaceRetainedNodes(debug.getOrCreateArray(retained));auto *call=b.CreateCall(body,args);call->setCallingConv(body->getCallingConv());call->setAttributes(body->getAttributes());
    if(body->getReturnType()->isVoidTy())b.CreateRetVoid();else b.CreateRet(call);
    for(unsigned i=0;i<retained.size();++i)debug.insertDbgValueIntrinsic(entry->getArg(i),cast<DILocalVariable>(retained[i]),debug.createExpression(),loc,entry->getEntryBlock().getTerminator());
    auto inlined=ebpfos::native_set::inlinePacketBody(*call);
    if(!inlined.isSuccess()){entry->eraseFromParent();refuse(inlined.getFailureReason());continue;}
    // The removed argument now addresses a global. ArgMem-only summaries on
    // the old body cannot describe this interface; keep the normal conservative
    // call effects until ordinary optimization derives the new body summary.
    entry->setMemoryEffects(MemoryEffects::unknown());
    appendToCompilerUsed(*m,{entry});fragment<<"NATIVE_FUNCTION(\""<<symbol<<".source-object\", "<<symbol<<", "<<flags.str()<<")\n";
    row["status"]="exported";row["symbol"]=symbol;rows.push_back(std::move(row));++exported;
  }
  debug.finalize();if(verifyModule(*m,&errs()))return 1;
  if(exported){std::error_code ec;raw_fd_ostream out(argv[5],ec);if(ec)return 1;WriteBitcodeToFile(*m,out);}
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"source_bindings_examined",list.sources.size()},{"exported",exported},{"entries",std::move(rows)}}));
}
