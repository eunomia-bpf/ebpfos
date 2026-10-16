// SPDX-License-Identifier: GPL-2.0-only
// Stronger string interfaces from configured Clang printf contracts. Originals
// stay callable; each new C entry contains the original body, without a bridge.
#include "declarations.h"
#include "string_contract_name.h"
#include "string_contract_types.h"
#include "append_object_interfaces.h"
#include "inline_packet_body.h"
#include "../btf_image_types.h"
#include "../btf_object_layout.h"
#include "variadic_word_calls.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=7 && argc!=8){errs()<<"usage: export-string-contracts NATIVE BTF DEF CLANG_FORMATS OUTPUT FRAGMENT [OUTPUT_BTF]\n";return 2;}
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print("string contracts",errs());return 1;}
  ebpfos::ImageTypes types(argv[2],module->getDataLayout());auto list=ebpfos::native_set::read(argv[3]);
  unsigned retained=argc==8?ebpfos::native_set::appendObjectInterfaces(*module,types,list):0;
  auto input=MemoryBuffer::getFile(argv[4]);if(!input)return 1;
  auto value=json::parse((*input)->getBuffer());if(!value || !value->getAsArray())return 2;
  std::map<std::string,std::set<std::pair<int64_t,int64_t>>> contracts;
  for(auto &record:*value->getAsArray()) {
    auto *row=record.getAsObject();auto name=row?row->getString("function"):std::nullopt;
    auto *annotations=row?row->getArray("printf"):nullptr;
    if(!name || !annotations)return 2;
    for(auto &annotation:*annotations) {
      auto *item=annotation.getAsObject();auto index=item?item->getInteger("index"):std::nullopt,first=item?item->getInteger("first"):std::nullopt;
      if(!index || !first || *index<0 || *first<0)return 2;
      contracts[name->str()].insert({*index,*first});
    }
  }
  DIBuilder debug(*module,true);std::ofstream fragment(argv[6]);json::Array rows;unsigned count=0;
  for(auto &[name,annotations]:contracts) {
    json::Object row{{"function",name}};std::string reason;
    auto *body=module->getFunction(name);auto registered=list.entries.find(name);
    auto *scope=body?body->getSubprogram():nullptr;
    auto signature=scope && scope->getType()?scope->getType()->getTypeArray():DITypeRefArray();
    unsigned index=annotations.empty()?5:annotations.begin()->first;
    auto ids=types.image.find(BTF_KIND_FUNC,name);
    auto *proto=ids.size()==1?types.image.type(types.image.type(ids[0])->type):nullptr;
    if(annotations.size()!=1 || annotations.begin()->second || index>=5)reason="not one fixed printf contract";
    else if(!body || body->isDeclaration() || body->isVarArg() || body->arg_size()>5 || index>=body->arg_size() ||
            body->getCallingConv()!=CallingConv::C || body->getAddressSpace() ||
            body->hasFnAttribute(Attribute::Naked) || body->hasFnAttribute(Attribute::AllocSize) ||
            body->hasFnAttribute(Attribute::NoReturn) || body->hasFnAttribute(Attribute::ReturnsTwice) ||
            body->isInterposable() || !scope || !scope->getAnnotations().empty() ||
            signature.size()!=body->arg_size()+1)reason="missing ordinary complete native C body";
    else if(registered==list.entries.end() || !proto || !btf_is_func_proto(proto) ||
            btf_vlen(proto)!=body->arg_size() || types.functionSignatureTags.count(ids[0]))reason="missing or annotated original image prototype";
    else if(!ebpfos::native_set::variadicStringType(signature,index+1) ||
        !ebpfos::native_set::kernelStringParameter(types.image,btf_params(proto)[index].type))reason="printf formal is not an ordinary kernel char string";
    else if(StringRef(btf__name_by_offset(types.image.data,btf_params(proto)[index].name_off)).contains("__"))
      reason="format formal already carries a name contract";
    bool valid=reason.empty();
    if(valid) {
      valid &= types.describesParameter(proto->type,dyn_cast_or_null<DIType>(signature[0]));
      for(Argument &arg:body->args()) {
        auto *description=dyn_cast_or_null<DIType>(signature[arg.getArgNo()+1]);
        valid &= (arg.getType()->isIntegerTy() || (arg.getType()->isPointerTy() && !arg.getType()->getPointerAddressSpace())) &&
            objectParameterLayout(types,btf_params(proto)[arg.getArgNo()].type,description);
        for(Attribute a:body->getAttributes().getParamAttrs(arg.getArgNo()))
          if(a.isTypeAttribute() || a.isStringAttribute() || a.hasAttribute(Attribute::InReg) ||
              a.hasAttribute(Attribute::Nest) || a.hasAttribute(Attribute::SwiftSelf) || a.hasAttribute(Attribute::SwiftError))valid=false;
      }
      for(Instruction &in:instructions(body))if(auto *d=dyn_cast<DbgVariableIntrinsic>(&in))
        if(d->getVariable()->getArg() && d->getVariable()->getScope()==scope && !d->getVariable()->getAnnotations().empty())valid=false;
      for(auto &contract:list.contracts)if(contract.arguments[0]==name)valid=false;
      if(!valid)reason="source/native ABI or parameter contracts differ";
    }
    if(!reason.empty()){row["status"]="refused";row["reason"]=reason;rows.push_back(std::move(row));continue;}
    std::string symbol=ebpfos::native_set::stringContractName(name,index);
    if(module->getNamedValue(symbol)){row["status"]="existing";rows.push_back(std::move(row));continue;}
    if(!types.image.find(BTF_KIND_FUNC,symbol).empty())report_fatal_error("string interface exists only in image BTF");
    auto *entry=Function::Create(body->getFunctionType(),GlobalValue::ExternalLinkage,symbol,*module);
    entry->setAlignment(body->getAlign());entry->setVisibility(body->getVisibility());
    entry->setCallingConv(CallingConv::C);entry->setAttributes(body->getAttributes());entry->removeFnAttr(Attribute::AlwaysInline);entry->addFnAttr(Attribute::NoInline);
    auto *described=debug.createFunction(scope->getScope(),symbol,symbol,scope->getFile(),scope->getLine(),
        scope->getType(),scope->getScopeLine(),DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    described->replaceUnit(scope->getUnit());
    entry->setSubprogram(described);auto *block=BasicBlock::Create(context,"entry",entry);IRBuilder<> b(block);
    b.SetCurrentDebugLocation(DILocation::get(context,scope->getLine(),0,described));SmallVector<Value *,5> args;
    for(Argument &arg:entry->args()) {
      auto i=arg.getArgNo();std::string parameter=btf__name_by_offset(types.image.data,btf_params(proto)[i].name_off);
      if(i==index)parameter+="__str";
      arg.setName(parameter);args.push_back(&arg);
      auto *variable=debug.createParameterVariable(described,parameter,i+1,scope->getFile(),scope->getLine(),cast<DIType>(signature[i+1]),true);
      debug.insertDbgValueIntrinsic(&arg,variable,debug.createExpression(),DILocation::get(context,scope->getLine(),0,described),block);
    }
    auto *call=b.CreateCall(body,args);call->setCallingConv(body->getCallingConv());call->setAttributes(body->getAttributes());
    if(body->getReturnType()->isVoidTy())b.CreateRetVoid();else b.CreateRet(call);
    auto inlined=ebpfos::native_set::inlinePacketBody(*call);
    if(!inlined.isSuccess())report_fatal_error(Twine("cannot inline string entry: ")+inlined.getFailureReason());
    // This ABI adds no tail memory. Keep the body's exact effects summary.
    entry->setMemoryEffects(body->getMemoryEffects());appendToCompilerUsed(*module,{entry});
    fragment<<"NATIVE_FUNCTION(\""<<symbol<<".source-string\", "<<symbol<<", "<<registered->second.arguments.back()<<")\n";
    if(argc==8) {
      // This entry has the original physical ABI and complete C type graph.
      // Append its stronger formal instead of re-encoding unrelated types and
      // renumbering descriptor IDs already present in prepared source units.
      unsigned result=proto->type;SmallVector<std::pair<std::string,unsigned>,5> parameters;
      for(unsigned i=0;i<btf_vlen(proto);++i) {
        std::string parameter=btf__name_by_offset(types.image.data,btf_params(proto)[i].name_off);
        if(i==index)parameter+="__str";
        parameters.push_back({parameter,btf_params(proto)[i].type});
      }
      int prototype=btf__add_func_proto(types.image.data,result);
      if(prototype<0)report_fatal_error("cannot append native string prototype");
      for(auto &[parameter,type]:parameters)
        if(btf__add_func_param(types.image.data,parameter.c_str(),type)<0)report_fatal_error("cannot append native string formal");
      int function=btf__add_func(types.image.data,symbol.c_str(),BTF_FUNC_GLOBAL,prototype);
      if(function<0 || btf__add_decl_tag(types.image.data,"bpf_kfunc",function,-1)<0)
        report_fatal_error("cannot append native string function");
    }
    row["status"]="exported";row["native"]=symbol;row["index"]=index;rows.push_back(std::move(row));++count;
  }
  debug.finalize();if(verifyModule(*module,&errs()))return 1;
  std::error_code io;raw_fd_ostream output(argv[5],io);if(io)return 1;WriteBitcodeToFile(*module,output);
  if(argc==8) {
    unsigned bytes=0;auto *data=btf__raw_data(types.image.data,&bytes);
    raw_fd_ostream output(argv[7],io);if(io || !data)return 1;output.write(static_cast<const char *>(data),bytes);
  }
  outs()<<json::Value(json::Object{{"exported",count},{"retained_object_interfaces",retained},{"functions",std::move(rows)}})<<'\n';return 0;
}
