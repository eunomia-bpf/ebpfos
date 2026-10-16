// SPDX-License-Identifier: GPL-2.0-only
#include "product.h"
#include <llvm/IR/Module.h>
#include <llvm/IR/Verifier.h>
#include <cstdio>
using namespace llvm;
int main(){LLVMContext c;Module m("controls",c);unsigned failures=0;puts("case,expected,matched");
 for(unsigned mode=0;mode<13;++mode){
  auto *i64=Type::getInt64Ty(c);auto *f=Function::Create(FunctionType::get(i64,{i64,i64},false),GlobalValue::ExternalLinkage,"fixture",m);IRBuilder<> b(BasicBlock::Create(c,"entry",f));auto *a=f->getArg(0),*d=f->getArg(1);
  auto *mask=b.getInt64(mode==5?0xffffff:0xffffffffULL);auto *a0=b.CreateAnd(a,mask),*a1=b.CreateLShr(a,mode==6?31:32),*d0=b.CreateAnd(d,mask),*d1=b.CreateLShr(d,32);
  auto *p00=b.CreateMul(a0,d0),*p01=b.CreateMul(a0,d1),*p10=b.CreateMul(a1,d0),*p11=b.CreateMul(a1,d1);
  auto *carry=b.CreateLShr(p00,32),*l01=b.CreateAnd(p01,mask),*l10=b.CreateAnd(p10,mask);
  auto *middle=mode==1?b.CreateAdd(l10,b.CreateAdd(carry,l01)):b.CreateAdd(b.CreateAdd(l01,l10),carry);
  auto *low=cast<Instruction>(b.CreateOr(b.CreateShl(middle,mode==7?31:32),b.CreateAnd(mode==8?p01:p00,mask)));
  Value *middleHigh=b.CreateLShr(middle,32),*u01=b.CreateLShr(p01,32),*u10=b.CreateLShr(p10,32);
  if(mode==9)middleHigh=b.CreateLShr(middle,31);
  auto *high=mode==1?b.CreateAdd(u01,b.CreateAdd(middleHigh,b.CreateAdd(p11,u10))):b.CreateAdd(b.CreateAdd(b.CreateAdd(p11,u10),u01),middleHigh);
  if(mode==10)cast<Instruction>(p11)->setOperand(0,a0);
  if(mode==11)cast<Instruction>(u01)->setOperand(0,p10);
  if(mode==12)cast<Instruction>(middle)->setOperand(0,carry);
  if(mode==2||mode==3)for(auto &i:*b.GetInsertBlock())if(i.getOpcode()==Instruction::Add||i.getOpcode()==Instruction::Mul){i.setHasNoUnsignedWrap(true);if(mode==3&&i.getOpcode()==Instruction::Add&&&i!=high)i.setHasNoSignedWrap(true);}
  // Multiple arithmetic users must remain valid after rewriting both words.
  Value *result=b.CreateXor(low,high);if(mode==4)result=b.CreateAdd(result,b.CreateAdd(p00,p11));b.CreateRet(result);
  full_product::Site s;bool got=full_product::recognize(*low,s),expected=mode<5;printf("%u,%u,%u\n",mode,expected,got);failures+=got!=expected;
  if(got){full_product::rewrite(s);failures+=verifyModule(m,&errs());}
  f->eraseFromParent();
 }return failures?1:0;}
