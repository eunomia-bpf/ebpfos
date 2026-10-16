// SPDX-License-Identifier: GPL-2.0-only
#include "reuse.h"
#include <llvm/AsmParser/Parser.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/TargetParser/Host.h>
#include <llvm/Support/TargetSelect.h>
#include <llvm/ExecutionEngine/ExecutionEngine.h>
#include <llvm/ExecutionEngine/MCJIT.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <string>
using namespace llvm;
static std::string source=R"(
define i64 @f(i64 %x, i64 %y, i1 %c) {
entry:
 br i1 %c, label %left, label %right
left:
 %p = mul i64 %x, %y
 br label %join
right:
 %a = add i64 %x, -1
 %q = mul i64 %a, %y
 br label %join
join:
 %r = phi i64 [ %p, %left ], [ %q, %right ]
 ret i64 %r
}
)";
static std::string replace(std::string s,const std::string &a,const std::string &b){auto p=s.find(a);assert(p!=std::string::npos);s.replace(p,a.size(),b);return s;}
static std::unique_ptr<ExecutionEngine> compile(std::unique_ptr<Module> m){
 m->setTargetTriple(sys::getDefaultTargetTriple());std::string error;
 auto *e=EngineBuilder(std::move(m)).setEngineKind(EngineKind::JIT).setErrorStr(&error).create();if(!e){errs()<<error<<'\n';return nullptr;}e->finalizeObject();return std::unique_ptr<ExecutionEngine>(e);
}
int main(){
 InitializeNativeTarget();InitializeNativeTargetAsmPrinter();
 struct Test {const char *name;std::string ir;unsigned count;bool flags=false;bool undef=false;};
 Test tests[]={
 {"sibling_decrement",source,1},
 {"sibling_increment",replace(source,"add i64 %x, -1","add i64 %x, 1"),1},
 {"explicit_subtract",replace(source,"add i64 %x, -1","sub i64 %x, 1"),1},
 {"commuted_multiply",replace(source,"mul i64 %a, %y","mul i64 %y, %a"),1},
 {"flagged_base",replace(source,"%p = mul i64","%p = mul nuw nsw i64"),1,true},
 {"flagged_adjustment",replace(source,"%a = add i64","%a = add nsw i64"),1,true},
 {"same_block",R"(define i64 @f(i64 %x,i64 %y,i1 %c){
 %p = mul i64 %x,%y
 %a = add i64 %x,-1
 %q = mul i64 %a,%y
 %r = xor i64 %p,%q
 ret i64 %r
 })",1},
 {"undef_factor_zero_result",replace(replace(source,"%p = mul i64 %x, %y","%p = mul i64 %x, undef"),"%q = mul i64 %a, %y","%q = mul i64 %a, undef"),1,false,true},
 {"undef_x_zero_factor",replace(replace(source,"%p = mul i64 %x, %y","%p = mul i64 undef, %y"),"%a = add i64 %x, -1","%a = add i64 undef, -1"),1,false,true},
 {"noundef_factor",replace(source,"i64 %y, i1","i64 noundef %y, i1"),1},
 {"wrong_delta",replace(source,"add i64 %x, -1","add i64 %x, -2"),0},
 {"wrong_factor",replace(source,"mul i64 %a, %y","mul i64 %a, %x"),0},
 {"no_base",replace(source,"%p = mul i64","%p = add i64"),0},
 {"different_phi_value",R"(define i64 @f(i64 %x,i64 %y,i1 %c){
 entry:
 br i1 %c,label %left,label %right
 left:
 %z = add i64 %x,%y
 %p = mul i64 %z,%y
 br label %join
 right:
 br label %join
 join:
 %v = phi i64 [ %z,%left ],[ %x,%right ]
 %a = add i64 %v,-1
 %q = mul i64 %a,%y
 ret i64 %q
 })",0},
 };
 outs()<<"case,expected_reuses,actual_reuses,shared_freezes,verified,host_pairs,errors\n";
 for(auto &t:tests){LLVMContext c;SMDiagnostic e;auto m=parseAssemblyString(t.ir,e,c);if(!m){e.print("control",errs());return 2;}auto before=CloneModule(*m);unsigned n=adjacent_products::run(*m->getFunction("f"));bool valid=!verifyModule(*m,&errs());if(n!=t.count||!valid)return 3;unsigned freezes=0;for(auto &i:instructions(*m->getFunction("f")))freezes+=isa<FreezeInst>(i)&&i.getName().starts_with("adjacent.");if(freezes!=(n&&std::string(t.name)!="noundef_factor"?1U:0U))return 7;
  auto original=compile(std::move(before)),rewritten=compile(std::move(m));if(!original||!rewritten)return 4;
  using Fn=unsigned long long(*)(unsigned long long,unsigned long long,bool);
  auto old=reinterpret_cast<Fn>(original->getFunctionAddress("f")),now=reinterpret_cast<Fn>(rewritten->getFunctionAddress("f"));if(!old||!now)return 5;
  unsigned long long state=0x1234badcafe4321ULL;unsigned errors=0;
  for(unsigned j=0;j<100000;++j){state^=state<<13;state^=state>>7;state^=state<<17;auto x=state;state=state*6364136223846793005ULL+1;auto y=state;bool arm=j&1;
   // Flagged base products are defined on the taken left arm only. The right
   // arm deliberately includes wraparound: a speculated product must not
   // inherit the old guarded product's nuw/nsw promises.
   if(t.flags&&arm){x&=65535;y&=65535;x|=1;}
   if(t.flags&&std::string(t.name)=="flagged_adjustment")x&=0x7fffffffffffffffULL;
   if(t.undef){x=1;arm=false;if(std::string(t.name)=="undef_x_zero_factor")y=0;errors+=now(x,y,arm)!=0;}
   else errors+=old(x,y,arm)!=now(x,y,arm);
  }
  outs()<<t.name<<','<<t.count<<','<<n<<','<<freezes<<','<<valid<<",100000,"<<errors<<'\n';if(errors)return 6;
 }
}
