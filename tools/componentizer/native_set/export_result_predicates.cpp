// SPDX-License-Identifier: GPL-2.0-only
// Project an unchanged native pointer result to its sole source observation.
#include "result_predicate_calls.h"
#include "debug_scalar_arguments.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
using namespace llvm;
using namespace ebpfos::native_set;
static std::unique_ptr<Module> load(StringRef path,LLVMContext &context) {
  SMDiagnostic error;auto module=parseIRFile(path,error,context);
  if(!module){error.print("result-predicates",errs());exit(1);}return module;
}
static void save(Module &module,StringRef path) {
  if(verifyModule(module,&errs()))report_fatal_error("invalid result predicate module");
  std::error_code error;raw_fd_ostream output(path,error);if(error)report_fatal_error(Twine(error.message()));
  WriteBitcodeToFile(module,output);
}
int main(int argc,char **argv) {
  if(argc<2)return 2;
  LLVMContext context;StringRef mode(argv[1]);
  if(mode=="inventory" && argc==4) {
    auto module=load(argv[2],context);json::Array rows;
    for(auto &f:*module)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i)) {
      SmallVector<ICmpInst *,4> uses;auto spec=resultPredicate(*call,uses);if(!spec)continue;
      auto *source=call->getCalledFunction();
      rows.push_back(json::Object{{"function",source->getName().str()},
          {"caller",f.getName().str()},{"predicate",unsigned(spec->predicate)},
          {"constant",std::to_string(spec->constant)},
          {"source",resultPredicateName(source->getName(),*spec)}});
    }
    std::error_code error;raw_fd_ostream out(argv[3],error);if(error)return 1;
    out<<formatv("{0:2}\n",json::Value(std::move(rows)));return 0;
  }
  if(mode=="rewrite" && argc==5) {
    auto module=load(argv[2],context);auto list=read(argv[3]);
    unsigned changed=bindResultPredicateCalls(*module,list);save(*module,argv[4]);outs()<<changed<<'\n';return 0;
  }
  if(mode!="export" || argc!=8)return 2;
  auto module=load(argv[2],context);auto list=read(argv[3]);
  auto input=MemoryBuffer::getFile(argv[4]);if(!input)return 1;
  auto parsed=json::parse((*input)->getBuffer());if(!parsed)return 1;
  auto *requests=parsed->getAsArray();if(!requests)return 1;
  std::ofstream fragment(argv[6]);if(!fragment)return 1;
  json::Array rows;DIBuilder debug(*module,true);std::set<std::string> seen;
  for(auto &request:*requests) {
    auto *object=request.getAsObject();if(!object)return 1;
    auto function=object->getString("function"),constant=object->getString("constant");
    auto predicate=object->getInteger("predicate");uint64_t bits=0;
    if(!function || !constant || !predicate || !supportedResultPredicate(*predicate) ||
        constant->getAsInteger(10,bits))return 1;
    ResultPredicate spec{ICmpInst::Predicate(*predicate),bits};
    auto name=resultPredicateName(*function,spec);if(!seen.insert(name).second)continue;
    Function *body=module->getFunction(*function);auto *scope=body?body->getSubprogram():nullptr;
    auto signature=scope && scope->getType()?scope->getType()->getTypeArray():DITypeRefArray();
    auto mapping=list.sources.find(function->str());std::string reason,flags;
    if(!body || body->isDeclaration())reason="missing original native body";
    else if(!body->getReturnType()->isPointerTy() || body->getReturnType()->getPointerAddressSpace() ||
        body->isVarArg() || body->getAddressSpace() ||
        (body->getCallingConv()!=CallingConv::C && body->getCallingConv()!=CallingConv::Fast) ||
        body->hasFnAttribute(Attribute::Naked) || body->hasFnAttribute(Attribute::ReturnsTwice) ||
        !scope || signature.size()!=body->arg_size()+1 || !scope->getAnnotations().empty())
      reason="requires complete pointer-result C ABI";
    if(reason.empty() && (mapping==list.sources.end() ||
        list.entries.at(mapping->second).macro!="NATIVE_FUNCTION"))reason="original native declaration required";
    if(reason.empty()) {
      // Function flags survive the original call. RET_NULL describes a
      // pointer interface and is removed from the scalar projection. Lifetime,
      // parameter or result contracts require their own checked projection.
      SmallVector<StringRef,8> parts;StringRef(list.entries.at(mapping->second).arguments[2]).split(parts,'|');
      for(auto part:parts) {
        part=part.trim();
        if(part=="KF_RET_NULL" || part=="0")continue;
        if(part!="KF_DESTRUCTIVE" && part!="KF_SLEEPABLE")reason="unsupported native function contract";
        if(!flags.empty())flags+=" | ";flags+=part.str();
      }
      if(flags.empty())flags="0";
      for(auto &contract:list.contracts)if(contract.arguments[0]==mapping->second ||
          contract.arguments[0]==*function)reason="source parameter/result contract requires projection";
    }
    SmallVector<DILocalVariable *,16> variables(body?body->arg_size():0,nullptr);
    if(reason.empty()) {
      for(auto &i:instructions(body))if(auto *value=dyn_cast<DbgValueInst>(&i)) {
        auto *v=value->getVariable();auto *arg=value->getNumVariableLocationOps()==1?
            dyn_cast_or_null<Argument>(value->getValue()):nullptr;
        if(!arg || arg->getParent()!=body || v->getScope()!=scope ||
            v->getArg()!=arg->getArgNo()+1 || (value->getExpression()->getNumElements() && !booleanDescription(*value,*arg)))continue;
        auto *&old=variables[arg->getArgNo()];
        if(old && (old->getType()!=v->getType() || old->getName()!=v->getName()))reason="ambiguous source parameter";
        old=v;
      }
      for(Argument &arg:body->args()) {
        auto *v=variables[arg.getArgNo()];
        if((!arg.getType()->isPointerTy() && !arg.getType()->isIntegerTy()) ||
            (arg.getType()->isIntegerTy() && arg.getType()->getIntegerBitWidth()>64) ||
            (arg.getType()->isPointerTy() && arg.getType()->getPointerAddressSpace()))
          reason="unsupported source register ABI";
        if(!v || v->getType()!=signature[arg.getArgNo()+1] || !v->getAnnotations().empty() ||
            v->getName().contains("__"))
          reason="complete source parameter mapping required";
        for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
            Attribute::Preallocated,Attribute::InReg,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError})
          if(arg.hasAttribute(kind))reason="unsupported source parameter ABI";
      }
    }
    json::Object row{{"function",function->str()},{"source",name}};
    if(!reason.empty()) {row["status"]="refused";row["reason"]=reason;rows.push_back(std::move(row));continue;}
    if(module->getNamedValue(name))report_fatal_error("result predicate export collision");
    SmallVector<Type *,16> parameters(body->getFunctionType()->params());
    auto *entry=Function::Create(FunctionType::get(Type::getInt64Ty(context),parameters,false),
        GlobalValue::ExternalLinkage,name,*module);entry->addFnAttr(Attribute::NoInline);
    SmallVector<Metadata *,16> types{debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned)};
    for(unsigned i=1;i<signature.size();++i)types.push_back(signature[i]);
    auto *entryScope=debug.createFunction(scope->getScope(),name,name,scope->getFile(),scope->getLine(),
        debug.createSubroutineType(debug.getOrCreateTypeArray(types)),scope->getLine(),
        DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized);
    entryScope->replaceUnit(scope->getUnit());entry->setSubprogram(entryScope);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",entry));
    builder.SetCurrentDebugLocation(DILocation::get(context,scope->getLine(),0,entryScope));
    SmallVector<Value *,16> args;SmallVector<Metadata *,16> retained;
    SmallVector<AttributeSet,16> attrs;
    for(Argument &arg:entry->args()) {
      unsigned i=arg.getArgNo();auto *v=variables[i];arg.setName(v->getName());args.push_back(&arg);
      attrs.push_back(body->getAttributes().getParamAttrs(i));
      auto *copy=debug.createParameterVariable(entryScope,v->getName(),i+1,v->getFile(),v->getLine(),
          v->getType(),true,DINode::FlagArtificial);retained.push_back(copy);
      debug.insertDbgValueIntrinsic(&arg,copy,debug.createExpression(),
          DILocation::get(context,scope->getLine(),0,entryScope),&entry->getEntryBlock());
    }
    entry->setAttributes(AttributeList::get(context,entry->getAttributes().getFnAttrs(),AttributeSet(),attrs));
    auto *call=builder.CreateCall(body,args);call->setCallingConv(body->getCallingConv());call->setAttributes(body->getAttributes());
    auto *constantValue=ConstantExpr::getIntToPtr(builder.getInt64(bits),body->getReturnType());
    auto *condition=builder.CreateICmp(spec.predicate,call,constantValue);
    builder.CreateRet(builder.CreateZExt(condition,builder.getInt64Ty()));
    entryScope->replaceRetainedNodes(debug.getOrCreateArray(retained));appendToCompilerUsed(*module,{entry});
    fragment<<"NATIVE_FUNCTION("<<name<<", "<<name<<", "<<flags<<")\n";
    fragment<<"NATIVE_PROTOTYPE("<<name<<")\n";
    row["status"]="exported";row["flags"]=flags;row["physical_arguments"]=unsigned(entry->arg_size());rows.push_back(std::move(row));
  }
  debug.finalize();save(*module,argv[5]);
  std::error_code error;raw_fd_ostream report(argv[7],error);if(error)return 1;
  report<<formatv("{0:2}\n",json::Value(std::move(rows)));return 0;
}
