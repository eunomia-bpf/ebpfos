// SPDX-License-Identifier: GPL-2.0-only
#include "rematerialize.h"
#include <llvm/AsmParser/Parser.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/SourceMgr.h>
#include <string>
using namespace llvm;
static std::string source=R"(
define i64 @f(i64 %x, i64 %n, i1 %c) {
entry:
 %hi = lshr i64 %x, 32
 %lo = and i64 %x, 4294967295
 %q = udiv i64 %n, %hi
 br i1 %c, label %next, label %other
next:
 %p = mul i64 %x, %q
 %a = add i64 %hi, %lo
 %r = add i64 %a, %p
 ret i64 %r
other:
 ret i64 %q
}
)";
static std::string replace(std::string s,const std::string &a,const std::string &b){auto p=s.find(a);assert(p!=std::string::npos);s.replace(p,a.size(),b);return s;}
int main(){
 struct Test {const char *name;std::string ir;unsigned copies;};
 Test tests[]={
 {"paired_words",source,2},
 {"extra_high_use",replace(source,"%r = add i64 %a, %p","%b = add i64 %a, %hi\n %r = add i64 %b, %p"),3},
 {"phi_edges",source,2},
 {"wrong_shift",replace(source,"%x, 32","%x, 31"),0},
 {"wrong_mask",replace(source,"4294967295","65535"),0},
 {"no_division",replace(source,"udiv i64","add i64"),0},
 {"not_divisor",replace(source,"udiv i64 %n, %hi","udiv i64 %hi, %n"),0},
 {"no_full_word_multiply",replace(source,"mul i64 %x, %q","add i64 %x, %q"),0},
 {"no_cross_block_low",replace(source,"%hi, %lo","%hi, %q"),0},
 {"no_cross_block_high",replace(source,"%hi, %lo","%q, %lo"),0},
 {"different_input",replace(source,"and i64 %x","and i64 %n"),0},
 };
 // A PHI use must be recomputed on its incoming edge, never in the PHI list.
 tests[2].ir=R"(
 define i64 @f(i64 %x, i64 %n, i1 %c) {
 entry:
  %hi = lshr i64 %x, 32
  %lo = and i64 %x, 4294967295
  %q = udiv i64 %n, %hi
  br i1 %c, label %left, label %right
 left:
  br label %join
 right:
  br label %join
 join:
  %a = phi i64 [ %hi, %left ], [ %lo, %right ]
  %p = mul i64 %x, %q
  %r = add i64 %a, %p
  ret i64 %r
 }
 )";
 outs()<<"case,expected_copies,actual_copies,verified\n";
 for(auto &t:tests){LLVMContext c;SMDiagnostic e;auto m=parseAssemblyString(t.ir,e,c);if(!m){e.print("control",errs());return 2;}auto &f=*m->getFunction("f");unsigned n=divisor_words::run(f);bool valid=!verifyModule(*m,&errs());outs()<<t.name<<','<<t.copies<<','<<n<<','<<valid<<'\n';if(n!=t.copies||!valid)return 3;}
}
