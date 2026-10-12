// SPDX-License-Identifier: GPL-2.0-only
// Read-only host diagnostic: no IR rewrite, admission or execution claim.
#include "unsigned_remaining_count.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  if (argc!=4 && argc!=5) return 2;
  llvm::LLVMContext context;llvm::SMDiagnostic error;
  auto module=llvm::parseIRFile(argv[1],error,context);
  if (!module) {error.print(argv[0],llvm::errs());return 2;}
  if (llvm::verifyModule(*module,&llvm::errs())) return 2;
  auto *function=module->getFunction(argv[2]);unsigned argument;
  if (!function || llvm::StringRef(argv[3]).getAsInteger(10,argument) || argument>=function->arg_size()) return 2;
  // Counterexamples mutate only the selected body in memory; never emit or
  // execute a modified image, and never duplicate the canonical IR.
  if (argc==5) {
    llvm::StringRef mode(argv[4]);bool changed=false;
    if (mode=="unbound-rep") {
      if (auto *binding=module->getNamedMetadata("ebpfos.koperation.bindings")) {
        module->eraseNamedMetadata(binding);changed=true;
      }
    } else for (auto &instruction:llvm::instructions(*function)) {
      auto *op=llvm::dyn_cast<llvm::BinaryOperator>(&instruction);
      if (mode=="alignment-underflow" && op && op->getOpcode()==llvm::Instruction::Add &&
          op->getType()->isIntegerTy(64)) {
        bool masked=false;
        for (auto *user:op->users())
          if (auto *mask=llvm::dyn_cast<llvm::BinaryOperator>(user))
            masked|=mask->getOpcode()==llvm::Instruction::And;
        for (unsigned i=0;i<2 && !changed;++i)
          if (auto *amount=llvm::dyn_cast<llvm::ConstantInt>(op->getOperand(i));
              masked && amount && amount->equalsInt(8)) {
            op->setOperand(i,llvm::ConstantInt::get(op->getType(),128));changed=true;
          }
        if (changed) break;
      }
      auto *c=op ? llvm::dyn_cast<llvm::ConstantInt>(op->getOperand(1)) : nullptr;
      if (!c) continue;
      unsigned replacement=0;
      if (mode=="byte-underflow" && op->getOpcode()==llvm::Instruction::Sub &&
          op->getType()->isIntegerTy(64) && c->equalsInt(1)) replacement=2;
      if (mode=="word-underflow" && op->getOpcode()==llvm::Instruction::Sub &&
          op->getType()->isIntegerTy(32) && c->equalsInt(8)) replacement=9;
      if (mode=="wrong-word-scale" && op->getOpcode()==llvm::Instruction::Mul &&
          op->getType()->isIntegerTy(64) && c->equalsInt(8) &&
          llvm::isa<llvm::ExtractValueInst>(op->getOperand(0))) replacement=16;
      if (replacement) {
        op->setOperand(1,llvm::ConstantInt::get(op->getType(),replacement));changed=true;break;
      }
    }
    if (!changed) {llvm::errs()<<"mutation did not match\n";return 2;}
  }
  llvm::LoopAnalysisManager loops;llvm::FunctionAnalysisManager functions;
  llvm::CGSCCAnalysisManager graph;llvm::ModuleAnalysisManager modules;
  llvm::PassBuilder builder;builder.registerModuleAnalyses(modules);
  builder.registerCGSCCAnalyses(graph);builder.registerFunctionAnalyses(functions);
  builder.registerLoopAnalyses(loops);builder.crossRegisterProxies(loops,functions,graph,modules);
  ebpfos::UnsignedRemainingCountProof proof(*function,*function->getArg(argument),
    functions.getResult<llvm::LazyValueAnalysis>(*function),
    functions.getResult<llvm::ScalarEvolutionAnalysis>(*function),
    functions.getResult<llvm::DominatorTreeAnalysis>(*function));
  bool proven=proof.holds();
  llvm::outs()<<function->getName()<<",arg"<<argument<<","<<(proven?"proved":"refused")<<","<<proof.reason()<<"\n";
  return proven?0:1;
}
