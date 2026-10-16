// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/PatternMatch.h>
#include <llvm/ADT/SmallVector.h>
#include <algorithm>
namespace full_product {
using namespace llvm;
using namespace llvm::PatternMatch;
struct Pair { Value *high,*low; };
// Arithmetic is wrapping. Never transfer overflow/exact/disjoint flags.
inline Pair emit(IRBuilder<> &ir,Value *a,Value *b) {
 a=ir.CreateFreeze(a,"product.a");b=ir.CreateFreeze(b,"product.b");
 auto *mask=ir.getInt64(0xffffffffULL);
 auto *a0=ir.CreateAnd(a,mask),*a1=ir.CreateLShr(a,32);
 auto *b0=ir.CreateAnd(b,mask),*b1=ir.CreateLShr(b,32);
 auto *t=ir.CreateAdd(ir.CreateMul(a1,b0),ir.CreateLShr(ir.CreateMul(a0,b0),32));
 auto *w=ir.CreateAdd(ir.CreateAnd(t,mask),ir.CreateMul(a0,b1));
 auto *high=ir.CreateAdd(ir.CreateMul(a1,b1),ir.CreateAdd(ir.CreateLShr(t,32),ir.CreateLShr(w,32)));
 return {high,ir.CreateMul(a,b)};
}
struct Site {Instruction *low,*high;Value *a,*b;};
inline bool op(Value *v,unsigned code,Value *a,Value *b) {
 auto *i=dyn_cast<BinaryOperator>(v);return i&&i->getOpcode()==code&&((i->getOperand(0)==a&&i->getOperand(1)==b)||(i->isCommutative()&&i->getOperand(0)==b&&i->getOperand(1)==a));
}
// Flatten only a bounded number of wrapping add nodes. Flags can restrict
// definedness; equality is required on every defined input, with no new flags.
inline bool leaves(Value *v,SmallVectorImpl<Value*> &out,unsigned depth=0) {
 if(depth>4||out.size()>8)return false;
 auto *i=dyn_cast<BinaryOperator>(v);
 if(i&&i->getOpcode()==Instruction::Add)return leaves(i->getOperand(0),out,depth+1)&&leaves(i->getOperand(1),out,depth+1);
 out.push_back(v);return true;
}
inline bool sum(Value *v,ArrayRef<Value*> expected) {
 SmallVector<Value*,8> actual;if(!leaves(v,actual)||actual.size()!=expected.size())return false;
 for(auto *e:expected){auto i=std::find(actual.begin(),actual.end(),e);if(i==actual.end())return false;actual.erase(i);}return true;
}
inline bool recognize(Instruction &low,Site &site) {
 if(!low.getType()->isIntegerTy(64))return false;
 Value *middle=nullptr,*p00=nullptr;
 if(!match(&low,m_c_Or(m_Shl(m_Value(middle),m_SpecificInt(32)),m_c_And(m_Value(p00),m_SpecificInt(0xffffffffULL)))))return false;
 Value *a0=nullptr,*b0=nullptr,*a=nullptr,*b=nullptr;
 if(!match(p00,m_c_Mul(m_Value(a0),m_Value(b0)))||!match(a0,m_c_And(m_Value(a),m_SpecificInt(0xffffffffULL)))||!match(b0,m_c_And(m_Value(b),m_SpecificInt(0xffffffffULL))))return false;
 SmallVector<Value*,8> terms;if(!leaves(middle,terms)||terms.size()!=3)return false;
 Value *p01=nullptr,*p10=nullptr,*a1=nullptr,*b1=nullptr,*p00upper=nullptr;
 for(auto *v:terms){Value *p=nullptr;
  if(match(v,m_LShr(m_Specific(p00),m_SpecificInt(32))))p00upper=v;
  else if(match(v,m_c_And(m_Value(p),m_SpecificInt(0xffffffffULL)))) {
   Value *upper=nullptr;
   if(match(p,m_c_Mul(m_Specific(a0),m_Value(upper)))&&match(upper,m_LShr(m_Specific(b),m_SpecificInt(32)))){p01=p;b1=upper;}
   else if(match(p,m_c_Mul(m_Specific(b0),m_Value(upper)))&&match(upper,m_LShr(m_Specific(a),m_SpecificInt(32)))){p10=p;a1=upper;}
   else return false;
  } else return false;
 }
 if(!p00upper||!p01||!p10||!a1||!b1)return false;
 // Find the complete high expression. Do not infer it from the low word.
 for(auto &i:*low.getParent()) {
  if(i.getOpcode()!=Instruction::Add||!i.getType()->isIntegerTy(64))continue;
  SmallVector<Value*,8> high;if(!leaves(&i,high)||high.size()!=4)continue;
  bool hh=false,lh=false,hl=false,carry=false;
  for(auto *v:high){
   if(op(v,Instruction::Mul,a1,b1))hh=true;
   else if(match(v,m_LShr(m_Specific(p01),m_SpecificInt(32))))lh=true;
   else if(match(v,m_LShr(m_Specific(p10),m_SpecificInt(32))))hl=true;
   else if(match(v,m_LShr(m_Specific(middle),m_SpecificInt(32))))carry=true;
  }
  if(hh&&lh&&hl&&carry){site={&low,&i,a,b};return true;}
 }
 return false;
}
inline void rewrite(const Site &s) {
 IRBuilder<> ir(s.low->comesBefore(s.high)?s.low:s.high);ir.SetCurrentDebugLocation(s.low->getDebugLoc());auto p=emit(ir,s.a,s.b);
 s.low->replaceAllUsesWith(p.low);s.high->replaceAllUsesWith(p.high);
}
}
