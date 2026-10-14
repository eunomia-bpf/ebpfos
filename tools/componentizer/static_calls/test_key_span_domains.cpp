// SPDX-License-Identifier: GPL-2.0-only
#include "pass.cpp"
#include "llvm/IRReader/IRReader.h"
int main(int argc,char**argv) {
 if(argc!=3)return 2;
 LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m)return 2;
 Analysis a(*m,argv[2],false);a.discover();IndirectAnalysis e(a);
 auto *key=m->getNamedGlobal("__SCK__sample");if(!key)return 2;
 auto *f=Function::Create(FunctionType::get(Type::getVoidTy(c),{},false),GlobalValue::ExternalLinkage,"span_control",*m);
 IRBuilder<> b(BasicBlock::Create(c,"entry",f));auto *at8=b.CreateGEP(b.getInt8Ty(),key,b.getInt64(8));auto *at12=b.CreateGEP(b.getInt8Ty(),key,b.getInt64(12));auto *unknown=b.CreateIntToPtr(b.getInt64(1),b.getPtrTy());auto *ret=b.CreateRetVoid();
 bool actuals[]={e.nonBindingSpan(key,8,ret),e.nonBindingSpan(at8,8,ret),e.nonBindingSpan(key,16,ret),e.nonBindingSpan(at12,8,ret),e.nonBindingSpan(unknown,8,ret)};
 bool expected[]={false,true,false,false,false};for(unsigned i=0;i<5;++i){outs()<<"control="<<i<<" actual="<<actuals[i]<<" expected="<<expected[i]<<"\n";if(actuals[i]!=expected[i])return 1;}
 if(e.exactSpanDomains)return 1;
 outs()<<"key-cell / metadata / whole / crossing / unknown spans: 5 controls pass\n";
}
