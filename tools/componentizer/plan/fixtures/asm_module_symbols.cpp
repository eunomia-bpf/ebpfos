// SPDX-License-Identifier: GPL-2.0-only
#include "../asm_module_symbols.h"
using namespace asm_lifter;
int main() {
  auto symbols=readModuleSymbols(
      ".text\n.weak alias\n.set alias,target\n"
      ".set offset,target+4\n.set reassigned,target\n.set reassigned,7\n"
      ".globl body\n.type body,@function\nbody:\nmovl $0x1234,(%rdi)\nretq\n.size body,.-body\n");
  if (symbols.parseFailed || symbols.diagnostics || symbols.aliases.size()!=1 ||
      symbols.aliases["alias"]!="target" || !symbols.weak.count("alias") ||
      symbols.labels!=std::set<std::string>{"body"}) {
    llvm::errs()<<"parse="<<symbols.parseFailed<<" diagnostics="<<symbols.diagnostics<<'\n';
    for (auto &alias:symbols.aliases) llvm::errs()<<alias.first<<" -> "<<alias.second<<'\n';
    for (auto &name:symbols.weak) llvm::errs()<<"weak "<<name<<'\n';
    for (auto &name:symbols.labels) llvm::errs()<<"label "<<name<<'\n';
    return 1;
  }
  auto invalid=readModuleSymbols(".text\n.globl valid\nvalid:\nretq\n.unsupported_directive\n");
  if (!invalid.parseFailed || !invalid.diagnostics || !invalid.labels.count("valid")) return 2;
}
