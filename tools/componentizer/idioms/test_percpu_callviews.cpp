// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_sources.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdio>
using namespace llvm;
int main() {
  unsigned checks = 0;
  auto expect = [&](bool condition) { ++checks; if (!condition) std::abort(); };
  for (unsigned control = 0; control != 12; ++control) {
    LLVMContext context; SMDiagnostic error;
    std::string body = "load i32, ptr %p";
    std::string extra, second;
    if (control == 1) extra = "%bits = ptrtoint ptr %p to i64\n";
    if (control == 2) extra = "store ptr %p, ptr @escape\n";
    if (control == 3) {
      extra = "%escaped = call ptr @identity(ptr %p)\n";
      second = "define ptr @identity(ptr %p) { ret ptr %p }\n";
    }
    if (control == 4) extra = "%bad = getelementptr i8, ptr %p, i64 16\n%oob = load i32, ptr %bad\n";
    if (control == 5) extra = "%bad = getelementptr i8, ptr %p, i64 -1\n%oob = load i32, ptr %bad\n";
    if (control == 6) extra = "call void @unknown(ptr %p)\n";
    if (control == 7) extra = "%bad = getelementptr i8, ptr %p, i32 %v\n%oob = load i32, ptr %bad\n";
    if (control == 8) extra = "%slot = getelementptr i8, ptr %p, i64 8\n%value = load ptr, ptr %slot\n";
    if (control == 9) extra = "%slot = getelementptr i8, ptr %p, i64 8\nstore ptr null, ptr %slot\n";
    if (control == 10) extra = "%more = call i32 @read(ptr %p)\n";
    if (control == 11) {
      extra = "%child = getelementptr i8, ptr %p, i64 4\n%more = call i32 @child(ptr %child)\n";
      second = "define i32 @child(ptr %p) { %back = getelementptr i8, ptr %p, i64 -4\n%v = load i32, ptr %back\nret i32 %v }\n";
    }
    std::string ir =
        "target datalayout = \"e-p:64:64-i64:64-n8:16:32:64-S128\"\n"
        "@state = global {i32,i32,ptr} {i32 17,i32 0,ptr null}, section \".data..percpu\", align 64\n"
        "@__per_cpu_offset = global [8 x i64] zeroinitializer\n"
        "@escape = global ptr null\n"
        "declare void @unknown(ptr)\n"
        "define i32 @read(ptr %p) {\n%v = " + body + "\n" + extra + "ret i32 %v\n}\n" + second +
        "define i32 @access(i64 %cpu) {\n"
        "%offset.slot = getelementptr [8 x i64], ptr @__per_cpu_offset, i64 0, i64 %cpu\n"
        "%offset = load i64, ptr %offset.slot\n"
        "%sum = add i64 %offset, ptrtoint (ptr @state to i64)\n"
        "%selected = inttoptr i64 %sum to ptr\n"
        "%result = call i32 @read(ptr %selected)\nret i32 %result\n}\n";
    auto module = parseAssemblyString(ir, error, context);
    if (!module) { error.print("percpu call views", errs()); std::abort(); }
    auto *access = module->getFunction("access");
    IntToPtrInst *selection = nullptr;
    for (auto &block : *access) for (auto &instruction : block)
      if (auto *cast = dyn_cast<IntToPtrInst>(&instruction)) selection = cast;
    StringMap<bool> cache;
    bool valid = control == 0 || control >= 8;
    expect(x86_effects::closedInstanceView(*selection, 16, cache) == valid);
    x86_effects::analyzeCpuStorage(*module);
    auto *storage = module->getGlobalVariable("__ebpfos_percpu_state");
    expect(bool(storage) == valid);
    if (storage) {
      auto *instances = cast<ConstantArray>(storage->getInitializer());
      auto *instance = instances->getAggregateElement(unsigned(0));
      auto *record = instance->getAggregateElement(unsigned(0)); // alignment padding
      expect(record->getAggregateElement(unsigned(2))->isNullValue());
      IRBuilder<> builder(&access->getEntryBlock().front());
      auto *state = module->getGlobalVariable("state");
      expect(x86_effects::cpuStorageAddress(builder, state, 32, x86_effects::CpuAccess::Read));
      auto *pointerSlot = ConstantExpr::getGetElementPtr(state->getValueType(), state,
          ArrayRef<Constant *>({builder.getInt32(0), builder.getInt32(2)}));
      expect(!x86_effects::cpuStorageAddress(builder, pointerSlot, 64, x86_effects::CpuAccess::Read));
    }
    expect(!verifyModule(*module, &errs()));
  }
  std::printf("CPU_CALL_VIEW_CHECKS %u\n", checks);
}
