// SPDX-License-Identifier: GPL-2.0-only
#include "checked_pointer_reads.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdio>
#include <cstdlib>
using namespace llvm;
static unsigned cases=0;
static void check(StringRef tail,bool expected) {
 LLVMContext context;SMDiagnostic error;
 std::string text="declare void @opaque(ptr)\n@escape = global ptr null\n"
     "define i64 @read(ptr %p) {\n"
     "%value = load volatile i64, ptr %p, align 8\n"
     "%bits = ptrtoint ptr %p to i64\n"+tail.str()+"\n}\n";
 auto module=parseAssemblyString(text,error,context);
 if(!module || verifyModule(*module,&errs())){error.print("numeric-read",errs());std::exit(1);}
 auto &function=*module->getFunction("read");
 SmallVector<LoadInst *,8> reads;bool numeric=false;
 bool graph=ebpfos::chainReads(*function.getArg(0),function,reads,true,true,&numeric);
 if((graph && numeric)!=expected){errs()<<text;std::exit(2);}
 ++cases;
}
int main() {
 check("%n = trunc i64 %bits to i32\n%r = zext i32 %n to i64\nret i64 %r",true);
 check("%n = ashr i64 %bits, 6\n%r = sub i64 %n, %value\nret i64 %r",true);
 check("%n = icmp ult i64 %bits, %value\n%r = zext i1 %n to i64\nret i64 %r",true);
 check("%n = icmp eq i64 %bits, %value\nbr i1 %n, label %yes, label %no\nyes:\nret i64 1\nno:\nret i64 0",true);
 check("%n = xor i64 %bits, %value\nret i64 %n",true);
 check("%n = and i64 %bits, 4095\nret i64 %n",true);
 check("%n = add i64 %bits, 8\n%q = inttoptr i64 %n to ptr\nstore i64 1, ptr %q\nret i64 %value",false);
 check("store i64 1, ptr %p\nret i64 %bits",false);
 check("%n = atomicrmw add ptr %p, i64 1 seq_cst\nret i64 %bits",false);
 check("call void @opaque(ptr %p)\nret i64 %bits",false);
 check("store ptr %p, ptr @escape\nret i64 %bits",false);
 check("%q = inttoptr i64 %bits to ptr\ncall void @opaque(ptr %q)\nret i64 %value",false);
 std::printf("NUMERIC_READ_OBSERVATIONS cases=%u\n",cases);
}
