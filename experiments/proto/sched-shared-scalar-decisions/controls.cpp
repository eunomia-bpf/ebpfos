// SPDX-License-Identifier: GPL-2.0-only
#include "decisions.h"
#include <llvm/AsmParser/Parser.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/SourceMgr.h>
#include <cstdio>
using namespace llvm;
int main(){
 const char *header="declare void @effect()\ndefine i64 @fixture(i64 %a,i64 %b,ptr %p){\nentry:\n %c=icmp ult i64 %a,%b\n";
 struct Case{const char *name,*body;unsigned expected;};
 Case cases[]={
  {"same-condition"," %x=select i1 %c,i64 %a,i64 %b\n %y=select i1 %c,i64 3,i64 7\n %z=xor i64 %x,%y\n ret i64 %z\n",1},
  {"different-widths"," %x=select i1 %c,i64 %a,i64 %b\n %y=select i1 %c,i32 3,i32 7\n %w=zext i32 %y to i64\n %z=xor i64 %x,%w\n ret i64 %z\n",1},
  {"poison-condition"," %x=select i1 poison,i64 %a,i64 %b\n %y=select i1 poison,i64 3,i64 7\n %z=xor i64 %x,%y\n ret i64 %z\n",0},
  {"extra-users"," %x=select i1 %c,i64 %a,i64 %b\n %y=select i1 %c,i64 3,i64 7\n %w=add i64 %x,%a\n %z=xor i64 %w,%y\n ret i64 %z\n",1},
  {"different-condition"," %d=icmp eq i64 %a,%b\n %x=select i1 %c,i64 %a,i64 %b\n %y=select i1 %d,i64 3,i64 7\n %z=xor i64 %x,%y\n ret i64 %z\n",0},
  {"dependent-input"," %x=select i1 %c,i64 %a,i64 %b\n %v=add i64 %x,1\n %y=select i1 %c,i64 %v,i64 7\n %z=xor i64 %x,%y\n ret i64 %z\n",0},
  {"direct-selected-input"," %x=select i1 %c,i64 %a,i64 %b\n %y=select i1 %c,i64 %x,i64 7\n %z=xor i64 %x,%y\n ret i64 %z\n",0},
  {"intervening-call"," %x=select i1 %c,i64 %a,i64 %b\n call void @effect()\n %y=select i1 %c,i64 3,i64 7\n %z=xor i64 %x,%y\n ret i64 %z\n",0},
  {"intervening-load"," %x=select i1 %c,i64 %a,i64 %b\n %r=load volatile i64,ptr %p\n %y=select i1 %c,i64 3,i64 7\n %z=xor i64 %x,%y\n ret i64 %z\n",0},
  {"pointer-result"," %x=select i1 %c,ptr %p,ptr null\n %y=select i1 %c,ptr null,ptr %p\n ret i64 %a\n",0},
  {"wide-result"," %x=select i1 %c,i128 3,i128 9\n %y=select i1 %c,i128 2,i128 8\n ret i64 %a\n",0},
  {"separate-blocks"," %x=select i1 %c,i64 %a,i64 %b\n br label %tail\ntail:\n %y=select i1 %c,i64 3,i64 7\n %z=xor i64 %x,%y\n ret i64 %z\n",0}
 };
 unsigned failures=0;puts("case,expected,shared,verified,branches_frozen");
 for(auto &test:cases){LLVMContext c;SMDiagnostic e;auto m=parseAssemblyString(std::string(header)+test.body+"}\n",e,c);if(!m)return 2;auto *f=m->getFunction("fixture");unsigned count=scalar_decisions::run(*f);bool verified=!verifyModule(*m,&errs()),frozen=true;
  for(auto &block:*f)if(auto *b=dyn_cast<BranchInst>(block.getTerminator()))if(b->isConditional())frozen&=isa<FreezeInst>(b->getCondition());
  printf("%s,%u,%u,%u,%u\n",test.name,test.expected,count,verified,frozen);failures+=count!=test.expected||!verified||!frozen;
 }return failures?1:0;
}
