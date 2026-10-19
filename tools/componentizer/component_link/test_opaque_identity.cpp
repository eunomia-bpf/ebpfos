// SPDX-License-Identifier: GPL-2.0-only
#include <opaque_address.h>
#include <llvm/AsmParser/Parser.h>
#include <llvm/Support/SourceMgr.h>
#include <cassert>
#include <iostream>
int main(int argc, char **argv) {
  bool frozen = argc == 1;
  struct Case { const char *type, *body; bool identity, needsFreeze; };
  Case cases[] = {
    {"i64", "%test = icmp eq i64 %value, 0\n ret i1 %test", true, false},
    {"i64", "%copy = freeze i64 %value\n %test = icmp eq i64 %copy, 0\n ret i1 %test", true, true},
    {"ptr", "%copy = freeze ptr %value\n %test = icmp ne ptr %copy, null\n ret i1 %test", true, true},
    {"i64", "%copy = freeze i64 %value\n %address = inttoptr i64 %copy to ptr\n %copy2 = freeze ptr %address\n %test = icmp eq ptr %copy2, null\n ret i1 %test", true, true},
    {"i64", "%copy = freeze i64 %value\n %test = icmp ult i64 %copy, 7\n ret i1 %test", false, false},
    {"i64", "%copy = freeze i64 %value\n %changed = add i64 %copy, 1\n %test = icmp eq i64 %changed, 0\n ret i1 %test", false, false},
    {"i64", "%copy = freeze i64 %value\n %short = trunc i64 %copy to i32\n %test = icmp eq i32 %short, 0\n ret i1 %test", false, false},
    {"ptr", "%copy = freeze ptr %value\n %word = load i64, ptr %copy\n %test = icmp eq i64 %word, 0\n ret i1 %test", false, false},
    {"ptr", "%copy = freeze ptr %value\n store i64 0, ptr %copy\n ret i1 false", false, false},
    {"ptr", "%copy = freeze ptr %value\n store ptr %copy, ptr %output\n ret i1 false", false, false},
    {"ptr", "%copy = freeze ptr %value\n call void @escape(ptr %copy)\n ret i1 false", false, false},
    {"ptr", "%copy = freeze ptr %value\n %merged = select i1 %choose, ptr %copy, ptr null\n %test = icmp eq ptr %merged, null\n ret i1 %test", false, false},
    {"i32", "%copy = freeze i32 %value\n %test = icmp eq i32 %copy, 0\n ret i1 %test", false, false},
  };
  for (const auto &test : cases) {
    llvm::LLVMContext context; llvm::SMDiagnostic diagnostic;
    auto module = llvm::parseAssemblyString(
        std::string("declare void @escape(ptr)\ndefine i1 @root(") + test.type +
        " %value, ptr %output, i1 %choose) {\n" + test.body + "\n}\n", diagnostic, context);
    assert(module);
    bool actual = ebpfos::component_link::addressIdentityOnly(*module->getFunction("root")->getArg(0));
    assert(actual == (test.identity && (!test.needsFreeze || frozen)));
  }
  std::cout << "13 opaque identity controls pass; frozen=" << frozen << '\n';
}
