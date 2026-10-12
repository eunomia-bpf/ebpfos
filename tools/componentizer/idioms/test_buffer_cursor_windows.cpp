// SPDX-License-Identifier: GPL-2.0-only
// Scoped host diagnostics. Modified source exists only in this process.
#include "buffer_cursor_windows.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  using namespace llvm;
  if (argc<6 || argc>7) return 2;
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if (!module) {error.print(argv[0],errs());return 2;}
  auto *function=module->getFunction(argv[2]);unsigned base,size;
  if (!function || StringRef(argv[3]).getAsInteger(10,base) ||
      StringRef(argv[4]).getAsInteger(10,size) || base>=function->arg_size() || size>=function->arg_size()) return 2;
  StringRef accesses(argv[5]);
  if (accesses!="reads" && accesses!="stores") return 2;
  if (argc==7) {
    StringRef mode(argv[6]);bool changed=false;
    for (auto &instruction:instructions(*function)) {
      if (auto *gep=dyn_cast<GetElementPtrInst>(&instruction);gep &&
          (mode=="wrong-step" || mode=="matching-underflow") &&
          gep->getSourceElementType()->isIntegerTy(8) && gep->getNumIndices()==1)
        if (auto *c=dyn_cast<ConstantInt>(gep->getOperand(1));c && c->equalsInt(8)) {
          gep->setOperand(1,ConstantInt::get(c->getType(),9));changed=true;
          if (mode=="wrong-step") break;
        }
      if (auto *compare=dyn_cast<ICmpInst>(&instruction);compare && mode=="signed-guard" &&
          compare->getPredicate()==ICmpInst::ICMP_UGT) {
        compare->setPredicate(ICmpInst::ICMP_SLT);changed=true;break;
      }
      if (auto *op=dyn_cast<BinaryOperator>(&instruction);op &&
          (mode=="underflow" || mode=="matching-underflow") &&
          op->getOpcode()==Instruction::Add && op->getType()->isIntegerTy(64))
        if (auto *c=dyn_cast<ConstantInt>(op->getOperand(1));c && c->getSExtValue()==-8) {
          op->setOperand(1,ConstantInt::getSigned(c->getType(),-9));changed=true;
          if (mode=="underflow") break;
        }
    }
    if (!changed) {errs()<<"mutation did not match\n";return 2;}
  }
  if (verifyModule(*module,&errs())) return 2;
  LoopAnalysisManager loops;FunctionAnalysisManager functions;
  CGSCCAnalysisManager graph;ModuleAnalysisManager modules;PassBuilder builder;
  builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(graph);
  builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);
  builder.crossRegisterProxies(loops,functions,graph,modules);
  ebpfos::BufferCursorWindowProof proof(*function->getArg(base),*function->getArg(size),
      functions.getResult<LazyValueAnalysis>(*function),functions.getResult<ScalarEvolutionAnalysis>(*function),
      functions.getResult<DominatorTreeAnalysis>(*function));
  unsigned checked=0,proved=0;
  for (auto &instruction:instructions(*function)) {
    Value *cursor=nullptr;Type *type=nullptr;
    if (auto *load=dyn_cast<LoadInst>(&instruction);load && accesses=="reads") {cursor=load->getPointerOperand();type=load->getType();}
    if (auto *store=dyn_cast<StoreInst>(&instruction);store && accesses=="stores") {cursor=store->getPointerOperand();type=store->getValueOperand()->getType();}
    if (auto *call=dyn_cast<CallBrInst>(&instruction);call && accesses=="reads" && call->arg_size()==1 && isa<InlineAsm>(call->getCalledOperand())) {
      cursor=call->getArgOperand(0);type=call->getType();
    }
    if (!cursor || !type->isIntegerTy() || type->getIntegerBitWidth()%8) continue;
    unsigned bytes=type->getIntegerBitWidth()/8;
    // Ignore unrelated task fields in the selected body. A structural
    // conservation match must succeed before numeric bounds are relevant.
    auto result=proof.discover(cursor,bytes,&instruction);
    if (!result && isa<GetElementPtrInst>(cursor) &&
        cast<GetElementPtrInst>(cursor)->getSourceElementType()->isStructTy()) continue;
    ++checked;proved+=bool(result);
    outs()<<checked<<","<<bytes<<","<<(result?"proved":"refused")<<",";
    if (result) result->remaining->printAsOperand(outs(),false);
    else outs()<<proof.reason();
    outs()<<"\n";
  }
  outs()<<"total,"<<checked<<","<<proved<<"\n";
  return checked && checked==proved ? 0:1;
}
