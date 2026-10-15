// Read-only source/module/callback census; no IR transformation or BPF build.
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
#include <set>
using namespace llvm;
static void targets(const Value *value, std::set<std::string> &out,
                    std::set<const Value *> &seen) {
  if (!value || !seen.insert(value).second) return;
  if (auto *function = dyn_cast<Function>(value)) {
    if (!function->isIntrinsic()) out.insert(function->getName().str());
    return;
  }
  if (auto *global = dyn_cast<GlobalVariable>(value)) {
    if (global->hasInitializer()) targets(global->getInitializer(), out, seen);
    return;
  }
  if (auto *constant = dyn_cast<Constant>(value))
    for (const Use &operand : constant->operands()) targets(operand.get(), out, seen);
}
static json::Array array(const std::set<std::string> &values) {
  json::Array out; for (auto &v:values) out.push_back(v); return out;
}
static void emit(json::Object record) { outs() << json::Value(std::move(record)) << '\n'; }
int main(int argc, char **argv) {
  if (argc != 2) return 2;
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  for (const Function &f:*module) {
    if (f.isDeclaration()) continue;
    std::string source, unit;
    if (auto *debug=f.getSubprogram()) {
      if (auto *file=debug->getFile()) source=file->getFilename().str();
      if (auto *cu=debug->getUnit()) if (auto *file=cu->getFile()) unit=file->getFilename().str();
    }
    std::set<std::string> calls; int indirect=0, assembly=0;
    for (auto &block:f) for (auto &instruction:block) if (auto *call=dyn_cast<CallBase>(&instruction)) {
      if (call->isInlineAsm()) { ++assembly; continue; }
      auto *target=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
      if (!target) { ++indirect; continue; }
      if (!target->isIntrinsic()) calls.insert(target->getName().str());
      for (unsigned arg=0;arg<call->arg_size();++arg) {
        std::set<std::string> callbacks; std::set<const Value *> seen;
        targets(call->getArgOperand(arg),callbacks,seen);
        for (const auto &callback:callbacks)
          emit(json::Object{{"kind","callback_argument"},{"caller",f.getName().str()},
                {"callee",target->getName().str()},{"argument",int(arg)},
                {"target",callback}});
      }
    }
    emit(json::Object{{"kind","function"},{"function",f.getName().str()}, {"source",source},
          {"unit",unit},{"calls",array(calls)},{"indirect_calls",indirect},
          {"assembly_sites",assembly}});
  }
  for (auto &global:module->globals()) if (global.hasInitializer()) {
    std::set<std::string> callbacks; std::set<const Value *> seen;
    targets(global.getInitializer(),callbacks,seen);
    for (const auto &callback:callbacks)
      emit(json::Object{{"kind","initializer"},{"object",global.getName().str()},{"target",callback}});
  }
}
