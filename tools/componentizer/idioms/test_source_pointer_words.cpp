// SPDX-License-Identifier: GPL-2.0-only
#include "source_pointer_words.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main() {
  struct Case {const char *name,*layout,*type,*operation;bool expected;};
  const Case cases[]={
    {"native64","e-p:64:64","i64","%word=ptrtoint ptr %p to i64",true},
    {"native32","e-p:32:32","i32","%word=ptrtoint ptr %p to i32",true},
    {"short64","e-p:64:64","i32","%word=ptrtoint ptr %p to i32",false},
    {"wide32","e-p:32:32","i64","%word=ptrtoint ptr %p to i64",false},
    {"constant_address","e-p:64:64","i64","%word=ptrtoint ptr @object to i64",true},
    {"other_address_space","e-p:64:64-p1:64:64","i64","%word=ptrtoint ptr addrspace(1) @foreign to i64",false},
    {"nonintegral_other_space","e-p:64:64-p1:64:64-ni:1","i64","%word=ptrtoint ptr addrspace(1) @foreign to i64",false},
    {"zero","e-p:64:64","i64","%word=select i1 true,i64 0,i64 0",true},
    {"nonzero","e-p:64:64","i64","%word=select i1 true,i64 7,i64 7",false},
    {"memory_word","e-p:64:64","i64","%word=load i64,ptr %p",false},
    {"frozen_word","e-p:64:64","i64","%bits=ptrtoint ptr %p to i64\n%word=freeze i64 %bits",false},
  };
  unsigned errors=0;
  for (const auto &c:cases) {
    LLVMContext context;SMDiagnostic diagnostic;
    auto module=parseAssemblyString("target datalayout=\""+std::string(c.layout)+"\"\n"
        "@object=global i32 0\n@foreign=addrspace(1) global i32 0\n"
        "define "+std::string(c.type)+" @f(ptr %p) {\n"+c.operation+"\nret "+c.type+" %word}\n",diagnostic,context);
    if (!module || verifyModule(*module,&errs())) {diagnostic.print(c.name,errs());return 2;}
    auto *value=module->getFunction("f")->getEntryBlock().getTerminator()->getOperand(0);
    std::string before,after;raw_string_ostream a(before),b(after);module->print(a,nullptr);a.flush();
    SmallVector<Value *,4> operands{value};
    bool actual=ebpfos::sourcePointerWordOperands(value,module->getDataLayout(),operands);
    module->print(b,nullptr);b.flush();
    bool pass=actual==c.expected && (actual ? !operands.empty() : operands.empty()) && before==after;
    outs()<<c.name<<','<<actual<<','<<pass<<'\n';errors+=!pass;
  }
  outs()<<"SOURCE_POINTER_REPRESENTATION_CONTROLS "<<std::size(cases)<<" errors="<<errors<<'\n';
  return errors?1:0;
}
