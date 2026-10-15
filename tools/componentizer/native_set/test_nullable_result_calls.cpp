// SPDX-License-Identifier: GPL-2.0-only
// One nullable argument-result ABI family and transactional refusal controls.
#include "nullable_result_calls.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include <fstream>
using namespace llvm;
static Function *sample(Module &module,StringRef label,StringRef name) {
  auto &context=module.getContext();auto *pointer=PointerType::get(context,0);
  auto *word=Type::getInt64Ty(context);auto *integer=Type::getInt32Ty(context);
  auto *type=FunctionType::get(integer,{pointer,integer,pointer},false);
  auto *source=Function::Create(type,GlobalValue::ExternalLinkage,name,module);
  source->setCallingConv(CallingConv::Fast);
  bool reversed=label=="argument-first";
  source->addFnAttr("ebpfos.symbol.results",label=="unknown-symbol"?"N;X0;":
      label=="three-symbols"?"N;A0;A2;":reversed?"A0;N;":"N;A0;");
  DIBuilder debug(module);auto *file=debug.createFile("nullable.c",".");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"control",true,"",0);
  auto *basic=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
  DINodeArray annotations;
  if(label=="annotated-result")annotations=debug.getOrCreateArray({MDNode::get(context,
      {MDString::get(context,"btf_type_tag"),MDString::get(context,"contract")})});
  auto *description=debug.createPointerType(basic,label=="wrong-pointer-width"?32:64,0,
      label=="pointer-address-space"?std::optional<unsigned>(1):std::nullopt,"",annotations);
  SmallVector<Metadata *,5> signature{label=="scalar-source-result"?static_cast<Metadata *>(basic):description,
      description,basic,description};
  if(label=="erased-formals")signature.push_back(description);
  auto *logical=debug.createSubroutineType(debug.getOrCreateTypeArray(signature));
  if(label!="missing-prototype")source->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{logical}));
  auto *scope=debug.createFunction(unit,name,name,file,1,logical,1,DINode::FlagZero,DISubprogram::SPFlagZero);
  source->setSubprogram(scope);debug.finalize();
  auto *owner=Function::Create(FunctionType::get(pointer,{pointer,integer,pointer},false),
      GlobalValue::ExternalLinkage,(name+"_view").str(),module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));
  SmallVector<Value *,3> args{owner->getArg(0),owner->getArg(1),owner->getArg(2)};
  SmallVector<OperandBundleDef,1> bundles;
  if(label=="operand-bundle")bundles.emplace_back("deopt",ArrayRef<Value *>({owner->getArg(0)}));
  auto *call=builder.CreateCall(source,args,bundles);
  call->setCallingConv(label=="call-convention"?CallingConv::C:CallingConv::Fast);
  call->setMetadata("test.call",MDNode::get(context,MDString::get(context,"preserved")));
  auto *condition=builder.CreateICmp(label=="wrong-predicate"?ICmpInst::ICMP_NE:ICmpInst::ICMP_EQ,
      call,builder.getInt32(label=="wrong-selector"?0:1));
  auto *null=ConstantPointerNull::get(pointer);Value *actual=owner->getArg(label=="wrong-argument"?2:0);
  Value *view=builder.CreateSelect(condition,reversed?null:actual,reversed?actual:null);
  if(label=="scalar-escape")builder.CreateStore(call,owner->getArg(2));
  if(label=="condition-escape")builder.CreateStore(condition,owner->getArg(2));
  builder.CreateRet(view);
  if(label=="definition") {
    IRBuilder<> body(BasicBlock::Create(context,"entry",source));body.CreateRet(body.getInt32(0));
    source->setSubprogram(nullptr);
  }
  if(label=="address-taken")new GlobalVariable(module,pointer,false,
      GlobalValue::ExternalLinkage,source,"stored");
  if(label=="byval")source->addParamAttr(0,Attribute::getWithByValType(context,word));
  if(label=="call-byval")call->addParamAttr(0,Attribute::getWithByValType(context,word));
  return source;
}
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  SmallVector<StringRef,24> labels={"null-first","argument-first","erased-formals",
      "unknown-symbol","three-symbols","missing-prototype","scalar-source-result",
      "wrong-pointer-width","pointer-address-space","annotated-result","definition",
      "address-taken","byval","call-byval","operand-bundle","call-convention",
      "wrong-predicate","wrong-selector","wrong-argument","scalar-escape","condition-escape"};
  std::ofstream csv(std::string(argv[1])+"/controls.csv");csv<<"control,restored,verdict\n";
  for(StringRef label:labels) {
    LLVMContext context;Module module("nullable-result-control",context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    module.setTargetTriple("x86_64-unknown-linux-gnu");
    module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    auto *source=sample(module,label,"operation");
    if(verifyModule(module,&errs()))return 3;
    std::string before;raw_string_ostream beforeIR(before);module.print(beforeIR,nullptr);
    bool restored=bool(ebpfos::native_set::restoreNullableArgumentResult(*source));
    bool expected=label=="null-first" || label=="argument-first" || label=="erased-formals";
    if(restored!=expected || verifyModule(module,&errs()))return 4;
    if(!restored) {std::string after;raw_string_ostream out(after);module.print(out,nullptr);if(before!=after)return 5;}
    else {
      auto *operation=module.getFunction("operation");
      operation->setCallingConv(CallingConv::C);
      for(User *user:operation->users())cast<CallInst>(user)->setCallingConv(CallingConv::C);
      if(ebpfos::native_set::restoreNullableArgumentResult(*operation))return 6;
    }
    csv<<label.str()<<','<<restored<<",PASS\n";
  }
  LLVMContext context;Module family("nullable-result-family",context);
  family.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  family.setTargetTriple("x86_64-unknown-linux-gnu");
  family.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  for(auto item:{std::pair<StringRef,StringRef>{"null-first","nullable_native_nullfirst"},
                {"argument-first","nullable_native_argfirst"}}) {
    auto *source=sample(family,item.first,item.second);
    auto *restored=ebpfos::native_set::restoreNullableArgumentResult(*source);if(!restored)return 7;
    restored->setCallingConv(CallingConv::C);
    for(User *user:restored->users())cast<CallInst>(user)->setCallingConv(CallingConv::C);
  }
  if(verifyModule(family,&errs()))return 8;
  std::error_code error;raw_fd_ostream output(std::string(argv[1])+"/family.bc",error);
  if(error)return 9;WriteBitcodeToFile(family,output);
  outs()<<"nullable_result_controls="<<labels.size()<<" PASS\n";
}
