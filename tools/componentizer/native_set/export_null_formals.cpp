// SPDX-License-Identifier: GPL-2.0-only
// Specialize explicit NULL formals in retained native code before ordinary
// scalar-tail packing. The original implementation and all its callers stay.
#include "declarations.h"
#include "inline_packet_body.h"
#include "../native_constant_formals.h"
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
  if(argc!=6){errs()<<"usage: export-null-formals NATIVE_IR BASE_DEF REQUESTS OUTPUT_IR FRAGMENT\n";return 2;}
  LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);
  if(!m){error.print(argv[0],errs());return 1;}
  auto list=ebpfos::native_set::read(argv[2]);std::ifstream requests(argv[3]);std::ofstream fragment(argv[5]);
  if(!requests || !fragment)return 1;
  DIBuilder d(*m,true);json::Array rows;unsigned exported=0;std::string name;unsigned mask;
  while(requests>>name>>mask) {
    json::Object row{{"function",name},{"null_mask",mask}};std::string reason;
    auto found=list.sources.find(name);auto *body=found==list.sources.end()?nullptr:m->getFunction(found->second);
    auto *scope=body?body->getSubprogram():nullptr;
    auto sig=scope&&scope->getType()?scope->getType()->getTypeArray():DITypeRefArray();
    unsigned count=body?body->arg_size():0;
    SmallVector<DILocalVariable *,16> variables(count,nullptr);
    if(!body || body->isDeclaration())reason="missing declared actual native body";
    else if(!mask || count>16 || (mask>>count) || body->isVarArg() || body->getAddressSpace() ||
        sig.size()!=count+1 || !scope->getAnnotations().empty() ||
        body->hasFnAttribute(Attribute::Naked) || body->hasFnAttribute(Attribute::AllocSize) ||
        (body->getCallingConv()!=CallingConv::C && body->getCallingConv()!=CallingConv::Fast))reason="unsupported complete native ABI";
    if(reason.empty()) {
      for(auto &instruction:instructions(body))if(auto *dbg=dyn_cast<DbgValueInst>(&instruction)) {
        auto *v=dbg->getVariable();auto *arg=dbg->getNumVariableLocationOps()==1?dyn_cast_or_null<Argument>(dbg->getValue()):nullptr;
        if(!arg || arg->getParent()!=body || v->getScope()!=scope || v->getArg()!=arg->getArgNo()+1 ||
            dbg->getExpression()->getNumElements())continue;
        auto *&old=variables[arg->getArgNo()];if(old && old!=v)reason="ambiguous native parameter";old=v;
      }
      for(auto &arg:body->args()) {
        unsigned i=arg.getArgNo();auto *v=variables[i];
        if(!v || v->getType()!=sig[i+1] || !v->getAnnotations().empty() ||
            !ebpfos::nativeFormalType(dyn_cast_or_null<DIType>(sig[i+1]),arg.getType()))reason="missing or annotated source parameter";
        for(Attribute a:body->getAttributes().getParamAttrs(i))
          if(a.isTypeAttribute() || a.isStringAttribute() || a.hasAttribute(Attribute::InReg) ||
              a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) || a.hasAttribute(Attribute::SwiftError))reason="unsupported parameter ABI attribute";
        if(mask&(1u<<i)) {
          if(!arg.getType()->isPointerTy() || arg.hasNonNullAttr() || arg.getDereferenceableBytes())reason="NULL requires an uncontracted nullable pointer";
          std::set<DIType *> seen;
          for(auto *type=dyn_cast_or_null<DIType>(sig[i+1]);type;) {
            if(!seen.insert(type).second){reason="cyclic source qualifiers";break;}
            auto *derived=dyn_cast<DIDerivedType>(type);
            if(!derived || !derived->getAnnotations().empty()){reason="annotated NULL formal";break;}
            if(derived->getTag()==dwarf::DW_TAG_pointer_type)break;
            type=derived->getBaseType();
          }
        }
      }
      // Parameter-dependent tags require an explicit projection, never an
      // implicit loss/reindexing, including contracts on other parameters.
      for(auto &contract:list.contracts)if(contract.arguments[0]==found->second)reason="native contracts require an explicit projection";
    }
    std::string symbol=body?"__ebpfos_native_null_"+std::to_string(mask)+"_"+body->getName().str():"";
    if(reason.empty() && m->getNamedValue(symbol))reason="native NULL export collision";
    if(!reason.empty()){row["status"]="refused";row["reason"]=reason;rows.push_back(std::move(row));continue;}
    SmallVector<Type *,16> parameters;SmallVector<Metadata *,17> types{sig[0]};SmallVector<AttributeSet,16> attrs;
    for(unsigned i=0;i<count;++i)if(!(mask&(1u<<i))){parameters.push_back(body->getArg(i)->getType());types.push_back(sig[i+1]);attrs.push_back(body->getAttributes().getParamAttrs(i));}
    auto *entry=Function::Create(FunctionType::get(body->getReturnType(),parameters,false),GlobalValue::ExternalLinkage,symbol,*m);
    entry->setCallingConv(CallingConv::C);entry->addFnAttr(Attribute::NoInline);
    entry->setAttributes(AttributeList::get(c,entry->getAttributes().getFnAttrs(),body->getAttributes().getRetAttrs(),attrs));
    auto *sp=d.createFunction(scope->getScope(),symbol,symbol,scope->getFile(),scope->getLine(),d.createSubroutineType(d.getOrCreateTypeArray(types)),scope->getLine(),scope->getFlags(),DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized);
    sp->replaceUnit(scope->getUnit());entry->setSubprogram(sp);
    IRBuilder<> b(BasicBlock::Create(c,"entry",entry));auto *loc=DILocation::get(c,scope->getLine(),0,sp);b.SetCurrentDebugLocation(loc);
    SmallVector<Value *,16> args;unsigned slot=0;SmallVector<Metadata *,16> retained;
    for(unsigned i=0;i<count;++i) {
      if(mask&(1u<<i))args.push_back(ConstantPointerNull::get(cast<PointerType>(body->getArg(i)->getType())));
      else {
        auto *arg=entry->getArg(slot);arg->setName(variables[i]->getName());args.push_back(arg);
        auto *v=d.createParameterVariable(sp,variables[i]->getName(),++slot,scope->getFile(),scope->getLine(),variables[i]->getType(),false);
        retained.push_back(v);
      }
    }
    sp->replaceRetainedNodes(d.getOrCreateArray(retained));
    auto *call=b.CreateCall(body,args);call->setCallingConv(body->getCallingConv());call->setAttributes(body->getAttributes());
    if(body->getReturnType()->isVoidTy())b.CreateRetVoid();else b.CreateRet(call);
    for(unsigned i=0;i<retained.size();++i)d.insertDbgValueIntrinsic(entry->getArg(i),cast<DILocalVariable>(retained[i]),d.createExpression(),loc,entry->getEntryBlock().getTerminator());
    auto result=ebpfos::native_set::inlinePacketBody(*call);
    if(!result.isSuccess()){entry->eraseFromParent();row["status"]="refused";row["reason"]=result.getFailureReason();rows.push_back(std::move(row));continue;}
    appendToCompilerUsed(*m,{entry});
    fragment<<"NATIVE_FUNCTION("<<name<<", "<<symbol<<", "<<list.entries.at(found->second).arguments.back()<<")\n";
    row["status"]="exported";row["native_symbol"]=symbol;row["remaining_formals"]=parameters.size();rows.push_back(std::move(row));++exported;
  }
  if(!requests.eof()){errs()<<"invalid NULL-formal request\n";return 1;}
  d.finalize();if(verifyModule(*m,&errs()))return 1;
  if(exported){std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 1;WriteBitcodeToFile(*m,out);}
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"exported",exported},{"entries",std::move(rows)}}));
}
