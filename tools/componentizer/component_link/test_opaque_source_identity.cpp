// SPDX-License-Identifier: GPL-2.0-only
#include "opaque_source_identity.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
#include <string>
#include <vector>
using namespace llvm;
int main() {
  const std::string common=R"(
@token = global i64 0
@escape = global ptr null
declare i32 @unknown(ptr) memory(none)
declare i32 @variadic(ptr,...)
define i32 @equal(ptr %p) { %c = icmp eq ptr %p,@token
 %r = zext i1 %c to i32
 ret i32 %r }
define i32 @ignore(ptr %p) { ret i32 1 }
define i32 @load(ptr %p) { %r = load i32,ptr %p
 ret i32 %r }
define i32 @store(ptr %p) { store i32 7,ptr %p
 ret i32 1 }
define i32 @capture(ptr %p) { store ptr %p,ptr @escape
 ret i32 1 }
define i32 @offset(ptr %p) { %q = getelementptr i8,ptr %p,i64 1
 %c = icmp eq ptr %q,@token
 %r = zext i1 %c to i32
 ret i32 %r }
define i32 @integer(ptr %p) { %v = ptrtoint ptr %p to i64
 %r = trunc i64 %v to i32
 ret i32 %r }
define i32 @ordered(ptr %p) { %c = icmp ult ptr %p,@token
 %r = zext i1 %c to i32
 ret i32 %r }
define i32 @recursive(ptr %p) { %r = call i32 @recursive(ptr %p)
 ret i32 %r }
define i32 @middle(ptr %p) { %r = call i32 @equal(ptr %p)
 ret i32 %r }
define i32 @mixed(ptr %p) { %a = call i32 @equal(ptr %p)
 %b = call i32 @load(ptr %p)
 ret i32 %b }
define i32 @byvalue(ptr byval(i32) %p) { ret i32 1 }
define ptr @return_pointer(ptr %p) { ret ptr %p }
define i32 @return_escape(ptr %p) { %r = call ptr @return_pointer(ptr %p)
 %c = icmp eq ptr %r,@token
 %v = zext i1 %c to i32
 ret i32 %v }
)";
  struct Case { const char *name; std::string body; bool accepted; };
  std::vector<Case> cases;
  for(auto name:{"equal","ignore","middle","load","store","capture","offset",
                 "integer","ordered","recursive","mixed","return_escape","unknown"})
    cases.push_back({name,"%r = call i32 @"+std::string(name)+"(ptr %p)\nret i32 %r",
                    StringRef(name)=="equal" || StringRef(name)=="ignore" || StringRef(name)=="middle"});
  cases.push_back({"variadic","%r = call i32 (ptr,...) @variadic(ptr %p)\nret i32 %r",false});
  cases.push_back({"byvalue","%r = call i32 @byvalue(ptr byval(i32) %p)\nret i32 %r",false});
  cases.push_back({"fanout","%a = call i32 @middle(ptr %p)\n%b = call i32 @equal(ptr %p)\nret i32 %b",true});
  cases.push_back({"indirect","%r = call i32 %p(ptr null)\nret i32 %r",false});
  cases.push_back({"bundle","%r = call i32 @equal(ptr %p) [\"deopt\"(ptr %p)]\nret i32 %r",false});
  for(const auto &test:cases) {
    LLVMContext context;SMDiagnostic diagnostic;
    auto module=parseAssemblyString(common+"\ndefine i32 @root(ptr %p) {\n"+test.body+"\n}",diagnostic,context);
    if(!module){diagnostic.print(test.name,errs());return 1;}
    assert(!verifyModule(*module,&errs()));
    std::string before,after;raw_string_ostream first(before),last(after);
    module->print(first,nullptr);first.flush();
    bool actual=component_link::opaqueSourceIdentity(*module->getFunction("root")->getArg(0));
    module->print(last,nullptr);last.flush();
    assert(actual==test.accepted && before==after);
    outs()<<test.name<<','<<actual<<'\n';
  }
}
