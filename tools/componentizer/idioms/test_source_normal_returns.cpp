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
    {"retained_plain","","internal",true,true},
    {"empty_barrier","call void asm sideeffect \"\",\"~{memory}\"()","internal",true,true},
    {"register_instruction","call void asm sideeffect \"xorl %eax,%eax\",\"~{eax},~{flags}\"()","internal",true,true},
    {"decoded_memory_store","call void asm sideeffect \"movq $$0,(%rdi)\",\"~{memory}\"()","internal",false,false},
    {"return_slot_store","call void asm sideeffect \"movq $$0,(%rsp)\",\"~{memory}\"()","internal",false,false},
    {"derived_stack_store","call void asm sideeffect \"movq %rsp,%rax; movq $$0,(%rax)\",\"~{memory}\"()","internal",false,false},
    {"hidden_return","call void asm sideeffect \"retq\",\"\"()","internal",false,false},
    {"hidden_jump","call void asm sideeffect \"jmp 1f; 1: nop\",\"\"()","internal",false,false},
    {"indirect_jump","call void asm sideeffect \"jmp *%rax\",\"\"()","internal",false,false},
    {"hidden_call","call void asm sideeffect \"callq *%rax\",\"\"()","internal",false,false},
    {"stack_change","call void asm sideeffect \"movq %rax,%rsp\",\"\"()","internal",false,false},
    {"stack_push","call void asm sideeffect \"pushq %rax\",\"\"()","internal",false,false},
    {"trap","call void asm sideeffect \"ud2\",\"\"()","internal",false,false},
    {"literal_return","call void asm sideeffect \".byte 0xc3\",\"\"()","internal",false,false},
    {"concealed_section","call void asm sideeffect \".pushsection .other,\\22ax\\22; retq; .popsection\",\"\"()","internal",false,false},
    {"unresolved_instruction","call void asm sideeffect \"invalid_opcode\",\"\"()","internal",false,false},
    {"bundled_assembly","call void asm sideeffect \"\",\"\"() [ \"unknown.control\"() ]","internal",false,false},
    {"unretained_definition","","available_externally",false,false},
    {"interposable_definition","","weak",false,false},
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
    bool assembly=StringRef(item.operation).contains("asm");
    // Previous field analysis could recover a last store after any unknown
    // machine control effect. The result analysis rejected every asm
    // invocation, including an empty barrier; available-externally bodies leaked.
    bool oldDirect=true,oldMapped=StringRef(item.linkage)!="weak";
    bool oldResult=!assembly && StringRef(item.linkage)!="weak";
    bool oldArgument=StringRef(item.linkage)!="weak";
    bool expectedArg=StringRef(item.linkage)=="internal";
    module->print(b,nullptr);b.flush();
    bool pass=d==(previous?oldDirect:item.fields) && m==(previous?oldMapped:item.fields) &&
        r==(previous?oldResult:item.bounds) && arg==(previous?oldArgument:expectedArg) && before==after;
    outs()<<item.name<<','<<d<<','<<m<<','<<r<<','<<arg<<','<<pass<<'\n';errors+=!pass;
  }
  outs()<<"SOURCE_NORMAL_RETURN_CONTROLS "<<std::size(cases)<<" errors="<<errors<<'\n';
  return errors?1:0;
}
