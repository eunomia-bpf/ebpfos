// SPDX-License-Identifier: GPL-2.0-only
#include "pointer_field_postconditions.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/ValueSymbolTable.h"
#include "llvm/Support/SourceMgr.h"
#include <iostream>
#include <string>
#include <vector>
using namespace llvm;
struct Case {
  const char *name,*prefix;bool unchanged;
  const char *helper="";
  const char *destination="call void @opaque()";
  bool alias=true,guard=true;
};
int main() {
  const char *self="store volatile ptr %object,ptr %object\n";
  const char *leaf="define internal void @leaf(ptr %p) {\n%q=getelementptr i8,ptr %p,i64 32\nstore i64 9,ptr %q\nret void\n}\n";
  const char *readself="define internal void @leaf(ptr nocapture %p) {\n%v=load i64,ptr %p\nstore i64 %v,ptr @bits\nret void\n}\n";
  const char *readpointer="define internal void @leaf(ptr nocapture %p) {\n%v=load ptr,ptr %p\nstore ptr %v,ptr @published\nret void\n}\n";
  std::vector<Case> cases={
    {"unpublished","",true},
    {"self_link",self,true},
    {"ordinary_self_link","store ptr %object,ptr %object\n",true},
    {"double_self_link","%prev=getelementptr inbounds i8,ptr %object,i64 8\nstore volatile ptr %object,ptr %object\nstore volatile ptr %object,ptr %prev\n",true},
    {"neighbor_helper","call void @leaf(ptr %object)\n",true,leaf},
    {"self_neighbor_helper","store volatile ptr %object,ptr %object\ncall void @leaf(ptr %object)\n",true,leaf},
    {"publication","store ptr %object,ptr @published\n",false},
    {"foreign_storage","store ptr %object,ptr %foreign\n",false},
    {"derived_publication","%q=getelementptr inbounds i8,ptr %object,i64 8\nstore ptr %q,ptr @published\n",false},
    {"integer_address","%address=ptrtoint ptr %object to i64\nstore i64 %address,ptr @bits\n",false},
    {"integer_self_read","store ptr %object,ptr %object\n%v=load i64,ptr %object\n",false},
    {"partial_self_read","store ptr %object,ptr %object\n%q=getelementptr inbounds i8,ptr %object,i64 4\n%v=load i32,ptr %q\n",false},
    {"pointer_self_read","store ptr %object,ptr %object\n%v=load ptr,ptr %object\n",false},
    {"nocapture_integer_export","store ptr %object,ptr %object\ncall void @leaf(ptr %object)\n",false,readself},
    {"nocapture_pointer_export","store ptr %object,ptr %object\ncall void @leaf(ptr %object)\n",false,readpointer},
    {"opaque_helper","call void @expose(ptr %object)\n",false},
    {"helper_address_conversion","call void @leaf(ptr %object)\n",false,"define internal void @leaf(ptr %p) {\n%v=ptrtoint ptr %p to i64\nstore i64 %v,ptr @bits\nret void\n}\n"},
    {"helper_nested_call","call void @leaf(ptr %object)\n",false,"define internal void @leaf(ptr %p) {\ncall void @opaque()\nret void\n}\n"},
    {"helper_pointer_store","call void @leaf(ptr %object)\n",false,"define internal void @leaf(ptr %p) {\nstore ptr null,ptr %p\nret void\n}\n"},
    {"site_argument","",false,"","call void @expose(ptr %object)"},
    {"site_interior_argument","%q=getelementptr inbounds i8,ptr %object,i64 32\n",false,"","call void @expose(ptr %q)"},
    {"site_assembly","",false,"","call void asm sideeffect \"\",\"~{memory}\"()"},
    {"site_operand_bundle","",false,"","call void @opaque() [ \"deopt\"(ptr %object) ]"},
    {"no_return_noalias","",false,"","call void @opaque()",false},
    {"no_source_guard","",false,"","call void @opaque()",true,false},
    {"non_inbounds_self","%q=getelementptr i8,ptr %object,i64 8\nstore ptr %object,ptr %q\n",false},
    {"atomic_self_link","store atomic ptr %object,ptr %object seq_cst,align 8\n",false},
    {"volatile_read","%v=load volatile i64,ptr %object\n",false},
    {"pointer_join","%q=select i1 %choice,ptr %object,ptr %foreign\n",false},
    {"address_comparison","%same=icmp eq ptr %object,%foreign\n",false},
    {"conditional_publication","br i1 %choice,label %publish,label %join\npublish:\nstore ptr %object,ptr @published\nbr label %join\njoin:\n",false},
    {"integer_neighbor_read","store ptr %object,ptr %object\n%q=getelementptr inbounds i8,ptr %object,i64 32\n%v=load i64,ptr %q\n",true},
    {"source_guard_after_call","",false,"","call void @opaque()\n%nonzero=icmp ne ptr %object,null",true,false},
    {"site_reentry","",false,"","call void @opaque()\nbr i1 %choice,label %work,label %exit\nexit:"},
  };
  unsigned failures=0;
  for (const Case &test:cases) {
    std::string ir="target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\n";
    ir+="@published=internal global ptr null\n@bits=internal global i64 0\n";
    ir+=std::string("declare ")+(test.alias ? "noalias " : "")+"ptr @allocate()\ndeclare void @opaque()\ndeclare void @expose(ptr)\n";
    ir+=test.helper;
    ir+="define ptr @caller(ptr %value,ptr %foreign,i1 %choice) null_pointer_is_valid {\nentry:\n%object=call ptr @allocate()\n";
    if (test.guard)ir+="%nonzero=icmp ne ptr %object,null\nbr i1 %nonzero,label %work,label %failed\nwork:\n";
    ir+="%field=getelementptr inbounds i8,ptr %object,i64 16\nstore ptr %value,ptr %field\n";
    ir+=test.prefix;ir+=test.destination;ir+="\nret ptr %object\n";
    if (test.guard)ir+="failed:\nret ptr null\n";
    ir+="}\n";
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseAssemblyString(ir,diagnostic,context);
    if (!module || verifyModule(*module,&errs())) {if(!module)diagnostic.print(test.name,errs());return 2;}
    Function &function=*module->getFunction("caller");StoreInst *field=nullptr;
    for(Instruction &instruction:instructions(function))if(auto *store=dyn_cast<StoreInst>(&instruction);
        store && store->getPointerOperand()->getName()=="field")field=store;
    DominatorTree dominance(function);std::string before,after;
    raw_string_ostream a(before),b(after);module->print(a,nullptr);a.flush();
    auto *object=cast<CallBase>(function.getValueSymbolTable()->lookup("object"));CallBase *site=nullptr;
    for(Instruction &instruction:instructions(function))if(auto *call=dyn_cast<CallBase>(&instruction);
        call && !isa<DbgInfoIntrinsic>(call) && call!=object)site=call;
    const auto &layout=module->getDataLayout();
    TargetLibraryInfoImpl implementation(Triple(module->getTargetTriple()));
    TargetLibraryInfo library(implementation);AssumptionCache assumptions(function);
    BasicAAResult basic(layout,function,library,assumptions,&dominance);
    AAResults aliases(library);aliases.addAAResult(basic);
    bool confined=ebpfos::sourcePrivateObjectBeforeCall(*object,*site,layout,
        [&](CallBase &helper,MemoryLocation cell) {
          return ebpfos::sourceCallMayWriteField(helper,cell,aliases,layout,true);
        });
    auto result=ebpfos::pointerFieldResult(*field,dominance,object);
    module->print(b,nullptr);b.flush();
    bool unchanged=result.value==function.getArg(0);
    // Existing AA can already exclude some non-capturing calls even when
    // this deliberately narrower construction rule refuses. Test the new
    // property independently and require preservation for its positives.
    bool pass=confined==test.unchanged && (!confined || unchanged) && before==after;
    std::cout<<test.name<<','<<confined<<','<<unchanged<<','<<pass<<'\n';failures+=!pass;
  }
  std::cout<<"COMPLETED,"<<cases.size()<<",errors,"<<failures<<'\n';return failures ? 1 : 0;
}
