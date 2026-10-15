// SPDX-License-Identifier: GPL-2.0-only
#include "numeric_address_uses.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdlib>
using namespace llvm;
static unsigned cases;
static void check(StringRef declaration,StringRef body,bool expected) {
 LLVMContext context;SMDiagnostic error;
 auto module=parseAssemblyString((declaration+"\ndefine i64 @root(i64 %bits) {\n"+body+
     "\n}\n!0 = !{!\"native\", !\"native\", i32 123, i32 456}\n"
     "!1 = !{!\"other\", !\"other\", i32 321, i32 654}\n").str(),error,context);
 if(!module || verifyModule(*module,&errs())){error.print("native-scalar",errs());std::exit(1);}
 std::string before,after;raw_string_ostream first(before);module->print(first,nullptr);first.flush();
 bool actual=ebpfos::numericAddressUses(*module->getFunction("root")->getArg(0));
 raw_string_ostream second(after);module->print(second,nullptr);second.flush();
 if(actual!=expected || before!=after){errs()<<"case "<<cases<<" expected="<<expected<<" got="<<actual<<"\n"<<before;std::exit(2);}
 ++cases;
}
int main() {
 StringRef native="declare !ebpfos.native.entry !0 void @native(i64) section \".ksyms\"";
 StringRef call="call void @native(i64 %bits), !ebpfos.native.entry !0\nret i64 0";
 check(native,call,true);
 check(native,"call void @native(i64 %bits)\nret i64 0",false);
 check(native,"call void @native(i64 %bits), !ebpfos.native.entry !1\nret i64 0",false);
 check("declare void @native(i64) section \".ksyms\"",call,false);
 check("declare !ebpfos.native.entry !0 void @native(i64)",call,false);
 check("declare void @native(i64)","call void @native(i64 %bits)\nret i64 0",false);
 check("declare void @native(i64 \"ebpfos.numeric.graph\"=\"numeric\")",
       "call void @native(i64 %bits)\nret i64 0",true);
 check("declare !ebpfos.native.entry !0 i64 @native(i64) section \".ksyms\"",
       "%r = call i64 @native(i64 %bits), !ebpfos.native.entry !0\n%n = xor i64 %r, 17\nret i64 %n",true);
 check("declare !ebpfos.native.entry !0 i64 @native(i64) section \".ksyms\"",
       "%r = call i64 @native(i64 %bits), !ebpfos.native.entry !0\n%p = inttoptr i64 %r to ptr\nstore i64 1, ptr %p\nret i64 0",false);
 check("declare !ebpfos.native.entry !0 ptr @native(i64) section \".ksyms\"",
       "%p = call ptr @native(i64 %bits), !ebpfos.native.entry !0\nret i64 0",false);
 check("declare !ebpfos.native.entry !0 void @native(i64, ...) section \".ksyms\"",
       "call void (i64, ...) @native(i64 %bits), !ebpfos.native.entry !0\nret i64 0",false);
 check(native,"call void @native(i64 %bits) [\"tag\"(i64 1)], !ebpfos.native.entry !0\nret i64 0",false);
 check("declare !ebpfos.native.entry !0 i64 @native(i64) section \".ksyms\"",
       "%r = musttail call i64 @native(i64 %bits), !ebpfos.native.entry !0\nret i64 %r",false);
 check(native,"call fastcc void @native(i64 %bits), !ebpfos.native.entry !0\nret i64 0",false);
 check("define internal void @native(i64 %n) !ebpfos.native.entry !0 {\n%p = inttoptr i64 %n to ptr\nstore i64 1, ptr %p\nret void\n}",call,false);
 check("declare !ebpfos.native.entry !0 void @native(i128) section \".ksyms\"",
       "%n = zext i64 %bits to i128\ncall void @native(i128 %n), !ebpfos.native.entry !0\nret i64 0",false);
 outs()<<"NATIVE_SCALAR_OBSERVATIONS cases="<<cases<<" read_only_analysis=1\n";
}
