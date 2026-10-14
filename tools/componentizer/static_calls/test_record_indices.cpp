// SPDX-License-Identifier: GPL-2.0-only
#include "pass.cpp"
#include "llvm/IR/NoFolder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
  Analysis analysis(*module,argv[2],false);
  auto *word=Type::getInt64Ty(context),*narrow=Type::getInt32Ty(context);
  auto *signature=FunctionType::get(Type::getVoidTy(context),
    {PointerType::get(context,0),word,narrow,Type::getInt1Ty(context)},false);
  auto *function=Function::Create(signature,GlobalValue::InternalLinkage,"index_controls",*module);
  auto *entry=BasicBlock::Create(context,"entry",function);IRBuilder<NoFolder> builder(entry);
  auto *record=StructType::get(context,{word,word,word,word,word});
  auto *root=function->getArg(0),*wide=function->getArg(1),*small=function->getArg(2);
  unsigned checks=0;
  auto check=[&](const char *name,Value *index,bool expected,Type *shape=nullptr) {
    auto *address=builder.CreateGEP(shape ? shape : record,root,
      {index,builder.getInt32(2)});
    bool accepted=analysis.recordAddressSafe(address);
    if(accepted!=expected){errs()<<name<<" got "<<accepted<<" expected "<<expected<<"\n";return false;}
    ++checks;return true;
  };
  auto *zero=builder.CreateZExt(small,word),*sign=builder.CreateSExt(small,word);
  auto *masked=builder.CreateAnd(wide,builder.getInt64(0xffffffffULL));
  auto *large=builder.CreateAnd(wide,builder.getInt64(0x7fffffffffffffffULL));
  auto *arbitrary=builder.CreateFreeze(UndefValue::get(word));
  auto *poison=builder.CreateFreeze(builder.CreateZExt(PoisonValue::get(narrow),word));
  auto *truncated=builder.CreateZExt(builder.CreateTrunc(arbitrary,narrow),word);
  auto *finite=builder.CreateSelect(function->getArg(3),zero,sign);
  auto *open=builder.CreateSelect(function->getArg(3),zero,wide);
  if(!check("unbounded word",wide,false) || !check("zero extension",zero,true) ||
     !check("sign extension",sign,true) || !check("low word mask",masked,true) ||
     !check("large mask may wrap",large,false) || !check("frozen undef",arbitrary,false) ||
     !check("frozen poison extension",poison,false) || !check("truncated frozen word",truncated,true) ||
     !check("mixed sign select remains unproved",finite,false) || !check("open select",open,false))return 1;
  // A power-of-two stride preserves its member residue modulo the index width.
  auto *power=StructType::get(context,{word,word,word,word});
  if(!check("power stride",wide,true,power))return 1;
  auto *address=builder.CreateGEP(record,root,{zero,builder.getInt32(2)});
  if(!analysis.recordAddressSafe(address,{},8,16) ||
     analysis.recordAddressSafe(address,{},8,INT64_MAX))return 1;
  checks+=2;
  builder.CreateRetVoid();if(verifyFunction(*function,&errs()))return 1;
  outs()<<formatv("{0}\n",json::Value(json::Object{{"controls",checks},{"passed",true},
    {"scope","index arithmetic only; no pointer/allocation authority or execution"}}));
}
