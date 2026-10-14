// SPDX-License-Identifier: GPL-2.0-only
#include "readonly_argument_contracts.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdio>
#include <cstdlib>
using namespace llvm;
static const char *metadata=R"IR(
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!13}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "test", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "reads.c", directory: "/")
!2 = !DISubroutineType(types: !3)
!3 = !{!5, !6}
!4 = distinct !DISubprogram(name: "test", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0, retainedNodes: !10)
!5 = !DIBasicType(name: "word", size: 64, encoding: DW_ATE_unsigned)
!6 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !7, size: 64)
!7 = !DICompositeType(tag: DW_TAG_structure_type, name: "record", file: !1, size: 64, elements: !8)
!8 = !{!9}
!9 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !7, file: !1, baseType: !5, size: 64)
!10 = !{!11}
!11 = !DILocalVariable(name: "p", arg: 1, scope: !4, file: !1, line: 1, type: !6)
!12 = !DILocation(line: 1, scope: !4)
!13 = !{i32 2, !"Debug Info Version", i32 3}
)IR";
static unsigned cases=0;
static void check(StringRef body,bool expected,StringRef annotation="") {
 LLVMContext context;SMDiagnostic error;
 std::string text="declare void @llvm.dbg.value(metadata, metadata, metadata)\n"
     "declare i64 @opaque(ptr)\n@escape = global ptr null\n"
     "define i64 @test(ptr %p) !dbg !4 {\n"
     "call void @llvm.dbg.value(metadata ptr %p, metadata !11, metadata !DIExpression()), !dbg !12\n"+
     body.str()+"\n}\n"+metadata;
 if(!annotation.empty()) {
  auto pos=text.find("baseType: !7, size: 64)");
  text.replace(pos,std::string("baseType: !7, size: 64)").size(),"baseType: !7, size: 64, annotations: !14)");
  text+="\n!14 = !{!15}\n!15 = !{!\"btf_type_tag\", !\""+annotation.str()+"\"}\n";
 }
 auto module=parseAssemblyString(text,error,context);
 if(!module){error.print("readonly-test",errs());std::exit(1);}
 auto &function=*module->getFunction("test");
 std::string before,after;
 for(Instruction &i:instructions(function))if(!isa<DbgInfoIntrinsic>(i)){raw_string_ostream out(before);i.print(out);out<<'\n';}
 unsigned actual=ebpfos::readonly_arguments::memoryPointeeABI(function,
     [](unsigned,DIType *){return true;},true);
 for(Instruction &i:instructions(function))if(!isa<DbgInfoIntrinsic>(i)){raw_string_ostream out(after);i.print(out);out<<'\n';}
 if(bool(actual)!=expected || verifyModule(*module,&errs()))std::exit(2);
 // Source locations may be rebased; executable operands and opcodes remain.
 auto removeLocations=[](std::string s){size_t p=0;while((p=s.find(", !dbg !",p))!=std::string::npos){auto e=s.find('\n',p);s.erase(p,e-p);}return s;};
 if(removeLocations(before)!=removeLocations(after))std::exit(3);
 if(actual) {
  bool tag=false;
  for(DINode *node:function.getSubprogram()->getRetainedNodes())if(auto *var=dyn_cast<DILocalVariable>(node);var && var->getArg()==1)
   if(auto *annotations=var->getAnnotations().get())for(const MDOperand &operand:annotations->operands())
    if(auto *entry=dyn_cast<MDNode>(operand.get());entry && entry->getNumOperands()==2)
     if(auto *value=dyn_cast<MDString>(entry->getOperand(1)))tag|=value->getString()=="arg:untrusted";
  if(!tag)std::exit(4);
  if(ebpfos::readonly_arguments::memoryPointeeABI(function,[](unsigned,DIType*){return true;},true))std::exit(5);
 }
 ++cases;
}
int main() {
 check("%x = load i64, ptr %p, align 8\nret i64 %x",true);
 check("%x = load volatile i64, ptr %p, align 8\nret i64 %x",true);
 check("%x = load i64, ptr %p, align 8\n%bits = ptrtoint ptr %p to i64\n%r = xor i64 %bits, %x\nret i64 %r",true);
 check("%q = getelementptr i8, ptr %p, i64 8\n%x = load i64, ptr %q, align 8\nret i64 %x",true);
 check("store i64 1, ptr %p, align 8\nret i64 0",false);
 check("store ptr %p, ptr @escape\nret i64 0",false);
 check("%x = load ptr, ptr %p, align 8\n%r = ptrtoint ptr %x to i64\nret i64 %r",false);
 check("%x = call i64 @opaque(ptr %p)\nret i64 %x",false);
 check("%x = atomicrmw add ptr %p, i64 1 seq_cst\nret i64 %x",false);
 check("%x = icmp eq ptr %p, null\n%r = zext i1 %x to i64\nret i64 %r",false);
 check("ret i64 0",false);
 for(StringRef tag:{"__user","__iomem","__percpu","rcu"})
  check("%x = load i64, ptr %p, align 8\nret i64 %x",false,tag);
 std::printf("READONLY_ARGUMENT_CONTRACTS cases=%u executable_ir_unchanged=1 idempotent=1\n",cases);
}
