// SPDX-License-Identifier: GPL-2.0-only
// Read the complete registered fixed-format class, including refreshed bodies.
#include "declarations.h"
#include "variadic_words.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 4) return 2;
  LLVMContext c; SMDiagnostic e; auto m = parseIRFile(argv[1], e, c);
  if (!m) { e.print(argv[0], errs()); return 1; }
  auto list = ebpfos::native_set::read(argv[2], false); json::Array rows;
  for (auto &[name, registration] : list.entries) {
    if (!StringRef(name).starts_with("__ebpfos_native_words_")) continue;
    StringRef source(registration.arguments[0]); std::string why;
    StringRef original = source;
    if (!original.consume_front("__ebpfos_direct_varargs_")) why = "missing original source spelling";
    size_t at = original.rfind(".native_words_");
    if (at == StringRef::npos) why = "missing fixed profile spelling";
    unsigned fixed = 0; std::string profile, format;
    if (why.empty()) {
      auto a = original.drop_front(at + StringRef(".native_words_").size()).split('_');
      auto b = a.second.split('_'); profile = b.first == "none" ? "" : b.first.str();
      original = original.take_front(at);
      if (a.first.getAsInteger(10, fixed) || !fixed || fixed > 4 || b.second.size() != 32)
        why = "invalid fixed profile spelling";
    }
    auto *entry = m->getFunction(name); auto *body = m->getFunction(original);
    if (why.empty() && (!entry || entry->isDeclaration() || !body || body->isDeclaration() ||
        !body->isVarArg() || body->arg_size() != fixed || entry->arg_size() != fixed + profile.size()))
      why = "missing actual entry or original variadic body";
    if (why.empty()) {
      std::map<int64_t, unsigned> bytes;
      for (auto &i : instructions(entry)) if (auto *eq = dyn_cast<ICmpInst>(&i); eq && eq->isEquality()) {
        auto *load = dyn_cast<LoadInst>(eq->getOperand(0)); auto *value = dyn_cast<ConstantInt>(eq->getOperand(1));
        if (!load || !value) { load = dyn_cast<LoadInst>(eq->getOperand(1)); value = dyn_cast<ConstantInt>(eq->getOperand(0)); }
        if (!load || !value || !load->getType()->isIntegerTy(8) || load->isVolatile() || load->isAtomic()) continue;
        int64_t offset = 0;
        if (GetPointerBaseWithConstantOffset(load->getPointerOperand(), offset, m->getDataLayout()) != entry->getArg(fixed - 1)) continue;
        auto [pos, unique] = bytes.emplace(offset, value->getZExtValue());
        if (offset < 0 || (!unique && pos->second != value->getZExtValue())) why = "ambiguous format byte";
      }
      bool terminated = false;
      for (unsigned i = 0; i < bytes.size(); ++i) {
        auto found = bytes.find(i);
        if (found == bytes.end() || terminated) { why = "noncontiguous format bytes"; break; }
        if (!found->second) terminated = true;
        else format.push_back(char(found->second));
      }
      if (!terminated || !ebpfos::native_set::variadicFormatMatches(format, profile)) why = "no complete typed format";
    }
    rows.push_back(json::Object{{"entry",name},{"callee",("__ebpfos_direct_varargs_" + original).str()},
        {"original",original},{"fixed",fixed},{"profile",profile},{"format",format},{"reason",why}});
  }
  std::error_code ec; raw_fd_ostream out(argv[3], ec); if (ec) return 1;
  out << formatv("{0:2}\n",json::Value(std::move(rows)));
}
