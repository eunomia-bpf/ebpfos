// SPDX-License-Identifier: GPL-2.0-only
#include "../asm_module_symbols.h"
#include <fstream>
using namespace asm_lifter;
int main(int argc,char **argv) {
  if(argc==2) {
    std::ifstream input(argv[1]);if(!input)return 3;
    std::string text((std::istreambuf_iterator<char>(input)),{});
    auto symbols=readModuleSymbols(text);
    llvm::outs()<<"parse_failed="<<symbols.parseFailed<<" diagnostics="<<symbols.diagnostics
      <<" references="<<symbols.references.size()<<" empty_reference="<<symbols.references.count("")<<'\n';
    return symbols.parseFailed?4:0;
  }
  auto symbols=readModuleSymbols(
      ".text\n.weak alias\n.set alias,target\n"
      ".set offset,target+4\n.set reassigned,target\n.set reassigned,7\n"
      ".globl body\n.type body,@function\nbody:\nmovl $0x1234,(%rdi)\nretq\n.size body,.-body\n");
  if (symbols.parseFailed || symbols.diagnostics || symbols.aliases.size()!=1 ||
      symbols.aliases["alias"]!="target" || !symbols.weak.count("alias") ||
      symbols.references.count("") || !symbols.references.count("target") ||
      symbols.labels!=std::set<std::string>{"body"}) {
    llvm::errs()<<"parse="<<symbols.parseFailed<<" diagnostics="<<symbols.diagnostics<<'\n';
    for (auto &alias:symbols.aliases) llvm::errs()<<alias.first<<" -> "<<alias.second<<'\n';
    for (auto &name:symbols.weak) llvm::errs()<<"weak "<<name<<'\n';
    for (auto &name:symbols.labels) llvm::errs()<<"label "<<name<<'\n';
    return 1;
  }
  auto exports=readModuleSymbols(
      ".section .export_symbol,\"a\"\n.quad exported\n"
      ".section .rodata,\"a\"\n.quad stored_callback\n"
      ".text\ncallq called_function\n");
  if (exports.parseFailed || exports.references.count("exported") ||
      !exports.references.count("stored_callback") || !exports.references.count("called_function")) return 3;
  auto invalid=readModuleSymbols(".text\n.globl valid\nvalid:\nretq\n.unsupported_directive\n");
  if (!invalid.parseFailed || !invalid.diagnostics || !invalid.labels.count("valid")) return 2;
}
