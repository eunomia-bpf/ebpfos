// SPDX-License-Identifier: GPL-2.0-only
// Preserve the original native C call while carrying extra integer registers
// in a completely initialized scalar-only argument object.
#include "declarations.h"
#include "debug_scalar_arguments.h"
#include "scalar_packet_layout.h"
#include "inline_packet_body.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
using namespace llvm;

static bool scalar(DIType *source,Type *physical) {
  std::set<DIType *> seen;
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(source)) {
    if(!seen.insert(source).second || !derived->getAnnotations().empty() ||
        (derived->getTag()!=dwarf::DW_TAG_typedef &&
         derived->getTag()!=dwarf::DW_TAG_const_type))return false;
    source=derived->getBaseType();
  }
  if(auto *record=dyn_cast_or_null<DICompositeType>(source)) {
    if(record->getTag()!=dwarf::DW_TAG_enumeration_type ||
        !record->getAnnotations().empty())return false;
    return scalar(record->getBaseType(),physical);
  }
  auto *basic=dyn_cast_or_null<DIBasicType>(source);
  return basic && physical->isIntegerTy() && physical->getIntegerBitWidth()<=64 &&
      (basic->getSizeInBits()==physical->getIntegerBitWidth() ||
       (physical->isIntegerTy(1) && basic->getEncoding()==dwarf::DW_ATE_boolean)) &&
      (basic->getEncoding()==dwarf::DW_ATE_signed || basic->getEncoding()==dwarf::DW_ATE_unsigned ||
       basic->getEncoding()==dwarf::DW_ATE_boolean || basic->getEncoding()==dwarf::DW_ATE_signed_char ||
       basic->getEncoding()==dwarf::DW_ATE_unsigned_char);
}
int main(int argc,char **argv) {
  if(argc!=6)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  auto list=ebpfos::native_set::read(argv[2]);
  SmallVector<std::string,32> requests;
  bool all=StringRef(argv[3])=="--all";
  if(all) {
    // Select the complete declared register-overflow class. Matching ABIs
    // keep their original direct entry; aliases share one physical export.
    for(auto &[native,registration]:list.entries)
      if(auto *body=module->getFunction(native);body && !body->isDeclaration() &&
          body->arg_size()>5)
        requests.push_back(registration.arguments[0]);
  } else {
    std::ifstream input(argv[3]);if(!input)return 1;
    std::string name;while(std::getline(input,name))if(!name.empty())requests.push_back(name);
  }
  std::ofstream fragment(argv[5]);if(!fragment)return 1;
  DIBuilder debug(*module,true);json::Array rows;unsigned exported=0;
  for(auto &name:requests) {
    json::Object row{{"function",name}};std::string reason;
    auto mapping=list.sources.find(name);Function *body=mapping==list.sources.end()?nullptr:module->getFunction(mapping->second);
    auto *scope=body?body->getSubprogram():nullptr;
    auto signature=scope && scope->getType()?scope->getType()->getTypeArray():DITypeRefArray();
    unsigned count=body?body->arg_size():0;
    auto order=body?ebpfos::native_set::scalarPacketOrder(*body):SmallVector<unsigned,16>();
    bool reordered=ebpfos::native_set::scalarPacketReordered(order);
    SmallVector<DILocalVariable *,8> variables(count,nullptr);
    if(!body || body->isDeclaration())reason="missing declared original native body";
    else if(count<=5 || count>16 || body->isVarArg() ||
        (body->getCallingConv()!=CallingConv::C && body->getCallingConv()!=CallingConv::Fast) ||
        body->hasFnAttribute(Attribute::Naked) || signature.size()!=count+1 || !scope->getAnnotations().empty())
      reason="requires complete ordinary C register ABI with 6..16 parameters";
    if(reason.empty() && order.size()!=count)reason="more than four direct pointer arguments";
    if(reason.empty()) {
      for(Instruction &instruction:instructions(body))if(auto *value=dyn_cast<DbgValueInst>(&instruction)) {
        auto *v=value->getVariable();auto *arg=value->getNumVariableLocationOps()==1?
            dyn_cast_or_null<Argument>(value->getValue()):nullptr;
        if(!arg || arg->getParent()!=body || v->getScope()!=scope ||
            v->getArg()!=arg->getArgNo()+1 ||
            (value->getExpression()->getNumElements() &&
             !ebpfos::native_set::booleanDescription(*value,*arg)))continue;
        auto *&old=variables[arg->getArgNo()];
        if(old && (old->getType()!=v->getType() || old->getName()!=v->getName()))reason="ambiguous source parameter";
        old=v;
      }
      for(Argument &arg:body->args()) {
        unsigned i=arg.getArgNo();auto *v=variables[i];
        if(!v || v->getType()!=signature[i+1])reason="missing exact source parameter mapping";
        if(arg.hasByValAttr() || arg.hasStructRetAttr() || arg.hasInAllocaAttr() || arg.hasPreallocatedAttr() ||
            (!arg.getType()->isPointerTy() && !arg.getType()->isIntegerTy()) ||
            (arg.getType()->isIntegerTy() && arg.getType()->getIntegerBitWidth()>64) ||
            (arg.getType()->isPointerTy() && arg.getType()->getPointerAddressSpace()))reason="unsupported physical register";
        auto position=std::find(order.begin(),order.end(),i)-order.begin();
        if(position>=4 && (!scalar(dyn_cast_or_null<DIType>(signature[i+1]),arg.getType()) ||
            (v && (!v->getAnnotations().empty() || v->getName().ends_with("__sz") || v->getName().ends_with("__szk")))))
          reason="tail must contain uncontracted source integer scalars";
        if(reordered && v && (!v->getAnnotations().empty() ||
            v->getName().ends_with("__sz") || v->getName().ends_with("__szk")))
          reason="annotated source parameters cannot be reordered";
        if(reordered)for(auto *t=dyn_cast_or_null<DIType>(signature[i+1]);t;) {
          auto *d=dyn_cast<DIDerivedType>(t);auto *c=dyn_cast<DICompositeType>(t);
          if((d && !d->getAnnotations().empty()) || (c && !c->getAnnotations().empty()))
            reason="annotated source types cannot be reordered";
          if(!d)break;t=d->getBaseType();
        }
      }
      for(auto &contract:list.contracts)if(contract.arguments[0]==mapping->second) {
        unsigned i=0;if(StringRef(contract.arguments[1]).getAsInteger(10,i) || reordered || i>=4)
          reason="tail or non-parameter contract cannot be moved into scalar storage";
      }
      if(!body->getReturnType()->isVoidTy() && !body->getReturnType()->isPointerTy() &&
          !scalar(dyn_cast_or_null<DIType>(signature[0]),body->getReturnType()))reason="unsupported return ABI";
    }
    if(!reason.empty()){row["status"]="refused";row["reason"]=reason;rows.push_back(std::move(row));continue;}
    std::string symbol="__ebpfos_native_packet_"+mapping->second;
    if(module->getNamedValue(symbol))report_fatal_error("native packet export collision");
    unsigned tail=count-4;auto *word=Type::getInt64Ty(context);
    auto *storage=StructType::get(context,SmallVector<Type *,8>(tail,word));
    auto *u64=debug.createBasicType("long unsigned int",64,dwarf::DW_ATE_unsigned);
    SmallVector<Metadata *,8> members;
    for(unsigned i=0;i<tail;++i)members.push_back(debug.createMemberType(scope->getFile(),
        "slot"+std::to_string(i),scope->getFile(),0,64,64,i*64,DINode::FlagZero,u64));
    auto *record=debug.createStructType(scope->getFile(),"__ebpfos_native_scalar_tail_"+std::to_string(tail),
        scope->getFile(),0,tail*64,64,DINode::FlagZero,nullptr,debug.getOrCreateArray(members));
    auto *pointer=debug.createPointerType(record,64);
    SmallVector<Type *,5> parameters;SmallVector<Metadata *,6> types{signature[0]};
    for(unsigned i=0;i<4;++i){parameters.push_back(body->getFunctionType()->getParamType(order[i]));types.push_back(signature[order[i]+1]);}
    parameters.push_back(PointerType::get(context,0));types.push_back(pointer);
    auto *entry=Function::Create(FunctionType::get(body->getReturnType(),parameters,false),
        GlobalValue::ExternalLinkage,symbol,module.get());entry->addFnAttr(Attribute::NoInline);
    entry->setCallingConv(CallingConv::C);
    SmallVector<AttributeSet,5> parameterAttributes;
    for(unsigned i=0;i<4;++i)parameterAttributes.push_back(body->getAttributes().getParamAttrs(order[i]));
    AttrBuilder packetAttributes(context);packetAttributes.addAttribute(Attribute::ReadOnly).addAttribute(Attribute::NoCapture);
    parameterAttributes.push_back(AttributeSet::get(context,packetAttributes));
    entry->setAttributes(AttributeList::get(context,entry->getAttributes().getFnAttrs(),
        body->getAttributes().getRetAttrs(),parameterAttributes));
    auto *entryScope=debug.createFunction(scope->getScope(),symbol,symbol,scope->getFile(),scope->getLine(),
        debug.createSubroutineType(debug.getOrCreateTypeArray(types)),scope->getLine(),scope->getFlags(),
        DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized);
    entryScope->replaceUnit(scope->getUnit());entry->setSubprogram(entryScope);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",entry));
    builder.SetCurrentDebugLocation(DILocation::get(context,scope->getLine(),0,entryScope));
    SmallVector<Value *,16> arguments(count,nullptr);
    for(unsigned i=0;i<4;++i)arguments[order[i]]=entry->getArg(i);
    for(unsigned i=0;i<tail;++i) {
      auto *loaded=builder.CreateLoad(word,builder.CreateStructGEP(storage,entry->getArg(4),i));
      arguments[order[i+4]]=builder.CreateTruncOrBitCast(loaded,body->getArg(order[i+4])->getType());
    }
    auto *call=builder.CreateCall(body,arguments);call->setCallingConv(body->getCallingConv());call->setAttributes(body->getAttributes());
    if(body->getReturnType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(call);
    SmallVector<Metadata *,5> retained;
    for(unsigned i=0;i<5;++i) {
      entry->getArg(i)->setName(i<4?variables[order[i]]->getName():"tail");
      // LLVM's symbol table can rename an argument that shares a basic-block
      // name. BTF parameter identity comes from the source variable instead.
      auto *v=DILocalVariable::get(context,entryScope,i<4?variables[order[i]]->getName():"tail",scope->getFile(),scope->getLine(),
          cast<DIType>(types[i+1]),i+1,DINode::FlagArtificial,i<4?variables[order[i]]->getAlignInBits():64,
          i<4?variables[order[i]]->getAnnotations():nullptr);
      debug.insertDbgValueIntrinsic(entry->getArg(i),v,debug.createExpression(),DILocation::get(context,scope->getLine(),0,entryScope),entry->getEntryBlock().getTerminator());
      retained.push_back(v);
    }
    entryScope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    auto inlined=ebpfos::native_set::inlinePacketBody(*call);
    if(!inlined.isSuccess()) {
      entry->eraseFromParent();row["status"]="refused";
      row["reason"]=(Twine("actual native body cannot inline: ")+inlined.getFailureReason()).str();
      rows.push_back(std::move(row));continue;
    }
    appendToCompilerUsed(*module,{entry});
    fragment<<"NATIVE_FUNCTION("<<name<<", "<<symbol<<", "<<list.entries.at(mapping->second).arguments.back()<<")\n";
    for(auto contract:list.contracts)if(contract.arguments[0]==mapping->second) {
      fragment<<contract.macro<<'('<<symbol;
      for(unsigned i=1;i<contract.arguments.size();++i)fragment<<", "<<(i>=2?"\"":"")<<contract.arguments[i]<<(i>=2?"\"":"");
      fragment<<")\n";
    }
    row["status"]="exported";row["native_body"]=mapping->second;row["native_symbol"]=symbol;row["tail_words"]=tail;json::Array permutation;for(auto index:order)permutation.push_back(index);row["argument_order"]=std::move(permutation);
    rows.push_back(std::move(row));++exported;
  }
  debug.finalize();if(verifyModule(*module,&errs()))return 1;
  // A fully refused input needs no duplicate of the original native IR.
  if(exported) {
    std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 1;WriteBitcodeToFile(*module,output);
  }
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"exported",exported},{"entries",std::move(rows)}}));
}
