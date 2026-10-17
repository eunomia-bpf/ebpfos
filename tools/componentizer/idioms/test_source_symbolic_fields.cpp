// SPDX-License-Identifier: GPL-2.0-only
#include "image_field_construction.h"
#include "image_integer_bounds.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  bool previous=argc==2 && StringRef(argv[1])=="--before";
  struct Case {const char *name,*operation,*linkage;bool fields,bounds;};
  const Case cases[]={
    {"rip_load","call void asm sideeffect \"movq source_symbol(%rip),%rax\",\"~{rax},~{memory}\"()","internal",true,true},
    {"gs_load","call void asm sideeffect \"movq %gs:source_symbol,%rax\",\"~{rax},~{memory}\"()","internal",true,true},
    {"gs_rip_load","call void asm sideeffect \"movq %gs:source_symbol(%rip),%rax\",\"~{rax},~{memory}\"()","internal",true,true},
    {"symbol_address","call void asm sideeffect \"movabsq $$source_symbol,%rax\",\"~{rax}\"()","internal",true,true},
    {"symbol_lea","call void asm sideeffect \"leaq source_symbol(%rip),%rax\",\"~{rax}\"()","internal",true,true},
    {"symbol_write","call void asm sideeffect \"movq %rax,source_symbol(%rip)\",\"~{memory}\"()","internal",false,false},
    {"symbol_call","call void asm sideeffect \"callq source_symbol\",\"~{memory}\"()","internal",false,false},
    {"symbol_stack","call void asm sideeffect \"leaq source_symbol(%rip),%rsp\",\"~{memory}\"()","internal",false,false},
    {"nontrailing_fixup","call void asm sideeffect \"cmpl $$0,source_symbol(%rip)\",\"~{flags},~{memory}\"()","internal",false,false},
    {"small_fixup","call void asm sideeffect \"movw $$source_symbol,%ax\",\"~{ax}\"()","internal",false,false},
    {"literal_code","call void asm sideeffect \".long source_symbol\",\"\"()","internal",false,false},
  };
  unsigned errors=0;
  for(const auto &item:cases) {
    LLVMContext context;SMDiagnostic diagnostic;
    std::string source="target triple=\"x86_64-pc-linux-gnu\"\n"
      "target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\n"
      "define "+std::string(item.linkage)+" i64 @ctor(ptr %p,ptr %v,i64 %n) {\n"
      "store ptr null,ptr %p\n"+item.operation+"\nstore ptr %v,ptr %p\nret i64 7}\n"
      "define void @caller(ptr %v) {%s=alloca ptr\n%r=call i64 @ctor(ptr %s,ptr %v,i64 3)\nret void}\n";
    auto module=parseAssemblyString(source,diagnostic,context);
    if(!module){diagnostic.print(item.name,errs());return 2;}
    if(verifyModule(*module,&errs()))return 2;
    auto *ctor=module->getFunction("ctor");auto *caller=module->getFunction("caller");
    auto *store=cast<StoreInst>(ctor->getEntryBlock().getTerminator()->getPrevNode());
    auto *call=cast<CallBase>(caller->getEntryBlock().getTerminator()->getPrevNode());
    std::string before,after;raw_string_ostream a(before),b(after);module->print(a,nullptr);a.flush();
    DominatorTree dominance(*ctor);
    auto direct=ebpfos::pointerFieldResult(*store,dominance);
    auto mapped=ebpfos::imageFieldConstructionAtCall(*call,*store);
    auto integers=ebpfos::inferImageIntegerBounds(*module,{true,{}});
    bool d=direct.value==ctor->getArg(1),m=mapped.value==caller->getArg(0);
    bool r=integers.facts.returns.count(ctor),arg=integers.facts.arguments.count(ctor->getArg(2));
    bool oldDirect=false,oldMapped=false,oldResult=false,oldArgument=true;
    bool expectedArg=true;
    module->print(b,nullptr);b.flush();
    bool pass=d==(previous?oldDirect:item.fields) && m==(previous?oldMapped:item.fields) &&
        r==(previous?oldResult:item.bounds) && arg==(previous?oldArgument:expectedArg) && before==after;
    outs()<<item.name<<','<<d<<','<<m<<','<<r<<','<<arg<<','<<pass<<'\n';errors+=!pass;
  }
  outs()<<"SOURCE_SYMBOLIC_FIELD_CONTROLS "<<std::size(cases)<<" errors="<<errors<<'\n';
  return errors?1:0;
}
