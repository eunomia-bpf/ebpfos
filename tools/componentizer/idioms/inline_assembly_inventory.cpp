// SPDX-License-Identifier: GPL-2.0-only
// Read-only LLVM inventory for source assembly and retained callbr fault edges.
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;

int main(int argc, char **argv) {
  if (argc != 2) {
    errs() << "usage: inline-assembly-inventory module.bc\n";
    return 1;
  }
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  json::Array functions;
  for (const Function &function : *module) {
    if (function.isDeclaration()) continue;
    json::Array sites;
    int64_t memsetCount = 0;
    for (const Instruction &instruction : instructions(function)) {
      if (isa<MemSetInst>(instruction)) ++memsetCount;
      const auto *call = dyn_cast<CallBase>(&instruction);
      if (!call) continue;
      const auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand());
      if (!assembly) continue;
      json::Array destinations;
      const auto *branch = dyn_cast<CallBrInst>(call);
      if (branch)
        for (unsigned index = 0; index < branch->getNumIndirectDests(); ++index) {
          const BasicBlock *destination = branch->getIndirectDest(index);
          json::Array instructions;
          // Opcode lists are observations, not a proof of equivalent CFGs.
          for (const Instruction &target : *destination)
            instructions.push_back(target.getOpcodeName());
          destinations.push_back(json::Object{
              {"name", destination->getName().str()},
              {"instruction_opcodes", std::move(instructions)}});
        }
      sites.push_back(json::Object{
          {"assembly", assembly->getAsmString()},
          {"constraints", assembly->getConstraintString()},
          {"side_effects", assembly->hasSideEffects()},
          {"align_stack", assembly->isAlignStack()},
          {"dialect", static_cast<int64_t>(assembly->getDialect())},
          {"call_opcode", call->getOpcodeName()},
          {"indirect_destinations", std::move(destinations)}});
    }
    functions.push_back(json::Object{
        {"function", function.getName().str()},
        {"memset_intrinsics", memsetCount}, {"assembly_sites", std::move(sites)}});
  }
  outs() << formatv("{0:2}\n", json::Value(json::Object{
      {"read_only", true}, {"functions", std::move(functions)}}));
}
