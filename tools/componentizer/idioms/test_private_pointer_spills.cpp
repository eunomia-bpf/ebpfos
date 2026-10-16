// SPDX-License-Identifier: GPL-2.0-only
#include "private_pointer_spills.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <string>
#include <vector>
using namespace llvm;
struct Case {const char *name,*body;bool expected;const char *declaration="declare !ebpfos.native.entry !0 void @native(ptr) section \".ksyms\"\n";};
int main() {
 std::vector<Case> cases={
 {"direct","%slot = alloca ptr\n store ptr %p, ptr %slot\n call void @native(ptr %slot)\n ret void",true},
 {"record","%frame = alloca {i64,ptr}\n %slot = getelementptr {i64,ptr}, ptr %frame, i64 0, i32 1\n store ptr %p, ptr %slot\n call void @native(ptr %frame)\n ret void",true},
 {"array","%frame = alloca [2 x ptr]\n %slot = getelementptr [2 x ptr], ptr %frame, i64 0, i64 1\n store ptr %p, ptr %slot\n call void @native(ptr %frame)\n ret void",true},
 {"frame_chain","%slot = alloca ptr\n %outer = alloca {i64,ptr}\n %link = getelementptr {i64,ptr}, ptr %outer, i64 0, i32 1\n store ptr %p, ptr %slot\n store ptr %slot, ptr %link\n call void @native(ptr %outer)\n ret void",true},
 {"reload","%slot = alloca ptr\n store ptr %p, ptr %slot\n %q = load ptr, ptr %slot\n call void @native(ptr %q)\n ret void",false},
 {"global_escape","%slot = alloca ptr\n store ptr %p, ptr %slot\n store ptr %slot, ptr @saved\n ret void",false},
 {"numeric_observer","%slot = alloca ptr\n store ptr %p, ptr %slot\n %addr = ptrtoint ptr %slot to i64\n store i64 %addr, ptr @bits\n ret void",false},
 {"integer_slot","%slot = alloca i64\n store ptr %p, ptr %slot\n ret void",false},
 {"partial_slot","%frame = alloca [2 x ptr]\n %slot = getelementptr i8, ptr %frame, i64 1\n store ptr %p, ptr %slot\n ret void",false},
 {"outside_slot","%frame = alloca [2 x ptr]\n %slot = getelementptr [2 x ptr], ptr %frame, i64 0, i64 2\n store ptr %p, ptr %slot\n ret void",false},
 {"multiple_objects","%slot = alloca ptr, i64 2\n store ptr %p, ptr %slot\n ret void",false},
 {"dynamic_object","%slot = alloca ptr, i64 %n\n store ptr %p, ptr %slot\n ret void",false},
 {"atomic","%slot = alloca ptr\n store atomic ptr %p, ptr %slot seq_cst, align 8\n ret void",false},
 {"non_native","%slot = alloca ptr\n store ptr %p, ptr %slot\n call void @native(ptr %slot)\n ret void",false,"declare void @native(ptr)\n"},
 {"unregistered_native","%slot = alloca ptr\n store ptr %p, ptr %slot\n call void @native(ptr %slot)\n ret void",false,"declare void @native(ptr) section \".ksyms\"\n"},
 {"outer_reload","%slot = alloca ptr\n %outer = alloca ptr\n store ptr %p, ptr %slot\n store ptr %slot, ptr %outer\n %q = load ptr, ptr %outer\n call void @native(ptr %q)\n ret void",false},
 {"outer_escape","%slot = alloca ptr\n %outer = alloca ptr\n store ptr %p, ptr %slot\n store ptr %slot, ptr %outer\n store ptr %outer, ptr @saved\n ret void",false},
 {"lifetime","%slot = alloca ptr\n call void @llvm.lifetime.start.p0(i64 8, ptr %slot)\n store ptr %p, ptr %slot\n call void @native(ptr %slot)\n call void @llvm.lifetime.end.p0(i64 8, ptr %slot)\n ret void",true},
 };
 outs()<<"case,expected,actual\n";
 for(auto &x:cases) {
  LLVMContext c;SMDiagnostic e;std::string ir="target datalayout = \"e-p:64:64\"\n@saved = external global ptr\n@bits = external global i64\n"+std::string(x.declaration)+"declare void @llvm.lifetime.start.p0(i64, ptr)\ndeclare void @llvm.lifetime.end.p0(i64, ptr)\ndefine void @test(ptr %p, i64 %n) {\n"+x.body+"\n}\n!0 = !{i32 1}\n";
  auto m=parseAssemblyString(ir,e,c);if(!m){e.print("spill-control",errs());return 2;}
  if(verifyModule(*m,&errs()))return 5;
  StoreInst *spill=nullptr;for(auto &block:*m->getFunction("test"))for(auto &i:block)
   if(auto *s=dyn_cast<StoreInst>(&i);s && s->getValueOperand()==m->getFunction("test")->getArg(0))spill=s;
  if(!spill)return 3;std::string before;raw_string_ostream old(before);m->print(old,nullptr);
  bool actual=ebpfos::privatePointerArgumentSpill(*spill);
  std::string after;raw_string_ostream current(after);m->print(current,nullptr);if(before!=after)return 6;
  outs()<<x.name<<','<<x.expected<<','<<actual<<'\n';if(actual!=x.expected)return 4;
 }
}
