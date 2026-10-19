// SPDX-License-Identifier: GPL-2.0-only
#include "numeric_address_uses.h"
#include "address_value_arguments.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdlib>
using namespace llvm;
static unsigned cases;
static void check(StringRef declaration,StringRef body,bool expected) {
 LLVMContext context;SMDiagnostic error;
 auto module=parseAssemblyString((declaration+"\ndefine i64 @root(i64 %bits) {\n"+body+
     "\n}\n!0 = !{!\"native\", !\"native\", i32 123, i32 456}\n"
     "!1 = !{!\"other\", !\"other\", i32 321, i32 654}\n"
     "!2 = !{!\"source_alias\", !\"native\", i32 123, i32 456}\n"
     "!3 = !{!\"source_alias\", !\"native\", i32 124, i32 456}\n"
     "!4 = !{!\"source_alias\", !\"native\", i32 123, i32 457}\n"
     "!5 = !{!\"source_alias\", !\"other\", i32 123, i32 456}\n"
     "!6 = !{!\"source_alias\", !\"native\", i32 123}\n"
     "!7 = !{!\"\", !\"native\", i32 123, i32 456}\n"
     "!8 = !{!\"source_alias\", !\"native\", i64 123, i32 456}\n"
     "!9 = !{!\"source_alias\", !\"native\", i32 0, i32 456}\n").str(),error,context);
 if(!module || verifyModule(*module,&errs())){error.print("native-scalar",errs());std::exit(1);}
 std::string before,after;raw_string_ostream first(before);module->print(first,nullptr);first.flush();
 bool actual=ebpfos::numericAddressUses(*module->getFunction("root")->getArg(0));
 raw_string_ostream second(after);module->print(second,nullptr);second.flush();
 if(actual!=expected || before!=after){errs()<<"case "<<cases<<" expected="<<expected<<" got="<<actual<<"\n"<<before;std::exit(2);}
 ++cases;
}
static void family(StringRef directory) {
 LLVMContext context;SMDiagnostic error;
 auto module=parseAssemblyString(R"(
target triple = "bpf"
target datalayout = "e-p:64:64-i64:64-n32:64"
declare !ebpfos.native.entry !9 i64 @observe_native(i64, i64) section ".ksyms"
define internal i64 @capture(ptr %address, i64 %salt) noinline !dbg !4 {
 %bits = ptrtoint ptr %address to i64, !dbg !7
 %result = call i64 @observe_native(i64 %bits, i64 %salt), !dbg !7, !ebpfos.native.entry !10
 ret i64 %result, !dbg !7
}
define i64 @family(i64 %bits, i64 %salt) {
 %address = inttoptr i64 %bits to ptr
 %result = call i64 @capture(ptr %address, i64 %salt)
 ret i64 %result
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!8}
!0 = distinct !DICompileUnit(language: DW_LANG_C, file: !1, producer: "numeric boundary family", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "numeric-family.c", directory: "/")
!2 = !DIBasicType(name: "word", size: 64, encoding: DW_ATE_unsigned)
!3 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !2, size: 64)
!4 = distinct !DISubprogram(name: "capture", scope: !1, file: !1, line: 1, type: !5, spFlags: DISPFlagDefinition | DISPFlagLocalToUnit, unit: !0)
!5 = !DISubroutineType(types: !6)
!6 = !{!2, !3, !2}
!7 = !DILocation(line: 1, column: 1, scope: !4)
!8 = !{i32 2, !"Debug Info Version", i32 3}
!9 = !{!"observe_native", !"observe_native", i32 123, i32 456}
!10 = !{!"source_alias", !"observe_native", i32 123, i32 456}
)",error,context);
 if(!module){error.print("numeric-family",errs());std::exit(3);}
 auto write=[&](StringRef name) {
  std::error_code ec;raw_fd_ostream stream((directory+"/"+name+".bc").str(),ec);
  if(ec || verifyModule(*module,&errs()))std::exit(4);
  WriteBitcodeToFile(*module,stream);
 };
 write("before");
 if(ebpfos::lowerAddressValueArguments(*module)!=1)std::exit(5);
 if(ebpfos::lowerAddressValueArguments(*module))std::exit(6);
 write("after");
}
int main(int argc,char **argv) {
 StringRef native="declare !ebpfos.native.entry !0 void @native(i64) section \".ksyms\"";
 StringRef call="call void @native(i64 %bits), !ebpfos.native.entry !0\nret i64 0";
 check(native,call,true);
 check(native,"call void @native(i64 %bits), !ebpfos.native.entry !2\nret i64 0",true);
 check("declare !ebpfos.native.entry !2 void @native(i64) section \".ksyms\"",call,true);
 for(unsigned index=3;index<=9;++index)
  check(native,("call void @native(i64 %bits), !ebpfos.native.entry !"+
      std::to_string(index)+"\nret i64 0"),false);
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
 if(argc==2)family(argv[1]);
}
