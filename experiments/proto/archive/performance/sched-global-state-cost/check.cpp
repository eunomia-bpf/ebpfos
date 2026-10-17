// SPDX-License-Identifier: GPL-2.0-only
#define main prototype_main
#include "shape.cpp"
#undef main
int main(int argc,char **argv){
 if(argc!=2)return 2;unsigned total=0;auto need=[&](bool ok,const char *name){outs()<<name<<','<<ok<<'\n';if(!ok)exit(3);total++;};outs()<<"control,passed\n";
 for(unsigned kind=0;kind<5;kind++){
  LLVMContext c;Module m("division",c);auto *ty=IntegerType::get(c,kind==2?64:32);auto *f=Function::Create(FunctionType::get(ty,{ty,ty},false),GlobalValue::ExternalLinkage,"test",m);IRBuilder<> b(BasicBlock::Create(c,"entry",f));Value *den=f->getArg(1);if(kind==1)den=ConstantInt::get(ty,3);Value *d=kind==3?b.CreateSDiv(f->getArg(0),den):b.CreateUDiv(f->getArg(0),den);if(kind==4)cast<BinaryOperator>(d)->setIsExact(true);b.CreateRet(d);unsigned n=fastDivide(*f);need(n==((kind==0||kind==4)?1U:0U)&&!verifyModule(m,&errs()),("valid_division_shape_"+std::to_string(kind)).c_str());
  if(n){auto *phi=cast<PHINode>(cast<ReturnInst>(f->back().getTerminator())->getReturnValue());auto *op=cast<BinaryOperator>(d);need(phi->getIncomingValue(0)==f->getArg(0)&&phi->getIncomingValue(1)==d&&op->isExact()==(kind==4)&&op->getParent()==phi->getIncomingBlock(1),kind==4?"exact_division_preserved":"old_division_only_on_other_arm");}
 }
 for(unsigned kind=0;kind<3;kind++){
  LLVMContext c;Module m("checks",c);auto *ptr=PointerType::get(c,0);auto *f=Function::Create(FunctionType::get(Type::getInt1Ty(c),{ptr,ptr},false),GlobalValue::ExternalLinkage,"test",m);IRBuilder<> b(BasicBlock::Create(c,"entry",f));auto *a=b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(ptr));Value *v=a;if(kind!=1){auto *other=b.CreateICmpNE(f->getArg(kind==2?1:0),ConstantPointerNull::get(ptr));v=b.CreateAnd(a,other);}b.CreateRet(v);need(repeatedPointerCheck(*f)==(kind==0),("pointer_check_shape_"+std::to_string(kind)).c_str());
 }
 LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 4;need(repeatedPointerCheck(*m->getFunction("effective_cpu_util")),"measured_cpu_util_candidate");need(!repeatedPointerCheck(*m->getFunction("idle_cpu")),"single_check_control_not_selected");outs()<<"total,"<<total<<'\n';return 0;
}
